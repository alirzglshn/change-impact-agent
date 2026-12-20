# Market Orders

Small e-commerce order service. The API serves order details from PostgreSQL. The dispatch worker
reads paid orders and formats a shipping task. The TypeScript storefront consumes the same order
contract. Partners consume a separate endpoint and their client implementations are unavailable.

Run the sample against an isolated PostgreSQL database with its search path set via
MARKET_DATABASE_URL. Apply SQL files from migrations in order before serving requests or running
the worker. The parent project's benchmark runner creates isolated schemas and runs the sample
smoke tests and compatibility checks.
