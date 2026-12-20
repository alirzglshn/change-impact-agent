"""Independent, single-parent edits applied to the released sample."""

import json
from pathlib import Path


def replace(root: Path, path: str, previous: str, candidate: str) -> None:
    file = root / path
    source = file.read_text()
    if source.count(previous) != 1:
        raise ValueError(f"Expected one occurrence in {path}: {previous!r}")
    file.write_text(source.replace(previous, candidate))


def patch_contract(root: Path, scenario: str) -> None:
    path = root / "openapi.json"
    contract = json.loads(path.read_text())
    schemas = contract["components"]["schemas"]
    name = "PartnerOrder" if scenario == "partner-reference" else "OrderResponse"
    schema = schemas[name]
    properties = schema["properties"]
    aliases = {"api-order-id": ("order_id", "id"), "partner-reference": ("reference", "tracking_ref")}
    if scenario in aliases:
        original, updated = aliases[scenario]
        properties[updated] = properties.pop(original)
        schema["required"] = [updated if key == original else key for key in schema["required"]]
    elif scenario == "api-remove-total":
        del properties["total_cents"]
        schema["required"].remove("total_cents")
    elif scenario == "api-total-string":
        properties["total_cents"]["type"] = "string"
    elif scenario == "enum-rename":
        properties["status"]["enum"][1] = "completed"
    elif scenario == "enum-addition":
        properties["status"]["enum"].append("refunded")
    path.write_text(json.dumps(contract, indent=2) + "\n")


def apply(root: Path, scenario: str) -> None:
    changes = {
        "api-order-id": [
            ("app.py", "order_id: int\n    status:", "id: int\n    status:"),
            ("app.py", "OrderResponse(order_id=", "OrderResponse(id="),
        ],
        "api-remove-total": [
            ("app.py", "    total_cents: int\n", ""),
            ("app.py", ", total_cents=order[2]", ""),
        ],
        "api-total-string": [
            ("app.py", "total_cents: int", "total_cents: str"),
            ("app.py", "total_cents=order[2]", "total_cents=str(order[2])"),
        ],
        "enum-rename": [
            ("app.py", 'Literal["pending", "paid", "shipped"]', 'Literal["pending", "completed", "shipped"]'),
            ("app.py", "status=order[1]", 'status="completed" if order[1] == "paid" else order[1]'),
        ],
        "enum-addition": [
            ("app.py", 'Literal["pending", "paid", "shipped"]', 'Literal["pending", "paid", "shipped", "refunded"]'),
            ("consumer/types.ts", '"paid" | "shipped"', '"paid" | "shipped" | "refunded"'),
        ],
        "function-signature": [
            ("worker.py", "task_label(order_id: int)", "task_label(order_id: int, carrier: str)"),
            ("worker.py", 'f"dispatch:{order_id}"', 'f"dispatch:{carrier}:{order_id}"'),
        ],
        "ts-contract": [
            ("consumer/types.ts", "total_cents: number", "total_cents: string"),
        ],
        "safe-refactor": [
            ("worker.py", "        return [task_label(row[0]) for row in rows]",
             "        order_ids = [row[0] for row in rows]\n"
             "        return [task_label(order_id) for order_id in order_ids]"),
        ],
        "format-only": [
            ("store.py", "            \"SELECT id, status, total_cents FROM orders WHERE id = %s\", (order_id,)",
             "            \"SELECT id, status, total_cents FROM orders WHERE id = %s\",\n"
             "            (order_id,),"),
        ],
        "partner-reference": [
            ("app.py", "reference: str", "tracking_ref: str"),
            ("app.py", 'reference=f"order-', 'tracking_ref=f"order-'),
        ],
    }
    if scenario == "db-column-rename":
        (root / "migrations/002_rename_total.sql").write_text(
            "ALTER TABLE orders RENAME COLUMN total_cents TO amount_cents;\n"
        )
    elif scenario == "db-constraint":
        (root / "migrations/002_restrict_status.sql").write_text(
            "ALTER TABLE orders DROP CONSTRAINT orders_status;\n"
            "ALTER TABLE orders ADD CONSTRAINT orders_status CHECK (status IN ('pending', 'shipped'));\n"
        )
    else:
        for path, previous, candidate in changes[scenario]:
            replace(root, path, previous, candidate)
    if scenario.startswith(("api-", "enum-")) or scenario == "partner-reference":
        patch_contract(root, scenario)
