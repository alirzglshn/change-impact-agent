import asyncio
import logging
import re
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from datetime import datetime
from typing import Annotated
from uuid import UUID, uuid4

from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, SecretStr, StringConstraints
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import JSONResponse, StreamingResponse

from tribunal.config import Settings
from tribunal.database import User, sessions_for
from tribunal.domain import JobState, Role
from tribunal.identity import Identity
from tribunal.logs import configure_logging
from tribunal.queue import JobQueue

logger = logging.getLogger(__name__)
COOKIE = "tribunal_session"
Username = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        min_length=3,
        max_length=64,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*$",
    ),
]


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: Username
    password: SecretStr


class UserView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    username: str
    role: Role


class JobView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    state: JobState
    progress: int
    attempts: int
    result_digest: str | None
    error_code: str | None
    created_at: datetime
    updated_at: datetime


class EventView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    sequence: int
    state: JobState
    progress: int
    attempt: int
    result_digest: str | None
    error_code: str | None


def error(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(status, detail={"code": code, "message": message})


def error_response(request: Request, status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        {"error": {"code": code, "message": message, "request_id": request.state.request_id}},
        status_code=status,
    )


def create_app(settings: Settings) -> FastAPI:
    schema_head = ScriptDirectory.from_config(Config("alembic.ini")).get_current_head()
    sessions = sessions_for(settings)
    identity = Identity(sessions, settings.session_hours)
    queue = JobQueue(sessions, settings.lease_seconds)
    app = FastAPI(title="Change Impact Tribunal", version="0.1.0")
    router = APIRouter(prefix="/api/v1")

    @app.middleware("http")
    async def request_context(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        request.state.request_id = uuid4().hex
        start = time.monotonic()
        origin = request.headers.get("origin")
        try:
            if request.url.hostname not in {"localhost", "127.0.0.1"}:
                response: Response = error_response(request, 400, "invalid_host", "Invalid host.")
            elif request.method not in {"GET", "HEAD", "OPTIONS"} and (
                (origin is not None and origin not in settings.browser_origins)
                or request.headers.get("sec-fetch-site") == "cross-site"
            ):
                response = error_response(
                    request, 403, "invalid_origin", "Cross-site request denied."
                )
            else:
                response = await call_next(request)
        except SQLAlchemyError:
            logger.exception("database_error", extra={"request_id": request.state.request_id})
            response = error_response(request, 503, "database_error", "Database unavailable.")
        except Exception:
            logger.exception("request_error", extra={"request_id": request.state.request_id})
            response = error_response(request, 500, "internal_error", "An internal error occurred.")
        response.headers["X-Request-ID"] = request.state.request_id
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        logger.info(
            "request_complete",
            extra={
                "request_id": request.state.request_id,
                "method": request.method,
                "status": response.status_code,
                "duration_ms": round((time.monotonic() - start) * 1000),
            },
        )
        return response

    @app.exception_handler(StarletteHTTPException)
    async def handle_http(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        if isinstance(exc.detail, dict):
            return error_response(
                request, exc.status_code, exc.detail["code"], exc.detail["message"]
            )
        code = {404: "not_found", 405: "method_not_allowed"}.get(exc.status_code, "http_error")
        return error_response(request, exc.status_code, code, "The request could not be completed.")

    @app.exception_handler(RequestValidationError)
    async def handle_validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        return error_response(request, 422, "invalid_request", "Check the submitted fields.")

    @app.get("/health/live")
    def live() -> dict[str, str]:
        return {"status": "alive"}

    @app.get("/health/ready")
    def ready() -> dict[str, str]:
        with sessions() as db:
            version = db.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
            if version != schema_head:
                raise error(503, "schema_not_ready", "Database migration required.")
        return {"status": "ready"}

    def authenticated(request: Request) -> User:
        token = request.cookies.get(COOKIE, "")
        user = identity.resolve(token) if len(token) == 43 else None
        if user is None:
            raise error(401, "authentication_required", "Sign in to continue.")
        return user

    def owned(user: User, job_id: UUID) -> JobView:
        job = queue.for_owner(user.id, job_id)
        if job is None:
            raise error(404, "job_not_found", "Job not found.")
        return JobView.model_validate(job)

    @router.post("/auth/register", status_code=201)
    def register(values: Credentials) -> UserView:
        if not settings.allow_registration:
            raise error(403, "registration_disabled", "Registration is disabled.")
        password = values.password.get_secret_value()
        if not 12 <= len(password) <= 128:
            raise error(422, "invalid_password", "Use a password of 12 to 128 characters.")
        user = identity.register(values.username, password)
        if not user:
            raise error(409, "username_unavailable", "Username is already in use.")
        return UserView.model_validate(user)

    @router.post("/auth/login")
    def login(values: Credentials, response: Response) -> dict[str, str]:
        password = values.password.get_secret_value()
        token = identity.login(values.username, password) if len(password) <= 128 else None
        if token is None:
            raise error(401, "invalid_credentials", "Username or password is incorrect.")
        response.set_cookie(
            COOKIE,
            token,
            max_age=settings.session_hours * 3600,
            httponly=True,
            secure=settings.secure_cookies,
            samesite="strict",
        )
        return {"status": "signed_in"}

    @router.get("/auth/me")
    def me(user: User = Depends(authenticated)) -> UserView:
        return UserView.model_validate(user)

    @router.post("/auth/logout", status_code=204)
    def logout(request: Request, response: Response) -> None:
        token = request.cookies.get(COOKIE, "")
        if len(token) == 43:
            identity.logout(token)
        response.delete_cookie(
            COOKIE, httponly=True, secure=settings.secure_cookies, samesite="strict"
        )

    @router.post("/jobs/demo", status_code=202)
    def start_job(
        key: Annotated[str, Header(alias="Idempotency-Key", pattern=r"^[A-Za-z0-9_-]{8,64}$")],
        user: User = Depends(authenticated),
    ) -> JobView:
        if user.role != Role.MEMBER:
            raise error(403, "job_creation_denied", "This account cannot create jobs.")
        return JobView.model_validate(queue.enqueue(user.id, key))

    @router.get("/jobs")
    def list_jobs(user: User = Depends(authenticated)) -> list[JobView]:
        return [JobView.model_validate(job) for job in queue.list_for_owner(user.id)]

    @router.get("/jobs/{job_id}")
    def get_job(job_id: UUID, user: User = Depends(authenticated)) -> JobView:
        return owned(user, job_id)

    @router.get("/jobs/{job_id}/events")
    def events(
        job_id: UUID,
        request: Request,
        last_id: Annotated[str, Header(alias="Last-Event-ID")] = "0",
        user: User = Depends(authenticated),
    ) -> StreamingResponse:
        job = owned(user, job_id)
        if not re.fullmatch(r"[0-9]{1,9}", last_id):
            raise error(400, "invalid_event_cursor", "Invalid event cursor.")
        initial_cursor = int(last_id)
        token = request.cookies[COOKIE]

        async def stream() -> AsyncIterator[str]:
            cursor = initial_cursor
            last_sent_at = time.monotonic()
            yield "retry: 1000\n\n"
            while not await request.is_disconnected():
                try:
                    active_user = await run_in_threadpool(identity.resolve, token)
                    if active_user is None:
                        yield "event: session-expired\ndata: {}\n\n"
                        return
                    batch = await run_in_threadpool(queue.events_after, user.id, job_id, cursor)
                except SQLAlchemyError:
                    logger.warning(
                        "stream_database_unavailable",
                        extra={
                            "request_id": request.state.request_id,
                            "job_id": str(job_id),
                        },
                    )
                    return
                for event in batch:
                    view = EventView.model_validate(event)
                    cursor = view.sequence
                    last_sent_at = time.monotonic()
                    yield f"id: {cursor}\nevent: progress\ndata: {view.model_dump_json()}\n\n"
                    if view.state.terminal:
                        return
                if job.state.terminal:
                    return
                if time.monotonic() - last_sent_at >= 15:
                    last_sent_at = time.monotonic()
                    yield ": keepalive\n\n"
                await asyncio.sleep(settings.event_poll_seconds)

        return StreamingResponse(
            stream(),
            media_type="text/event-stream",
            headers={
                "X-Accel-Buffering": "no",
            },
        )

    app.include_router(router)
    return app


def production_app() -> FastAPI:
    configure_logging()
    return create_app(Settings())
