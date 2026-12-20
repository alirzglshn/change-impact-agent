import hashlib

from tribunal.domain import DIGEST_BLOCK_BYTES, DIGEST_BLOCKS, JobState, demo_block, session_digest


def test_digest_workload_is_reproducible() -> None:
    blocks = [demo_block(i) for i in range(DIGEST_BLOCKS)]
    assert len(set(blocks)) == DIGEST_BLOCKS
    assert all(len(block) == DIGEST_BLOCK_BYTES for block in blocks)
    assert session_digest("test-token") == hashlib.sha256(b"test-token").hexdigest()


def test_only_completed_states_are_terminal() -> None:
    assert {state for state in JobState if state.terminal} == {JobState.SUCCEEDED, JobState.FAILED}
