import asyncio
import uuid

import httpx
from sqlalchemy import select

from telemetry_registry.db import async_session_factory, engine
from telemetry_registry.main import app
from telemetry_registry.models import Site


async def _exercise() -> None:
    site_id = None
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            site_name = f"site-{uuid.uuid4().hex[:8]}"
            site_response = await client.post("/sites", json={"name": site_name})
            assert site_response.status_code == 201
            site_id = site_response.json()["id"]

            device_response = await client.post(
                "/devices",
                json={"site_id": site_id, "name": "inverter-1", "kind": "inverter"},
            )
            assert device_response.status_code == 201
            device_id = device_response.json()["id"]

            payload = {
                "device_id": device_id,
                "metric": "power_w",
                "value": 1500.0,
                "recorded_at": "2026-12-13T10:00:00+00:00",
                "idempotency_key": "reading-1",
            }
            first = await client.post("/telemetry", json=payload)
            assert first.status_code == 201

            replay = await client.post("/telemetry", json=payload)
            assert replay.status_code == 200
            assert replay.json()["id"] == first.json()["id"]

            conflict_payload = {**payload, "value": 1600.0}
            conflict = await client.post("/telemetry", json=conflict_payload)
            assert conflict.status_code == 409
    finally:
        if site_id is not None:
            async with async_session_factory() as session:
                result = await session.execute(select(Site).where(Site.id == site_id))
                site = result.scalar_one_or_none()
                if site is not None:
                    await session.delete(site)
                    await session.commit()
        await engine.dispose()


def test_telemetry_endpoint_is_idempotent() -> None:
    asyncio.run(_exercise())
