# ADR 0004 · Local deployment

**Status** Accepted for Phases 0–1.

Docker Compose is the primary deploy target. PostgreSQL stores data in a persistent named volume.
A one-shot service generates a cryptographically random database password on first startup and
persists it in a private volume. It is mounted read-only in the database, API, worker, and migration
services. Back up the database and credential volumes together if preserving the installation.

Serve on loopback with a browser frontend on port 3000 and the FastAPI API on port 8000 by default.
The frontend proxies only the versioned API on its own origin. Only the API is connected to both
the web and data network. Application processes run as non-root, with a one-shot initializer that
writes to the credential volume. Database traffic stays inside the private network.

Phase 1 has no model process. Later phases can add an opt-in Ollama service with a persistent model
volume, a separately documented explicit download command, a local provider capability check, and
limits suitable for the target machine. Verify model license, availability, disk footprint, RAM,
context size, structured output, and tool behavior before selecting a default.
