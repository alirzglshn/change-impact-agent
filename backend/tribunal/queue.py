from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, sessionmaker

from tribunal.database import Job, JobEvent
from tribunal.domain import JobState

MAX_ATTEMPTS = 3


@dataclass(frozen=True)
class Claim:
    job_id: UUID
    attempt: int


class JobQueue:
    def __init__(self, sessions: sessionmaker[Session], lease_seconds: int) -> None:
        self.sessions = sessions
        self.lease = timedelta(seconds=lease_seconds)

    def enqueue(self, owner: UUID, key: str) -> Job:
        with self.sessions.begin() as db:
            job = db.scalar(
                insert(Job)
                .values(owner_id=owner, idempotency_key=key)
                .on_conflict_do_nothing(constraint="job_owner_idempotency")
                .returning(Job)
            )
            if job is not None:
                self._event(db, job)
                return job
            return db.scalars(
                select(Job).where(Job.owner_id == owner, Job.idempotency_key == key)
            ).one()

    def for_owner(self, owner: UUID, job_id: UUID) -> Job | None:
        with self.sessions() as db:
            return db.scalar(select(Job).where(Job.id == job_id, Job.owner_id == owner))

    def list_for_owner(self, owner: UUID) -> list[Job]:
        with self.sessions() as db:
            return list(
                db.scalars(
                    select(Job)
                    .where(Job.owner_id == owner)
                    .order_by(Job.created_at.desc(), Job.id.desc())
                    .limit(50)
                )
            )

    def events_after(self, owner: UUID, job_id: UUID, sequence: int) -> list[JobEvent]:
        with self.sessions() as db:
            return list(
                db.scalars(
                    select(JobEvent)
                    .join(Job)
                    .where(Job.owner_id == owner, Job.id == job_id, JobEvent.sequence > sequence)
                    .order_by(JobEvent.sequence)
                )
            )

    def claim(self) -> Claim | None:
        with self.sessions.begin() as db:
            now = db.execute(select(func.now())).scalar_one()
            eligible = or_(
                (Job.state == JobState.QUEUED) & (Job.available_at <= now),
                (Job.state == JobState.RUNNING) & (Job.lease_until <= now),
            )
            job = db.scalar(
                select(Job)
                .where(eligible)
                .order_by(Job.available_at, Job.created_at, Job.id)
                .limit(1)
                .with_for_update(skip_locked=True)
            )
            if job is None:
                return None
            if job.attempts >= MAX_ATTEMPTS:
                job.state = JobState.FAILED
                job.lease_until = None
                job.error_code = "lease_expired"
                self._event(db, job)
                return None
            job.state = JobState.RUNNING
            job.attempts += 1
            job.progress = 0
            job.lease_until = now + self.lease
            self._event(db, job)
            return Claim(job.id, job.attempts)

    def progress(self, claim: Claim, percent: int) -> bool:
        if not 0 < percent < 100:
            raise ValueError("Progress must be between 1 and 99.")
        return self._update(claim, progress=percent)

    def succeed(self, claim: Claim, digest: str) -> bool:
        return self._update(claim, progress=100, digest=digest)

    def fail(self, claim: Claim) -> bool:
        return self._update(claim, failed=True)

    def _update(
        self,
        claim: Claim,
        *,
        progress: int = 0,
        digest: str | None = None,
        failed: bool = False,
    ) -> bool:
        with self.sessions.begin() as db:
            job = db.scalar(select(Job).where(Job.id == claim.job_id).with_for_update())
            now = db.execute(select(func.clock_timestamp())).scalar_one()
            if (
                job is None
                or job.state != JobState.RUNNING
                or job.attempts != claim.attempt
                or job.lease_until is None
                or job.lease_until <= now
            ):
                return False
            if failed:
                job.lease_until = None
                if job.attempts < MAX_ATTEMPTS:
                    job.state = JobState.QUEUED
                    job.available_at = now + timedelta(seconds=2 ** (job.attempts - 1))
                    job.progress = 0
                else:
                    job.state = JobState.FAILED
                    job.error_code = "task_failed"
            elif digest is not None:
                job.state = JobState.SUCCEEDED
                job.result_digest = digest
                job.progress = 100
                job.lease_until = None
            else:
                if progress <= job.progress:
                    raise ValueError("Progress must increase within an attempt.")
                job.progress = progress
                job.lease_until = now + self.lease
            self._event(db, job)
            return True

    @staticmethod
    def _event(db: Session, job: Job) -> None:
        job.updated_at = db.execute(select(func.clock_timestamp())).scalar_one()
        previous = db.scalar(select(func.max(JobEvent.sequence)).where(JobEvent.job_id == job.id))
        db.add(
            JobEvent(
                job_id=job.id,
                sequence=(previous or 0) + 1,
                state=job.state,
                progress=job.progress,
                attempt=job.attempts,
                result_digest=job.result_digest,
                error_code=job.error_code,
            )
        )
