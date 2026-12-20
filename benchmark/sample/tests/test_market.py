import unittest

from fastapi.testclient import TestClient

from app import app
from worker import pending_dispatches


class MarketSmokeTests(unittest.TestCase):
    def test_storefront_response_and_missing_order(self):
        client = TestClient(app)
        self.assertEqual(
            client.get("/orders/42").json(),
            {"order_id": 42, "status": "paid", "total_cents": 2599},
        )
        self.assertEqual(client.get("/orders/999").status_code, 404)

    def test_paid_order_is_dispatched(self):
        self.assertEqual(pending_dispatches(), ["dispatch:42"])
