from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from store import fetch_order

app = FastAPI(title="Market Orders", version="1.0")


class OrderResponse(BaseModel):
    order_id: int
    status: Literal["pending", "paid", "shipped"]
    total_cents: int


class PartnerOrder(BaseModel):
    order_id: int
    reference: str


@app.get("/orders/{order_id}", response_model=OrderResponse)
def read_order(order_id: int) -> OrderResponse:
    order = fetch_order(order_id)
    if order is None:
        raise HTTPException(404, "Order not found")
    return OrderResponse(order_id=order[0], status=order[1], total_cents=order[2])


@app.get("/partner/orders/{order_id}", response_model=PartnerOrder)
def read_partner_order(order_id: int) -> PartnerOrder:
    if fetch_order(order_id) is None:
        raise HTTPException(404, "Order not found")
    return PartnerOrder(order_id=order_id, reference=f"order-{order_id}")
