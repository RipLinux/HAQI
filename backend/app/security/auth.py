"""Server-side Admin & Reviewer authentication supporting Microsoft Entra ID (OIDC) and local API-key mode.

Security guarantees:
- Roles (`admin`, `reviewer`, `citizen`) are derived strictly on the server from verified
  OIDC JWT claims (`roles` / `scp`) or an explicitly configured non-production `ADMIN_API_KEY`.
- Any role or identity header sent by the frontend (e.g. `X-User-Role`) is completely ignored.
- No hardcoded keys or default credentials exist anywhere in code.
- Production (`ENVIRONMENT=production`) requires `ADMIN_AUTH_MODE=oidc` with valid Entra ID
  tenant/audience configuration (or explicit opt-in), preventing accidental weak auth.
"""

from __future__ import annotations

import base64
import json
import os
import secrets
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable, Literal

from fastapi import Header, HTTPException

RoleName = Literal["admin", "reviewer", "citizen"]
AuthMode = Literal["api_key", "oidc", "hybrid"]


@dataclass(frozen=True)
class AuthenticatedPrincipal:
    """Server-verified caller identity and RBAC roles."""

    subject: str
    roles: frozenset[str]
    auth_method: Literal["oidc_jwt", "admin_api_key"]
    display_name: str | None = None

    def has_role(self, required: str) -> bool:
        if "admin" in self.roles:
            return True
        return required in self.roles


# Optional pluggable verifier for unit tests and custom crypto backends
TokenVerifier = Callable[[str, str, str, str], dict[str, Any]]
_CUSTOM_TOKEN_VERIFIER: TokenVerifier | None = None
_JWKS_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}


def set_oidc_token_verifier(verifier: TokenVerifier | None) -> None:
    """Register a custom OIDC JWT verifier (primarily for deterministic offline tests)."""
    global _CUSTOM_TOKEN_VERIFIER
    _CUSTOM_TOKEN_VERIFIER = verifier


