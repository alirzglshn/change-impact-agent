# ADR 0003 · Background jobs and progress

**Status** Accepted for Phase 1.

Use PostgreSQL as the durable queue while workload and deployment are local. Enqueue inserts once
per owner and idempotency key. Workers claim eligible jobs with row locks and SKIP LOCKED. Claiming
increments the attempt and sets a lease. Progress extends the lease. Only the current, unexpired
attempt can publish. Expired claims can be reclaimed, and failures retry with bounded exponential
delays until the third attempt. The checksum handler is deterministic and has no external side
effects. A later handler with side effects must support application-level idempotency.

The stream emits ordered progress events using their per-job sequence as SSE IDs. Reconnection
replays events after Last-Event-ID. The frontend uses same-origin EventSource and closes it on
terminal events. Short polling transactions allow separate API and worker processes and retain
events across restarts. Load and data retention should inform any future broker or pub/sub choice.
