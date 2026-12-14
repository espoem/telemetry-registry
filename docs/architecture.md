# Architecture

`telemetry-registry` is a small async FastAPI service backed by PostgreSQL. Clients create sites and devices, then post telemetry readings against a device. The service is intentionally flat: endpoint functions in `telemetry_registry/main.py` validate payloads with Pydantic schemas, run SQLAlchemy queries through a per-request async session, and commit before responding.

## System diagram

```mermaid
flowchart LR
    CLIENT["API client curl or test client"]
    API["FastAPI app telemetry_registry/main"]
    SESSION["AsyncSession per request get_session"]
    ENGINE["SQLAlchemy async engine pool"]
    DB["PostgreSQL 17 telemetry_registry"]
    MIG["Alembic migrations"]
    CLIENT -->|"POST /sites /devices /telemetry"| API
    API --> SESSION
    SESSION --> ENGINE
    ENGINE --> DB
    MIG -->|"upgrade head at deploy time"| DB
```

## Components

| Component | File | Responsibility |
| --- | --- | --- |
| HTTP API | `telemetry_registry/main.py` | Health check, site and device creation, idempotent telemetry writes |
| Schemas | `telemetry_registry/schemas.py` | Request limits and response shapes |
| Models | `telemetry_registry/models.py` | `Site`, `Device` and `TelemetryReading` tables and constraints |
| Session | `telemetry_registry/db.py` | Engine pool and one `AsyncSession` per operation |
| Settings | `telemetry_registry/config.py` | `DATABASE_URL` plus pool defaults |
| Migrations | `migrations/` | Alembic revisions applied before the app starts |

## Data model

Sites own devices, and devices own telemetry readings. Deleting a site or a device cascades to its children in the database.

| Table | Key constraints |
| --- | --- |
| `sites` | `name` is unique |
| `devices` | (`site_id`, `name`) is unique, `site_id` references `sites` with cascade delete |
| `telemetry_readings` | (`device_id`, `idempotency_key`) is unique, `recorded_at` and `device_id` are indexed |

## Idempotent telemetry write

The telemetry endpoint scopes the idempotency key per device. A replay with the same payload returns the existing row with status 200, so retries are safe. Reusing the key with a different metric, value or timestamp is a client error and returns 409. The unique constraint in the database is the backstop if two requests race past the check.

```mermaid
sequenceDiagram
    participant Client
    participant API as FastAPI endpoint
    participant DB as PostgreSQL
    Client->>API: POST /telemetry with idempotency_key
    API->>DB: SELECT reading by device_id and idempotency_key
    alt No existing reading
        API->>DB: INSERT reading and commit
        API-->>Client: 201 with the new reading
    else Existing reading with the same payload
        API-->>Client: 200 with the existing reading
    else Existing reading with a different payload
        API-->>Client: 409 idempotency key reused
    end
```

## Runtime notes

- The engine owns the connection pool. Defaults are `pool_size=5`, `max_overflow=10` and `pool_pre_ping=True`, configured in `telemetry_registry/config.py`.
- `GET /health` only reports that the process answers. It does not query the database, so a database outage surfaces as errors on the write endpoints, not on the health check.
- Migrations run as a separate step before serving traffic. The app never creates or alters tables itself.
