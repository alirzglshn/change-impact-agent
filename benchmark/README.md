# Market Orders benchmark

The released sample uses FastAPI, a TypeScript storefront, PostgreSQL migrations, and a dispatch
worker. Every candidate is a separate commit with the same released base as its immediate parent.
Generate the Git repository with:

```sh
python3 benchmark/generate.py benchmark/generated/market-orders
git -C benchmark/generated/market-orders branch --all
```

The generator requires Python and Git and does not need Docker or network access. It creates a new
directory. Commit metadata and object format are fixed. The ground-truth manifest records full
commit IDs, expected findings, source references, and the exact expected observations from checks
written against the released behavior. Future analyzer runs should consume only the generated Git
repository and selected revision IDs. Use the manifest and probes separately to score their output.

```sh
docker compose -f compose.yaml -f compose.verify.yaml run --build --rm benchmark-test
```

The verifier regenerates history in a temporary directory, validates each commit pair and source
line, and runs independent checks against each revision. It applies database migrations to
disposable PostgreSQL schemas, seeds a released paid order before applying candidate migrations,
uses FastAPI's HTTP test client, runs worker code, and invokes the TypeScript compiler. The probe
for an unavailable partner verifies the published and served contract but cannot observe any
partner binary's behavior.

The same verification entry point can run with a local Git CLI, Python 3.12 or newer, Node 22
or newer, and a disposable PostgreSQL database. Set BENCHMARK_DATABASE_URL to its PostgreSQL
connection string. Its database user needs permission to create and remove schemas.

```sh
python3 -m venv .venv
.venv/bin/pip install -r benchmark/requirements.txt
(cd frontend && npm ci)
BENCHMARK_TSC="$PWD/frontend/node_modules/.bin/tsc" .venv/bin/python benchmark/verify.py
```
