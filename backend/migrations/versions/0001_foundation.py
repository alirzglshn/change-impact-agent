"""Tables for users, login sessions, jobs, and job events."""

from datetime import datetime

import sqlalchemy as sa
from alembic import op

revision = "0001_foundation"
down_revision = None
branch_labels = None
depends_on = None


def timestamp(name: str) -> sa.Column[datetime]:
    return sa.Column(name, sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now())


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("username", sa.String(64), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.String(16), nullable=False),
        timestamp("created_at"),
        sa.CheckConstraint("role IN ('member', 'viewer')", name="user_role"),
    )
    op.create_table(
        "login_sessions",
        sa.Column("digest", sa.String(64), primary_key=True),
        sa.Column(
            "user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_login_sessions_user_id", "login_sessions", ["user_id"])
    op.create_index("ix_login_sessions_expires_at", "login_sessions", ["expires_at"])
    op.create_table(
        "jobs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "owner_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("idempotency_key", sa.String(64), nullable=False),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("progress", sa.Integer(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        timestamp("available_at"),
        sa.Column("lease_until", sa.DateTime(timezone=True)),
        sa.Column("result_digest", sa.String(64)),
        sa.Column("error_code", sa.String(64)),
        timestamp("created_at"),
        timestamp("updated_at"),
        sa.UniqueConstraint("owner_id", "idempotency_key", name="job_owner_idempotency"),
        sa.CheckConstraint(
            "state IN ('queued', 'running', 'succeeded', 'failed')", name="job_state"
        ),
        sa.CheckConstraint("progress BETWEEN 0 AND 100", name="job_progress"),
        sa.CheckConstraint("attempts BETWEEN 0 AND 3", name="job_attempts"),
        sa.CheckConstraint("(state = 'running') = (lease_until IS NOT NULL)", name="job_lease"),
        sa.CheckConstraint(
            "(state = 'succeeded') = (result_digest IS NOT NULL)", name="job_result"
        ),
        sa.CheckConstraint("(state = 'failed') = (error_code IS NOT NULL)", name="job_error"),
    )
    op.create_index("ix_jobs_claim", "jobs", ["state", "available_at", "created_at"])
    op.create_index("ix_jobs_expired_lease", "jobs", ["state", "lease_until"])
    op.create_table(
        "job_events",
        sa.Column(
            "job_id",
            sa.Uuid(),
            sa.ForeignKey("jobs.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("sequence", sa.Integer(), primary_key=True, autoincrement=False),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("progress", sa.Integer(), nullable=False),
        sa.Column("attempt", sa.Integer(), nullable=False),
        sa.Column("result_digest", sa.String(64)),
        sa.Column("error_code", sa.String(64)),
        timestamp("created_at"),
        sa.CheckConstraint(
            "state IN ('queued', 'running', 'succeeded', 'failed')", name="job_event_state"
        ),
        sa.CheckConstraint("progress BETWEEN 0 AND 100", name="job_event_progress"),
    )


def downgrade() -> None:
    for table in ("job_events", "jobs", "login_sessions", "users"):
        op.drop_table(table)
