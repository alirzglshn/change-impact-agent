import os
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from tribunal.api import create_app
from tribunal.config import Settings
from tribunal.database import sessions_for


@pytest.fixture(scope="session")
def settings() -> Settings:
    url = os.environ.get("TRIBUNAL_TEST_DATABASE_URL")
    if not url:
        pytest.fail("Set TRIBUNAL_TEST_DATABASE_URL to a disposable PostgreSQL database.")
    result = Settings(database_url=url, event_poll_seconds=0.01)
    if result.sqlalchemy_url().database != "tribunal_test":
        pytest.fail("Integration tests require the disposable tribunal_test database.")
    return result


@pytest.fixture(scope="session")
def sessions(settings: Settings) -> Iterator[sessionmaker[Session]]:
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv(
            "TRIBUNAL_DATABASE_URL",
            settings.sqlalchemy_url().render_as_string(
                hide_password=False,
            ),
        )
        config = Config("alembic.ini")
        command.upgrade(config, "head")
        command.check(config)
        command.downgrade(config, "base")
        command.upgrade(config, "head")
    factory = sessions_for(settings)
    yield factory


@pytest.fixture(autouse=True)
def reset_db(request: pytest.FixtureRequest) -> None:
    if "sessions" in request.fixturenames:
        factory = request.getfixturevalue("sessions")
        with factory.begin() as db:
            db.execute(text("TRUNCATE users, login_sessions, jobs, job_events"))


@pytest.fixture
def client(settings: Settings, sessions: sessionmaker[Session]) -> Iterator[TestClient]:
    with TestClient(create_app(settings), base_url="http://localhost:8000") as test:
        yield test
