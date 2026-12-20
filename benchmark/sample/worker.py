from store import connect


def task_label(order_id: int) -> str:
    return f"dispatch:{order_id}"


def pending_dispatches() -> list[str]:
    with connect() as db:
        rows = db.execute("SELECT id, total_cents FROM orders WHERE status = 'paid' ORDER BY id")
        return [task_label(row[0]) for row in rows]
