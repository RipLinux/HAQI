import hashlib
import re

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.config import get_settings
from app.database import db_manager
from app.models import AnonymousIdentityORM
from main import app

ORIGIN = "http://testserver"


def _client() -> TestClient:
    return TestClient(app)


def _create_session(client: TestClient) -> str:
    response = client.post("/api/v1/sessions", headers={"Origin": ORIGIN})
    assert response.status_code == 200
    return response.json()["session"]["session_id"]


def test_cookie_identity_is_opaque_hashed_http_only_and_configurable():
    client = _client()
    created = client.post("/api/v1/sessions", headers={"Origin": ORIGIN})
    assert created.status_code == 200
    session_id = created.json()["session"]["session_id"]
    cookie_name = get_settings().anonymous_cookie_name
    token = client.cookies.get(cookie_name)
    assert token
    set_cookie = created.headers["set-cookie"].lower()
    assert "httponly" in set_cookie
    assert "samesite=lax" in set_cookie
    max_age_match = re.search(r"max-age=(\d+)", set_cookie)
    assert max_age_match
    max_age = int(max_age_match.group(1))
    assert 2_591_900 <= max_age <= 2_592_000
    assert "secure" not in set_cookie

    with db_manager.session_factory() as session:
        identity = session.scalar(
            select(AnonymousIdentityORM).where(
                AnonymousIdentityORM.user_id
                == client.get(
                    f"/api/v1/sessions/{session_id}",
                ).json()["session"]["user_id"]
            )
        )
        assert identity is not None
        assert identity.token_hash == hashlib.sha256(token.encode()).hexdigest()
        assert identity.token_hash != token

    cookie_header = client.get(
        f"/api/v1/sessions/{session_id}"
    ).headers.get("set-cookie", "")
    assert not cookie_header
    response = client.post("/api/v1/identity/rotate", headers={"Origin": ORIGIN})
    assert response.status_code == 200
    assert client.cookies.get(cookie_name) != token


def test_complete_session_crud_uses_the_cookie_identity():
    client = _client()
    session_id = _create_session(client)

    chat = client.post(
        "/api/v1/chat",
        headers={"Origin": ORIGIN},
        json={
            "question": "إجراءات بطاقة الرقم القومي؟",
            "user_id": "attacker-controlled",
            "session_id": session_id,
        },
    )
    assert chat.status_code == 200, chat.text
    assert chat.json()["user_id"] != "attacker-controlled"

    history = client.get(f"/api/v1/sessions/{session_id}")
    assert history.status_code == 200
    assert len(history.json()["session"]["messages"]) == 2
    assistant_message = history.json()["session"]["messages"][-1]
    assert assistant_message["generation"]["status"] == "not_attempted"

    feedback = client.post(
        "/api/v1/feedback",
        headers={"Origin": ORIGIN},
        json={"session_id": session_id, "rating": 5, "is_helpful": True},
    )
    assert feedback.status_code == 200

    deleted = client.delete(
        f"/api/v1/sessions/{session_id}",
        headers={"Origin": ORIGIN},
    )
    assert deleted.status_code == 200
    assert client.get(f"/api/v1/sessions/{session_id}").status_code == 404


