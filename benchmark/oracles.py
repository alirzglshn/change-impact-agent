"""Executable observations written against the released consumer and database contracts."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

import psycopg
from psycopg import conninfo, sql

HERE = Path(__file__).resolve().parent


def observes(revision: Path, name: str) -> str:
    if name == "compile-storefront":
        check = subprocess.run(
            [os.environ.get("BENCHMARK_TSC", "tsc"), "--pretty", "false", "-p", "consumer"],
            cwd=revision, capture_output=True, text=True, timeout=30,
        )
        if check.returncode == 0:
            return "compiles"
        codes = sorted(set(re.findall(r"\berror (TS\d+):", check.stdout)))
        if not codes or check.returncode != 2:
            raise RuntimeError(check.stdout + check.stderr)
        return ",".join(codes)

    dsn = os.environ["BENCHMARK_DATABASE_URL"]
    schema = "market_" + uuid4().hex
    scoped_dsn = conninfo.make_conninfo(dsn, options=f"-c search_path={schema}")
    with psycopg.connect(dsn, autocommit=True, connect_timeout=5) as admin:
        admin.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            with psycopg.connect(scoped_dsn, connect_timeout=5) as db:
                try:
                    migrations = sorted((revision / "migrations").glob("*.sql"))
                    if not migrations:
                        raise RuntimeError("The released migration is required.")
                    db.execute(migrations[0].read_text())
                    db.execute("INSERT INTO orders VALUES (42, 'paid', 2599)")
                    for migration in migrations[1:]:
                        db.execute(migration.read_text())
                except psycopg.errors.CheckViolation as exc:
                    if name != "upgrade-paid-order" or exc.diag.constraint_name != "orders_status":
                        raise
                    return f"upgrade:{exc.sqlstate}:{exc.diag.constraint_name}"
            if name == "upgrade-paid-order":
                return "upgrade:ok"
            environment = {
                **os.environ, "MARKET_DATABASE_URL": scoped_dsn,
                "PYTHONDONTWRITEBYTECODE": "1",
            }
            if name == "released-behavior":
                subprocess.run(
                    [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                    cwd=revision, env=environment, check=True, capture_output=True, timeout=30,
                )
                return observes(revision, "compile-storefront")
            result = subprocess.run(
                [sys.executable, str(HERE / "observe_revision.py"), name],
                cwd=revision, env={**environment, "PYTHONPATH": str(revision)}, capture_output=True,
                text=True, check=True, timeout=30,
            )
            return json.loads(result.stdout)
        finally:
            admin.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))
