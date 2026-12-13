from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SiteCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class SiteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    created_at: datetime


class DeviceCreate(BaseModel):
    site_id: UUID
    name: str = Field(min_length=1, max_length=120)
    kind: str = Field(min_length=1, max_length=60)


class DeviceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    site_id: UUID
    name: str
    kind: str
    created_at: datetime


class TelemetryCreate(BaseModel):
    device_id: UUID
    metric: str = Field(min_length=1, max_length=60)
    value: float
    recorded_at: datetime
    idempotency_key: str = Field(min_length=1, max_length=120)


class TelemetryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    device_id: UUID
    metric: str
    value: float
    recorded_at: datetime
    idempotency_key: str
    received_at: datetime
