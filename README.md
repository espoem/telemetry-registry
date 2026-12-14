# telemetry-registry

Async FastAPI service with SQLAlchemy 2.x and PostgreSQL for site, device and telemetry records. The first write endpoint is idempotent per device and idempotency key.

## Quickstart

You need mise, and either Podman or Docker for the database.

    mise install
    podman machine start
    mise exec -- podman compose up -d db
    mise exec -- uv sync --locked --python-preference system
    mise exec -- uv run alembic upgrade head
    mise exec -- uv run uvicorn telemetry_registry.main:app --port 8000

Docker users can replace the Podman commands with the equivalent `docker compose` commands.

Endpoints:

- `GET /health` returns `{"status": "ok"}`.
- `POST /sites` creates a site. A duplicate name returns 409.
- `POST /devices` creates a device for an existing site.
- `POST /telemetry` stores one reading for a device.

## Design decisions

- Engine owns the pool. Defaults are `pool_size=5`, `max_overflow=10` and `pool_pre_ping=True` for this local demo. They are settings, not constants buried in endpoint code.
- `get_session` yields one `AsyncSession` per operation and closes it afterwards. `expire_on_commit=False` avoids expired attribute access after commit in async code.
- Migrations follow an expand and contract habit. CP7 only added tables. Destructive changes to existing columns would be split into expand, backfill and contract steps.
- Idempotency key is scoped per device. The first successful `POST /telemetry` returns 201. Replaying the same key with the same payload returns 200 with the existing record id. Reusing the key with a different payload returns 409. A unique constraint on `(device_id, idempotency_key)` is the database backstop if two requests race.
- The package is flat because this repository is one service. A service layer can be extracted when a second consumer needs the same operations.
- Compose credentials are local development defaults only.

## Documentation

- [Architecture](docs/architecture.md) covers the components, the data model and the idempotent telemetry write.
- [Runbook](docs/runbook.md) covers starting and stopping the service, smoke tests, migrations and troubleshooting.

## Checks

    mise exec -- uv run ruff check .
    mise exec -- uv run ruff format --check .
    mise exec -- uv run pytest -q
    mise exec -- hk check --all
    mise exec -- uv run alembic downgrade base
    mise exec -- uv run alembic upgrade head

Generated migrations are linted and formatted like the rest of the codebase. After each autogenerate step, run `ruff check --fix` and `ruff format`, then prove both migration directions.