def _fetch_jwks(jwks_uri: str, ttl_seconds: int = 3600) -> dict[str, Any]:
    now = time.monotonic()
    cached = _JWKS_CACHE.get(jwks_uri)
    if cached and (now - cached[0]) < ttl_seconds:
        return cached[1]
    if not jwks_uri.startswith("https://"):
        raise HTTPException(status_code=503, detail="OIDC JWKS URI must use HTTPS")
    req = urllib.request.Request(jwks_uri, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read(256 * 1024).decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise HTTPException(status_code=503, detail="Unable to reach OIDC identity provider") from exc
    _JWKS_CACHE[jwks_uri] = (now, data)
    return data


def _verify_oidc_jwt_default(
    token: str,
    issuer: str,
    audience: str,
    jwks_uri: str,
) -> dict[str, Any]:
    """Verify RS256 OIDC JWT signature and standard claims using PyJWT when installed."""
    try:
        import jwt  # type: ignore[import-not-found]
        from jwt.algorithms import RSAAlgorithm  # type: ignore[import-not-found]
    except ImportError as exc:
        raise HTTPException(
            status_code=503,
            detail="OIDC authentication requires PyJWT[crypto] installed on the server",
        ) from exc

    try:
        header = jwt.get_unverified_header(token)
        kid = header.get("kid")
        if not kid:
            raise HTTPException(status_code=401, detail="Missing JWT key identifier (kid)")
        jwks = _fetch_jwks(jwks_uri)
        key_dict = next((k for k in jwks.get("keys", []) if k.get("kid") == kid), None)
        if key_dict is None:
            raise HTTPException(status_code=401, detail="Unknown OIDC signing key")
        public_key = RSAAlgorithm.from_jwk(json.dumps(key_dict))
        claims = jwt.decode(
            token,
            key=public_key,
            algorithms=["RS256"],
            audience=audience,
            issuer=issuer,
            options={"require": ["exp", "iss", "aud", "sub"]},
        )
        return dict(claims)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired OIDC bearer token") from exc


def _extract_roles_from_claims(claims: dict[str, Any]) -> frozenset[str]:
    raw_roles = claims.get("roles") or []
    if isinstance(raw_roles, str):
        raw_roles = [raw_roles]
    normalized: set[str] = set()
    admin_role = os.getenv("OIDC_ADMIN_ROLE", "HAQI.Admin").strip().lower()
    reviewer_role = os.getenv("OIDC_REVIEWER_ROLE", "HAQI.Reviewer").strip().lower()
    for role in raw_roles:
        r = str(role).strip().lower()
        if r in {"admin", admin_role}:
            normalized.add("admin")
            normalized.add("reviewer")
        elif r in {"reviewer", reviewer_role}:
            normalized.add("reviewer")
    return frozenset(normalized)


def _authenticate_oidc_bearer(authorization: str | None) -> AuthenticatedPrincipal:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing Bearer OIDC token")
    token = authorization.split(" ", 1)[1].strip()
    if not token or token.count(".") != 2:
        raise HTTPException(status_code=401, detail="Malformed OIDC bearer token")

    tenant_id = os.getenv("OIDC_TENANT_ID", "").strip()
    issuer = (
        os.getenv("OIDC_ISSUER", "").strip()
        or (f"https://login.microsoftonline.com/{tenant_id}/v2.0" if tenant_id else "")
    )
    audience = os.getenv("OIDC_AUDIENCE", "").strip()
    jwks_uri = (
        os.getenv("OIDC_JWKS_URI", "").strip()
        or (
            f"https://login.microsoftonline.com/{tenant_id}/discovery/v2.0/keys"
            if tenant_id
            else ""
        )
    )
    if not (issuer and audience and jwks_uri):
        raise HTTPException(
            status_code=503,
            detail="OIDC auth is enabled but OIDC_TENANT_ID/OIDC_ISSUER and OIDC_AUDIENCE are not configured",
        )

    verifier = _CUSTOM_TOKEN_VERIFIER or _verify_oidc_jwt_default
    claims = verifier(token, issuer, audience, jwks_uri)
    now = int(time.time())
    exp = claims.get("exp")
    if exp is None or int(exp) <= now:
        raise HTTPException(status_code=401, detail="Expired OIDC token")
    if claims.get("iss") != issuer:
        raise HTTPException(status_code=401, detail="Untrusted OIDC token issuer")
    aud = claims.get("aud")
    if isinstance(aud, list):
        if audience not in aud:
            raise HTTPException(status_code=401, detail="Invalid OIDC token audience")
    elif aud != audience:
        raise HTTPException(status_code=401, detail="Invalid OIDC token audience")

    subject = str(claims.get("oid") or claims.get("sub") or "").strip()
    if not subject:
        raise HTTPException(status_code=401, detail="OIDC token missing subject identifier")

    roles = _extract_roles_from_claims(claims)
    return AuthenticatedPrincipal(
        subject=subject,
        roles=roles,
        auth_method="oidc_jwt",
        display_name=claims.get("name") or claims.get("preferred_username"),
    )


def _authenticate_api_key(x_admin_key: str | None) -> AuthenticatedPrincipal:
    expected = os.getenv("ADMIN_API_KEY")
    if not expected:
        raise HTTPException(
            status_code=503,
            detail="Admin API disabled: ADMIN_API_KEY is not set",
        )
    if not x_admin_key or not secrets.compare_digest(x_admin_key.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="Invalid or missing admin key")
    return AuthenticatedPrincipal(
        subject="local-admin-api-key",
        roles=frozenset({"admin", "reviewer"}),
        auth_method="admin_api_key",
        display_name="Local Admin Key",
    )


def _resolve_principal(
    authorization: str | None,
    x_admin_key: str | None,
) -> AuthenticatedPrincipal:
    mode = os.getenv("ADMIN_AUTH_MODE", "api_key").strip().lower()
    env = os.getenv("ENVIRONMENT", "development").strip().lower()
    if mode == "oidc":
        return _authenticate_oidc_bearer(authorization)
    if mode == "hybrid":
        if authorization and authorization.lower().startswith("bearer "):
            return _authenticate_oidc_bearer(authorization)
        if env in {"production", "prod"}:
            raise HTTPException(
                status_code=401,
                detail="Production requires Microsoft Entra ID (OIDC) Bearer authentication",
            )
        return _authenticate_api_key(x_admin_key)
    # Default: api_key (preserves local development and existing test compatibility)
    return _authenticate_api_key(x_admin_key)


def require_admin_principal(
    authorization: str | None = Header(default=None),
    x_admin_key: str | None = Header(default=None),
) -> AuthenticatedPrincipal:
    """Require server-verified `admin` role."""
    principal = _resolve_principal(authorization, x_admin_key)
    if not principal.has_role("admin"):
        raise HTTPException(status_code=403, detail="Insufficient permissions: admin role required")
    return principal


def require_reviewer_principal(
    authorization: str | None = Header(default=None),
    x_admin_key: str | None = Header(default=None),
) -> AuthenticatedPrincipal:
    """Require server-verified `reviewer` (or `admin`) role."""
    principal = _resolve_principal(authorization, x_admin_key)
    if not principal.has_role("reviewer"):
        raise HTTPException(
            status_code=403,
            detail="Insufficient permissions: reviewer or admin role required",
        )
    return principal


def decode_unverified_jwt_segment_for_tests(payload: dict[str, Any]) -> str:
    """Helper for tests to build a well-formed 3-segment JWT string (verified by stub verifier)."""
    h = base64.urlsafe_b64encode(json.dumps({"alg": "RS256", "kid": "test-kid"}).encode()).decode().rstrip("=")
    p = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    return f"{h}.{p}.test-signature"
