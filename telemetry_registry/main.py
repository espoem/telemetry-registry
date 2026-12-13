from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from telemetry_registry.db import get_session
from telemetry_registry.models import Device, Site, TelemetryReading
from telemetry_registry.schemas import (
    DeviceCreate,
    DeviceOut,
    SiteCreate,
    SiteOut,
    TelemetryCreate,
    TelemetryOut,
)

app = FastAPI(title="Telemetry Registry")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/sites", response_model=SiteOut, status_code=201)
async def create_site(
    payload: SiteCreate, session: Annotated[AsyncSession, Depends(get_session)]
) -> Site:
    existing = await session.scalar(select(Site).where(Site.name == payload.name))
    if existing is not None:
        raise HTTPException(status_code=409, detail="site name already exists")
    site = Site(name=payload.name)
    session.add(site)
    await session.commit()
    await session.refresh(site)
    return site


@app.post("/devices", response_model=DeviceOut, status_code=201)
async def create_device(
    payload: DeviceCreate, session: Annotated[AsyncSession, Depends(get_session)]
) -> Device:
    site = await session.get(Site, payload.site_id)
    if site is None:
        raise HTTPException(status_code=404, detail="site not found")
    existing = await session.scalar(
        select(Device).where(
            Device.site_id == payload.site_id, Device.name == payload.name
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=409, detail="device name already exists for site"
        )
    device = Device(site_id=payload.site_id, name=payload.name, kind=payload.kind)
    session.add(device)
    await session.commit()
    await session.refresh(device)
    return device


@app.post("/telemetry", response_model=TelemetryOut, status_code=201)
async def create_telemetry(
    payload: TelemetryCreate,
    response: Response,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TelemetryReading:
    device = await session.get(Device, payload.device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="device not found")
    existing = await session.scalar(
        select(TelemetryReading).where(
            TelemetryReading.device_id == payload.device_id,
            TelemetryReading.idempotency_key == payload.idempotency_key,
        )
    )
    if existing is not None:
        if (
            existing.metric == payload.metric
            and existing.value == payload.value
            and existing.recorded_at == payload.recorded_at
        ):
            response.status_code = 200
            return existing
        raise HTTPException(
            status_code=409, detail="idempotency key reused with different payload"
        )
    reading = TelemetryReading(
        device_id=payload.device_id,
        metric=payload.metric,
        value=payload.value,
        recorded_at=payload.recorded_at,
        idempotency_key=payload.idempotency_key,
    )
    session.add(reading)
    await session.commit()
    await session.refresh(reading)
    return reading
