# Change Impact Tribunal

Change Impact Tribunal investigates the downstream effects of software changes using traceable
evidence and reproducible checks. Phases 0–1 establish the product contract, benchmark, and
local application foundation.

## Run locally

Prerequisites are Docker Engine and Docker Compose v2. The first build downloads base images and
Python and Node dependencies. The current stack needs no model weights, dedicated GPU, cloud
account, or paid service.

```sh
docker compose up -d --build
docker compose ps -a
```

Open the web app on [localhost:3000](http://localhost:3000). The versioned API uses
[localhost:8000](http://localhost:8000/docs) and serves /health/live and /health/ready. Register
an account, open **Jobs**, and select **Run checksum job**. Its SHA-256 digest and progress
events come from the worker and persist after reload. Sign out and confirm that Jobs redirects
you to sign in.

| Service | Function |
| --- | --- |
| db-secret | One-shot local database credential generation |
| db | Private PostgreSQL on 5432 and persistent data volume |
| migrate | One-shot Alembic upgrade against the running database |
| api | FastAPI, loopback port 8000 |
| worker | Durable PostgreSQL-backed job processing |
| frontend | React and same-origin API proxy, loopback port 3000 |

Set TRIBUNAL_FRONTEND_PORT or TRIBUNAL_BACKEND_PORT in a local .env file to change the published
ports. The defaults assume HTTP on loopback. Set TRIBUNAL_ALLOW_REGISTRATION=false after creating
your account if you want to disable additional registrations. The credential and database volumes
persist across docker compose down. Treat both volumes as private.

## Verify Phases 0–1

From the repository root:

```sh
docker compose up -d --build --wait
docker compose -f compose.yaml -f compose.verify.yaml run --build --rm backend-test
docker compose -f compose.yaml -f compose.verify.yaml run --build --rm frontend-test
docker compose -f compose.yaml -f compose.verify.yaml run --build --rm benchmark-test
docker compose -f compose.yaml -f compose.verify.yaml run --build --rm browser-test
```

The backend checks include Ruff, mypy, pytest, Alembic upgrade, metadata drift check, downgrade,
and re-upgrade against the disposable PostgreSQL test service. The browser check registers an
account, runs an actual job, observes SSE, verifies an independently calculated digest and persisted
history, and signs out. The test database is isolated from application data. The browser test
uses the running application and creates a new local test account on each run.

To use installed Chrome, run npm ci from frontend and then set TRIBUNAL_CHROME_PATH to the
Chrome executable when running npm run e2e. You can set TRIBUNAL_BROWSER_URL for a nondefault
frontend port. GitLab CI runs the same checks. Its Compose jobs require a runner configured
for Docker-in-Docker with network access to the base image and package registries.

## Development boundaries

- [Product contract](docs/PRODUCT.md), [threat model](docs/THREAT_MODEL.md), and [ADRs](docs/adr)
- [Benchmark reproduction and ground truth](benchmark/README.md)
- [Project status and verification evidence](docs/PROJECT_STATUS.md)
- [Master prompt](AGENTS.md) and [development roadmap](ROADMAP.md)

Phase 2 should preserve owner-scoped authorization, immutable revision provenance, bounded
retryable job handling, atomic state and progress events, and the distinction between a static
violation and a reproduced runtime regression.
