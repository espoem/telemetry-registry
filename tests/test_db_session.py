import asyncio
import uuid

from sqlalchemy import select

from telemetry_registry.db import async_session_factory, engine
from telemetry_registry.models import Site


async def _round_trip() -> str:
    name = f"site-{uuid.uuid4().hex[:8]}"
    async with async_session_factory() as session:
        session.add(Site(name=name))
        await session.commit()
    async with async_session_factory() as session:
        result = await session.execute(select(Site).where(Site.name == name))
        site = result.scalar_one()
        stored_name = site.name
        await session.delete(site)
        await session.commit()
    await engine.dispose()
    return stored_name


def test_site_round_trip_through_async_session() -> None:
    assert asyncio.run(_round_trip()).startswith("site-")
