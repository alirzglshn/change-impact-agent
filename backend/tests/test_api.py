import hashlib
import json
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session, sessionmaker

from tribunal.api import COOKIE, create_app
from tribunal.config import Settings
from tribunal.database import LoginSession, User
from tribunal.queue import JobQueue
from tribunal.worker import work_once

PASSWORD = "local passphrase for tests"


def account(client: TestClient, username: str) -> None:
    credentials = {"username": username, "password": PASSWORD}
    assert client.post("/api/v1/auth/register", json=credentials).status_code == 201
    result = client.post("/api/v1/auth/login", json=credentials)
    assert result.status_code == 200
    assert "HttpOnly" in result.headers["set-cookie"]
    assert "SameSite=strict" in result.headers["set-cookie"]


def test_identity_and_revocation(client: TestClient, sessions: sessionmaker[Session]) -> None:
    forbidden = client.get("/api/v1/jobs")
    assert forbidden.status_code == 401
    assert forbidden.json()["error"]["request_id"] == forbidden.headers["x-request-id"]
    account(client, "Alice")
    assert client.get("/api/v1/auth/me").json()["username"] == "alice"
    credentials = {"username": "alice", "password": PASSWORD}
    assert client.post("/api/v1/auth/register", json=credentials).status_code == 409
    assert (
        client.post(
            "/api/v1/auth/login",
            json={
                **credentials,
                "password": "wrong",
            },
        ).status_code
        == 401
    )
    token = client.cookies[COOKIE]
    with sessions() as db:
        account_record = db.scalars(select(User)).one()
        assert account_record.password_hash.startswith("$argon2id$")
        stored = db.scalars(select(LoginSession)).one()
        assert stored.digest == hashlib.sha256(token.encode()).hexdigest()
    assert client.post("/api/v1/auth/logout").status_code == 204
    client.cookies.set(COOKIE, token)
    assert client.get("/api/v1/auth/me").status_code == 401


def test_cookie_expiry_and_browser_boundaries(
    client: TestClient,
    sessions: sessionmaker[Session],
) -> None:
    assert client.get("/health/live").status_code == 200
    assert client.get("/health/ready").status_code == 200
    assert client.get("/health/live", headers={"Host": "other.example"}).status_code == 400
    assert (
        client.post(
            "/api/v1/auth/logout",
            headers={
                "Origin": "https://other.example",
            },
        ).status_code
        == 403
    )
    account(client, "alice")
    with sessions.begin() as db:
        db.execute(update(LoginSession).values(expires_at=datetime.now(UTC) - timedelta(seconds=1)))
    assert client.get("/api/v1/auth/me").status_code == 401


def test_job_ownership_idempotency_and_event_replay(
    client: TestClient,
    settings: Settings,
    sessions: sessionmaker[Session],
) -> None:
    account(client, "alice")
    headers = {"Idempotency-Key": "client-retry-1"}
    first = client.post("/api/v1/jobs/demo", headers=headers)
    assert first.status_code == 202
    job_id = first.json()["id"]
    assert client.post("/api/v1/jobs/demo", headers=headers).json()["id"] == job_id
    assert len(client.get("/api/v1/jobs").json()) == 1

    with TestClient(create_app(settings), base_url="http://localhost:8000") as other:
        account(other, "bob")
        assert other.get("/api/v1/jobs").json() == []
        assert other.get(f"/api/v1/jobs/{job_id}").status_code == 404
        assert other.get(f"/api/v1/jobs/{job_id}/events").status_code == 404
        with sessions.begin() as db:
            db.execute(update(User).where(User.username == "bob").values(role="viewer"))
        assert other.post("/api/v1/jobs/demo", headers=headers).status_code == 403

    assert work_once(JobQueue(sessions, 30))
    path = f"/api/v1/jobs/{job_id}"
    actual = client.get(path).json()
    expected = hashlib.sha256(b"".join(bytes([i]) * 1048576 for i in range(8))).hexdigest()
    assert actual["result_digest"] == expected
    assert actual["state"] == "succeeded"
    history = client.get(path + "/events", headers={"Last-Event-ID": "2"})
    assert history.headers["content-type"].startswith("text/event-stream")
    ids = [int(line.split(": ")[1]) for line in history.text.splitlines() if line.startswith("id:")]
    assert ids == list(range(3, 11))
    events = [
        json.loads(line.removeprefix("data: "))
        for line in history.text.splitlines()
        if line.startswith("data:")
    ]
    assert events[-1]["state"] == "succeeded"
    assert events[-1]["result_digest"] == expected
    assert client.get(path + "/events", headers={"Last-Event-ID": "bad"}).status_code == 400
