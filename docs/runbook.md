# Runbook

Operational notes for running `telemetry-registry` locally. This is a demo service with local-only credentials, not a production deployment guide.

## Prerequisites

- [mise](https://mise.jdx.dev/) for pinned tools, plus Podman or Docker for PostgreSQL.
- Run `mise install` once in the repository root.

## Start and stop

```bash
podman machine start
mise exec -- podman compose up -d db
mise exec -- uv sync --locked --python-preference system
mise exec -- uv run alembic upgrade head
mise exec -- uv run uvicorn telemetry_registry.main:app --port 8000
```

Stop the app with Ctrl-C. Stop the database with `mise exec -- podman compose down`. The `pgdata` volume keeps the data between runs.

## Smoke test

```bash
curl -s http://127.0.0.1:8000/health
curl -s -X POST http://127.0.0.1:8000/sites -H 'Content-Type: application/json' -d '{"name":"plant-1"}'
```

Use the returned site `id` to create a device, then post one reading. Replaying the telemetry request with the same `idempotency_key` and payload returns the same reading with status 200.

```bash
curl -s -X POST http://127.0.0.1:8000/devices -H 'Content-Type: application/json' -d '{"site_id":"<site-id>","name":"meter-1","kind":"power_meter"}'
curl -s -X POST http://127.0.0.1:8000/telemetry -H 'Content-Type: application/json' -d '{"device_id":"<device-id>","metric":"power_w","value":1500.0,"recorded_at":"2026-12-13T10:00:00Z","idempotency_key":"meter-1-0001"}'
```

## Configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `DATABASE_URL` | `postgresql+asyncpg://telemetry:telemetry@localhost:5432/telemetry_registry` | Async SQLAlchemy connection string |
| App port | `8000` | Passed to uvicorn, not read from the environment |
| Database port | `5432` | Published by the `db` compose service |

## Migrations

```bash
mise exec -- uv run alembic upgrade head
mise exec -- uv run alembic downgrade base
mise exec -- uv run alembic upgrade head
```

The downgrade and second upgrade prove both directions work. Generated migrations are linted and formatted like the rest of the codebase: after autogenerate, run `ruff check --fix` and `ruff format` on the new revision, then run the tests.

## Checks

```bash
mise exec -- uv run ruff check .
mise exec -- uv run ruff format --check .
mise exec -- uv run ty check telemetry_registry tests
mise exec -- uv run pytest -q
mise exec -- hk check --all
```

## Reset local data

`mise exec -- podman compose down -v` deletes the `pgdata` volume and all local rows. Start again with the compose up, migration and smoke steps above.

## Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Connection refused on port 5432 | Database container is not up or not healthy | Run `mise exec -- podman compose ps` and `mise exec -- podman compose logs db`, then wait for the healthcheck to pass |
| App starts but writes fail | Migrations were never applied to this database | Run `mise exec -- uv run alembic upgrade head` |
| `409 site name already exists` | A site with that name is already stored | Pick a new name or reset local data |
| `409 device not found` or `404 site not found` | The referenced UUID does not exist | Create the site and device first and copy the returned ids |
| `409 idempotency key reused with different payload` | The same key was sent with a different metric, value or timestamp | Send the original payload, or use a fresh key for a changed reading |
| Port 8000 or 5432 already in use | Another local process owns the port | Stop the other process or publish different host ports in `compose.yaml` |
