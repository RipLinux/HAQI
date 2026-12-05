"""Cookie-backed anonymous identities and browser request protections."""

import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db_session
from app.models import AnonymousIdentityORM, UserORM


@dataclass(frozen=True)
class AnonymousPrincipal:
    user_id: str


def _token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _utc_datetime(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def _set_identity_cookie(response: Response, token: str, expires_at: datetime) -> None:
    settings = get_settings()
    max_age = max(0, int((expires_at - datetime.now(timezone.utc)).total_seconds()))
    response.set_cookie(
        key=settings.anonymous_cookie_name,
        value=token,
        max_age=max_age,
        expires=expires_at,
        path="/",
        domain=settings.anonymous_cookie_domain,
        secure=settings.cookie_secure,
        httponly=True,
        samesite=settings.anonymous_cookie_samesite,
    )


def _new_identity(db_session: Session) -> tuple[AnonymousPrincipal, str, datetime]:
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(days=get_settings().anonymous_identity_ttl_days)
    token = secrets.token_urlsafe(32)
    user_id = f"anon_{uuid.uuid4().hex}"
    db_session.add(
        UserORM(
            user_id=user_id,
            role="citizen",
            preferred_dialect="ar-EG",
            created_at=now,
            last_active_at=now,
        )
    )
    db_session.add(
        AnonymousIdentityORM(
            user_id=user_id,
            token_hash=_token_digest(token),
            issued_at=now,
            expires_at=expires_at,
            last_seen_at=now,
        )
    )
    db_session.flush()
    return AnonymousPrincipal(user_id=user_id), token, expires_at


def _existing_principal(
    request: Request, db_session: Session
) -> AnonymousPrincipal | None:
    settings = get_settings()
    token = request.cookies.get(settings.anonymous_cookie_name)
    if not token:
        return None

    identity = db_session.scalar(
        select(AnonymousIdentityORM).where(
            AnonymousIdentityORM.token_hash == _token_digest(token),
            AnonymousIdentityORM.revoked_at.is_(None),
        )
    )
    if identity is None or _utc_datetime(identity.expires_at) <= datetime.now(timezone.utc):
        return None
    identity.last_seen_at = datetime.now(timezone.utc)
    return AnonymousPrincipal(user_id=identity.user_id)


def get_existing_anonymous_identity(
    request: Request,
    db_session: Session = Depends(get_db_session),
) -> AnonymousPrincipal | None:
    """Resolve a current identity without issuing a replacement cookie."""
    return _existing_principal(request, db_session)


def issue_anonymous_identity(
    response: Response, db_session: Session
) -> AnonymousPrincipal:
    """Create and persist a new identity before returning its cookie."""
    principal, token, expires_at = _new_identity(db_session)
    db_session.commit()
    _set_identity_cookie(response, token, expires_at)
    return principal


def get_anonymous_identity(
    request: Request,
    response: Response,
    db_session: Session = Depends(get_db_session),
) -> AnonymousPrincipal:
    """Resolve the current owner from an opaque HttpOnly cookie, issuing one if absent."""
    principal = _existing_principal(request, db_session)
    if principal is not None:
        return principal

    return issue_anonymous_identity(response, db_session)


def rotate_anonymous_identity(
    principal: AnonymousPrincipal, db_session: Session
) -> tuple[str, datetime]:
    identity = db_session.scalar(
        select(AnonymousIdentityORM)
        .where(
            AnonymousIdentityORM.user_id == principal.user_id,
            AnonymousIdentityORM.revoked_at.is_(None),
        )
        .with_for_update()
    )
    if identity is None or _utc_datetime(identity.expires_at) <= datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="Anonymous identity expired")

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(days=get_settings().anonymous_identity_ttl_days)
    token = secrets.token_urlsafe(32)
    identity.token_hash = _token_digest(token)
    identity.issued_at = now
    identity.expires_at = expires_at
    identity.last_seen_at = now
    return token, expires_at


def revoke_anonymous_identity(principal: AnonymousPrincipal, db_session: Session) -> None:
    identity = db_session.scalar(
        select(AnonymousIdentityORM).where(
            AnonymousIdentityORM.user_id == principal.user_id,
            AnonymousIdentityORM.revoked_at.is_(None),
        )
    )
    if identity is not None:
        identity.revoked_at = datetime.now(timezone.utc)


def clear_identity_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=settings.anonymous_cookie_name,
        path="/",
        domain=settings.anonymous_cookie_domain,
        secure=settings.cookie_secure,
        httponly=True,
        samesite=settings.anonymous_cookie_samesite,
    )


def require_same_origin(request: Request) -> None:
    """Reject browser mutations without an explicitly allowed Origin."""
    origin = request.headers.get("origin")
    fetch_site = request.headers.get("sec-fetch-site")
    allowed_origins = set(get_settings().allowed_origins)
    if (
        not origin
        or origin.rstrip("/") not in allowed_origins
        or fetch_site == "cross-site"
    ):
        raise HTTPException(status_code=403, detail="Cross-origin request rejected")


def set_rotated_identity_cookie(response: Response, token: str, expires_at: datetime) -> None:
    _set_identity_cookie(response, token, expires_at)
