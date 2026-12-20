# Threat model

The current deployment assumes a developer controls the host and trusts its local Docker daemon.
The application treats the browser, HTTP inputs, and all future repository content as untrusted.
Localhost binding narrows network exposure. Other programs running as the developer can still
access the browser or Docker and are outside the isolation guarantee.

| Boundary | Current controls | Requirements for future phases |
| --- | --- | --- |
| Browser to HTTP API | Loopback binding, host validation, permitted write origins, SameSite and HttpOnly session cookies, request validation, response security headers | Review deployment threat assumptions before adding remote access, account recovery or shared identity |
| Identity and resources | Argon2id hashes, opaque random session tokens stored as SHA-256 digests, expiration and revocation, owner checks, member-only enqueue | Scope repository access, evidence, and reports to an authorized actor and resource |
| HTTP to PostgreSQL | Parameterized queries, private data network, generated credential, restricted volume mounts, constraints and explicit transactions | Separate database ownership and runtime roles before expanding deployment beyond a trusted local Docker host |
| Job queue and worker | Fixed in-process checksum handler, owner-scoped idempotency key, bounded input, leases, fencing by attempt, bounded retry count | Validate payloads and authorize every consequential operation deterministically. Enforce quotas and sandbox arbitrary repository-authored code. |
| SQL and streamed events | State and events committed atomically, ordered cursors, per-owner queries and session checks during streaming | Establish evidence redaction and retention policies for larger artifacts |
| Local repositories | Repository access begins in Phase 2 | Treat Git metadata, repository files, documentation and tool responses as untrusted data. Constrain paths to allowed roots and use immutable, validated refs. |
| Model and tool execution | Model calls and execution tools arrive in later phases | Use scoped tools, separate credentials, and isolated execution with explicit authorization, hard limits, and no host Docker socket. Never execute model-provided shell text. |

Current residual risks include local account guessing, unbounded historical job retention, and an
application database role that owns its dedicated, private PostgreSQL instance. The local deployment
uses HTTP by default and the session cookie is host-scoped, with no Domain attribute. Production
deployment requires HTTPS, secure cookies, authority verification, and operational access controls.

The benchmark runner executes only tracked, project-authored sample scenarios in disposable
PostgreSQL schemas. It is separate from the application. It has no endpoint or path for executing
user-supplied repositories.
