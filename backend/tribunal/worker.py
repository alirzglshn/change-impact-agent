import hashlib
import logging
import signal
from pathlib import Path
from threading import Event

from sqlalchemy.exc import OperationalError

from tribunal.config import Settings
from tribunal.database import sessions_for
from tribunal.domain import DIGEST_BLOCKS, demo_block
from tribunal.logs import configure_logging
from tribunal.queue import Claim, JobQueue

logger = logging.getLogger(__name__)
HEARTBEAT = Path("/tmp/tribunal-worker-heartbeat")


def run_digest(queue: JobQueue, claim: Claim) -> None:
    digest = hashlib.sha256()
    for index in range(DIGEST_BLOCKS):
        digest.update(demo_block(index))
        if index + 1 < DIGEST_BLOCKS:
            if not queue.progress(claim, (index + 1) * 100 // DIGEST_BLOCKS):
                return
    queue.succeed(claim, digest.hexdigest())


def work_once(queue: JobQueue) -> bool:
    claim = queue.claim()
    if claim is None:
        return False
    logger.info("job_claimed", extra={"job_id": str(claim.job_id), "attempt": claim.attempt})
    try:
        run_digest(queue, claim)
    except OperationalError:
        # An expired lease lets the worker retry the job.
        raise
    except Exception:
        logger.exception(
            "job_failed", extra={"job_id": str(claim.job_id), "attempt": claim.attempt}
        )
        queue.fail(claim)
    return True


def main() -> None:
    configure_logging()
    settings = Settings()
    queue = JobQueue(sessions_for(settings), settings.lease_seconds)
    stopping = Event()

    def stop(signum: int, frame: object) -> None:
        stopping.set()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    while not stopping.is_set():
        try:
            worked = work_once(queue)
            HEARTBEAT.touch()
            if worked:
                continue
        except OperationalError:
            logger.warning("worker_database_unavailable")
        stopping.wait(settings.worker_poll_seconds)


if __name__ == "__main__":
    main()
