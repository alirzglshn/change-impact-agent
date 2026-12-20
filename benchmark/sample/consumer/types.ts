export type OrderStatus = "pending" | "paid" | "shipped";

export interface Order {
  order_id: number;
  status: OrderStatus;
  total_cents: number;
}
