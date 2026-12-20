import os

import psycopg


def connect():
    return psycopg.connect(os.environ["MARKET_DATABASE_URL"])


def fetch_order(order_id: int):
    with connect() as db:
        return db.execute(
            "SELECT id, status, total_cents FROM orders WHERE id = %s", (order_id,)
        ).fetchone()
