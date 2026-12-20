# ADR 0002 · Technology and persistence

**Status** Accepted for Phases 0–1.

FastAPI and Pydantic provide typed HTTP contracts and generated API documentation. React and
TypeScript provide the browser application. SQLAlchemy maps persisted state and Alembic owns the
schema history. PostgreSQL provides durable transactions, foreign keys, check constraints, and row
locks. Application startup waits for a one-shot migration process.

Identity uses a unique normalized username and an Argon2id password hash. Revocable sessions
persist only token digests and expiration times. The member role may enqueue jobs. The viewer role
may read owned jobs if granted by a trusted operator. Job ownership applies independently of role.

Job snapshots and their events are written in one transaction. The queue reads jobs with a short
transaction and returns detached records. Readiness requires the database migration revision to
match the application schema head. Integration tests use a disposable PostgreSQL database to
exercise the real dialect.
