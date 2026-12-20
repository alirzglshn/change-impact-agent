import hashlib
from enum import StrEnum


class Role(StrEnum):
    MEMBER = "member"
    VIEWER = "viewer"


class JobState(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"

    @property
    def terminal(self) -> bool:
        return self in (self.SUCCEEDED, self.FAILED)


DIGEST_BLOCKS = 8
DIGEST_BLOCK_BYTES = 1024 * 1024


def demo_block(index: int) -> bytes:
    """A deterministic byte stream representing a small integrity-check workload."""
    return bytes([index]) * DIGEST_BLOCK_BYTES


def session_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
