from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

from sqlalchemy import update
from sqlalchemy.orm import Session, sessionmaker

from tribunal.database import Job
from tribunal.identity import Identity
from tribunal.queue import JobQueue


def test_concurrent_enqueue_and_recovery(sessions: sessionmaker[Session]) -> None:
    user = Identity(sessions, 24).register("job-owner", "test-password")
    assert user is not None
    queue = JobQueue(sessions, 30)
    with ThreadPoolExecutor(4) as threads:
        ids = list(threads.map(lambda _: queue.enqueue(user.id, "one-key-123").id, range(8)))
        claims = list(threads.map(lambda _: queue.claim(), range(4)))
    assert len(set(ids)) == 1
    active = [claim for claim in claims if claim is not None]
    assert len(active) == 1
    first = active[0]
    assert first.attempt == 1
    assert queue.progress(first, 50)
    with sessions.begin() as db:
        db.execute(
            update(Job)
            .where(Job.id == first.job_id)
            .values(
                lease_until=datetime.now(UTC) - timedelta(seconds=1),
            )
        )
    second = queue.claim()
    assert second is not None
    assert second.attempt == 2
    assert not queue.succeed(first, "a" * 64)
    assert queue.succeed(second, "b" * 64)
    assert [event.state for event in queue.events_after(user.id, first.job_id, 0)] == [
        "queued",
        "running",
        "running",
        "running",
        "succeeded",
    ]


def test_failed_jobs_retry_and_stop(sessions: sessionmaker[Session]) -> None:
    user = Identity(sessions, 24).register("job-owner", "test-password")
    assert user is not None
    queue = JobQueue(sessions, 30)
    job = queue.enqueue(user.id, "one-key-123")
    for attempt in (1, 2, 3):
        claim = queue.claim()
        assert claim is not None
        assert claim.attempt == attempt
        assert queue.fail(claim)
        assert queue.claim() is None
        with sessions.begin() as db:
            db.execute(
                update(Job)
                .where(Job.id == job.id)
                .values(
                    available_at=datetime.now(UTC) - timedelta(seconds=1),
                )
            )
    result = queue.for_owner(user.id, job.id)
    assert result is not None
    assert result.state == "failed"
    assert result.error_code == "task_failed"
    assert result.attempts == 3
