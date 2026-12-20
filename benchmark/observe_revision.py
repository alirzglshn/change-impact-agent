"""A compatibility check for one Market Orders revision."""

import json
import sys
from pathlib import Path

import psycopg
from fastapi.testclient import TestClient

from app import app
from worker import pending_dispatches


def from_order():
    response = TestClient(app).get("/orders/42")
    response.raise_for_status()
    return response.json()


def observe(name: str) -> str:
    if name == "storefront-identifier":
        return "identifier:ok" if from_order().get("order_id") == 42 else "identifier:missing"
    if name == "storefront-total":
        return "total:ok" if from_order().get("total_cents") == 2599 else "total:missing"
    if name == "storefront-total-type":
        return "total:" + type(from_order()["total_cents"]).__name__
    if name == "storefront-paid-status":
        return "status:" + from_order()["status"]
    if name == "dispatch-paid-order":
        try:
            tasks = pending_dispatches()
        except TypeError as exc:
            if "task_label()" in str(exc) and "carrier" in str(exc):
                return "dispatch:missing-carrier"
            raise
        except psycopg.errors.UndefinedColumn as exc:
            if "total_cents" in str(exc):
                return f"dispatch:{exc.sqlstate}:total_cents"
            raise
        if tasks != ["dispatch:42"]:
            raise AssertionError(f"Unexpected dispatch tasks: {tasks}")
        return "dispatch:ok"
    if name == "published-partner-contract":
        published = json.loads(Path("openapi.json").read_text())
        actual = app.openapi()
        path = "/partner/orders/{order_id}"
        for contract in (published, actual):
            ref = contract["paths"][path]["get"]["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]
            assert ref == "#/components/schemas/PartnerOrder"
        schema = published["components"]["schemas"]["PartnerOrder"]
        actual_schema = actual["components"]["schemas"]["PartnerOrder"]
        assert set(schema["required"]) == set(actual_schema["required"])
        return "partner:" + ("reference" if "reference" in schema["required"] else "field-removed")
    raise ValueError(f"Unknown oracle: {name}")


if __name__ == "__main__":
    print(json.dumps(observe(sys.argv[1])))