def test_second_anonymous_user_cannot_access_or_mutate_another_conversation():
    owner = _client()
    owner_session_id = owner.post(
        "/api/v1/chat",
        headers={"Origin": ORIGIN},
        json={"question": "إجراءات بطاقة الرقم القومي؟"},
    ).json()["session_id"]
    assert owner.get(f"/api/v1/sessions/{owner_session_id}").status_code == 200

    other_user = _client()
    _create_session(other_user)
    other_history = other_user.get(f"/api/v1/sessions/{owner_session_id}")
    assert other_history.status_code == 404
    assert other_history.json()["detail"] == "Session not found"

    other_delete = other_user.delete(
        f"/api/v1/sessions/{owner_session_id}",
        headers={"Origin": ORIGIN},
    )
    assert other_delete.status_code == 404

    other_feedback = other_user.post(
        "/api/v1/feedback",
        headers={"Origin": ORIGIN},
        json={"session_id": owner_session_id, "rating": 1, "is_helpful": False},
    )
    assert other_feedback.status_code == 404

    other_chat = other_user.post(
        "/api/v1/chat",
        headers={"Origin": ORIGIN},
        json={
            "question": "متابعة",
            "session_id": owner_session_id,
            "user_id": owner.get(
                f"/api/v1/sessions/{owner_session_id}"
            ).json()["session"]["user_id"],
        },
    )
    assert other_chat.status_code == 404
    assert other_chat.json()["detail"] == "Conversation not found"

    assert owner.get(f"/api/v1/sessions/{owner_session_id}").status_code == 200


def test_state_changing_session_requests_reject_missing_or_untrusted_origin():
    no_origin = _client().post("/api/v1/sessions")
    foreign_origin = _client().post(
        "/api/v1/sessions",
        headers={"Origin": "https://attacker.example"},
    )
    assert no_origin.status_code == 403
    assert foreign_origin.status_code == 403


def test_rotation_invalidates_the_old_cookie_and_logout_revokes_identity():
    owner = _client()
    session_id = _create_session(owner)
    cookie_name = get_settings().anonymous_cookie_name
    old_token = owner.cookies.get(cookie_name)
    assert old_token

    rotated = owner.post("/api/v1/identity/rotate", headers={"Origin": ORIGIN})
    assert rotated.status_code == 200
    new_token = owner.cookies.get(cookie_name)
    assert new_token and new_token != old_token

    old_identity = _client()
    old_identity.cookies.set(cookie_name, old_token)
    assert old_identity.get(f"/api/v1/sessions/{session_id}").status_code == 404
    assert owner.get(f"/api/v1/sessions/{session_id}").status_code == 200

    logout = owner.post("/api/v1/identity/logout", headers={"Origin": ORIGIN})
    assert logout.status_code == 200
    assert "Max-Age=0" in logout.headers["set-cookie"]


def test_identity_rotation_and_logout_do_not_issue_identity_without_cookie():
    client = _client()
    with db_manager.session_factory() as session:
        before = session.scalar(select(func.count()).select_from(AnonymousIdentityORM))

    rotated = client.post("/api/v1/identity/rotate", headers={"Origin": ORIGIN})
    assert rotated.status_code == 401
    assert "set-cookie" not in rotated.headers

    logged_out = client.post("/api/v1/identity/logout", headers={"Origin": ORIGIN})
    assert logged_out.status_code == 200
    with db_manager.session_factory() as session:
        after = session.scalar(select(func.count()).select_from(AnonymousIdentityORM))
    assert after == before


def test_session_resource_requests_without_identity_do_not_mint_cookies():
    client = _client()
    session_id = "unknown-conversation"
    with db_manager.session_factory() as session:
        before = session.scalar(select(func.count()).select_from(AnonymousIdentityORM))

    responses = [
        client.get(f"/api/v1/sessions/{session_id}"),
        client.delete(
            f"/api/v1/sessions/{session_id}",
            headers={"Origin": ORIGIN},
        ),
        client.post(
            "/api/v1/feedback",
            headers={"Origin": ORIGIN},
            json={"session_id": session_id, "rating": 5, "is_helpful": True},
        ),
        client.post(
            "/api/v1/chat",
            headers={"Origin": ORIGIN},
            json={"question": "متابعة", "session_id": session_id},
        ),
    ]

    assert [response.status_code for response in responses] == [
        404,
        404,
        404,
        404,
    ]
    assert all("set-cookie" not in response.headers for response in responses)
    with db_manager.session_factory() as session:
        after = session.scalar(select(func.count()).select_from(AnonymousIdentityORM))
    assert after == before
