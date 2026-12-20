# ADR 0001 · Modular monolith

**Status** Accepted for Phases 0–1.

Use one Python application and PostgreSQL schema. Run the REST API and queue worker as processes
from the same image. React is a browser client built separately. The API and worker share domain
rules and persistence conventions without requiring service-to-service RPC or a message broker.

The current modules are identity, queue, worker, database, and HTTP transport. Domain constants and
state rules live in tribunal.domain. The HTTP transport handles validation, sessions, errors and
external formats. The worker handles the phase-specific job. PostgreSQL adapters own transactions
and row locking. Add feature boundaries as their first workflows arrive. Future modules should
send immutable identifiers and validated data across boundaries and keep HTTP objects out of domain
logic.

A service split would add network failure modes, deployment overhead, and distributed state
coordination early. The shared schema and deployment release reduce initial overhead while module
ownership and transaction boundaries constrain coupling.
