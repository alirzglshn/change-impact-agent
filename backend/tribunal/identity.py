import secrets
from datetime import UTC, datetime, timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, sessionmaker

from tribunal.database import LoginSession, User
from tribunal.domain import Role, session_digest


class Identity:
    def __init__(self, sessions: sessionmaker[Session], session_hours: int) -> None:
        self.sessions = sessions
        self.session_hours = session_hours
        self.passwords = PasswordHasher()
        self.dummy_hash = self.passwords.hash(secrets.token_urlsafe(32))

    def register(self, username: str, password: str) -> User | None:
        password_hash = self.passwords.hash(password)
        with self.sessions.begin() as db:
            return db.scalar(
                insert(User)
                .values(username=username, password_hash=password_hash, role=Role.MEMBER)
                .on_conflict_do_nothing(index_elements=[User.username])
                .returning(User)
            )

    def login(self, username: str, password: str) -> str | None:
        with self.sessions() as db:
            user = db.scalar(select(User).where(User.username == username))
        password_hash = user.password_hash if user else self.dummy_hash
        try:
            self.passwords.verify(password_hash, password)
        except VerifyMismatchError:
            return None
        if user is None:
            return None
        token = secrets.token_urlsafe(32)
        now = datetime.now(UTC)
        with self.sessions.begin() as db:
            db.execute(delete(LoginSession).where(LoginSession.expires_at <= now))
            db.add(
                LoginSession(
                    digest=session_digest(token),
                    user_id=user.id,
                    expires_at=now + timedelta(hours=self.session_hours),
                )
            )
        return token

    def resolve(self, token: str) -> User | None:
        with self.sessions() as db:
            return db.scalar(
                select(User)
                .join(LoginSession)
                .where(
                    LoginSession.digest == session_digest(token),
                    LoginSession.expires_at > datetime.now(UTC),
                )
            )

    def logout(self, token: str) -> None:
        with self.sessions.begin() as db:
            db.execute(delete(LoginSession).where(LoginSession.digest == session_digest(token)))
