import type { Order, OrderStatus } from "./types";

const statusText: Record<OrderStatus, string> = {
  pending: "Awaiting payment",
  paid: "Ready for dispatch",
  shipped: "On the way",
};

export function orderSummary(order: Order): string {
  return "Order " + order.order_id + " · " + statusText[order.status] + " · $" +
    (order.total_cents / 100).toFixed(2);
}
