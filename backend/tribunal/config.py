from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL, make_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="TRIBUNAL_")

    database_url: str | None = None
    database_host: str = "db"
    database_password_file: Path = Path("/run/tribunal-db/password")
    frontend_port: int = 3000
    backend_port: int = 8000
    secure_cookies: bool = False
    allow_registration: bool = True
    session_hours: int = Field(default=24, ge=1, le=168)
    lease_seconds: int = Field(default=30, ge=5)
    worker_poll_seconds: float = Field(default=0.5, gt=0)
    event_poll_seconds: float = Field(default=0.5, gt=0)
    allowed_origins: str = ""

    def sqlalchemy_url(self) -> URL:
        if self.database_url:
            return make_url(self.database_url)
        return URL.create(
            "postgresql+psycopg",
            "tribunal",
            self.database_password_file.read_text().strip(),
            self.database_host,
            database="tribunal",
        )

    @property
    def browser_origins(self) -> set[str]:
        ports = (self.frontend_port, self.backend_port)
        local = {f"http://{host}:{port}" for host in ("localhost", "127.0.0.1") for port in ports}
        return local | {
            origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()
        }
