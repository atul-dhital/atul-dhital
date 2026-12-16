# Nepal Orders

[![Integration test](https://github.com/atul-dhital/atul-dhital/actions/workflows/orders.yml/badge.svg)](https://github.com/atul-dhital/atul-dhital/actions/workflows/orders.yml)

A local SaaS example for two fictional shops. A cashier saves an order, the network drops, and they click Save again. How can the server recognize the retry without confusing it with an order from a different shop?

## Run locally

With Docker Compose, Python 3 and OpenSSL installed, run from this directory in Bash.

```sh
export DEMO_PASSWORD="$(openssl rand -hex 24)"
docker compose up -d --build
python3 test.py
```

Open [the order desk](http://localhost:3000) and switch between English and नेपाली. See [OpenAPI JSON](http://localhost:5080/openapi/v1.json) for the API contract.

1. Save an order as Patan. Expect **201** on the first save and **200** on a retry.
2. Change the amount and save again with the same ID. **409** means the first order is unchanged.
3. Switch to Banepa and look up that ID. Expect **404**. Save a different order with the same ID in Banepa.
4. Switch to the Patan reader. Look up the original order. Saving as that reader returns **403**.

Use **New ID** for a separate purchase. Run `docker compose down -v` to remove the local stack and its demo data.

## Architecture

```mermaid
flowchart LR
  A[Next.js / React] -->|Same-origin proxy| B[ASP.NET Core API]
  B -->|JWT tenant and role| C[OrderStore]
  C -->|Insert or read| D[(PostgreSQL)]
  C -->|Tenant-scoped reads| E[(Redis)]
```

[Program.cs](api/Program.cs) validates the token and applies the writer policy. [OrderStore.cs](api/OrderStore.cs) takes the tenant from the authenticated principal. The client supplies a request UUID and an integer amount in paisa.

| orders | Type | Rule |
| --- | --- | --- |
| tenant | text | Composite primary key, part 1 |
| request_id | uuid | Composite primary key, part 2 |
| item | text | Required, up to 100 characters |
| paisa | bigint | Positive, up to 1 billion |

The database resolves concurrent inserts. A duplicate with an identical payload returns the saved result. A conflicting payload is rejected. Orders are immutable, so reads can safely use a two-minute cache keyed by both tenant and ID. Writes always go to PostgreSQL.

[Integration tests](test.py) exercise the running containers, including a six-request race, API authorization, cross-tenant reads after cache warmup, and the web proxy.

## Scope

Local demonstration only. Development mode lets anyone select a fictional identity, signing keys rotate at startup, and the browser retains the request ID only until reload. Use fictional data. A hosted service would need a real identity provider, persistent retry state, managed credentials, database migrations and operational monitoring. No money moves through this example.
