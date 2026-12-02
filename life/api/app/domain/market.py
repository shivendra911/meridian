"""
Domain models for Market Service entities consumed by Life API.
"""
import uuid
from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class MarketJob(BaseModel):
    id: uuid.UUID
    source_id: uuid.UUID | None = None
    source_name: str | None = None
    source_job_id: str | None = None
    title: str
    company: str
    location: str | None = None
    description: str | None = ""
    employment_type: str | None = None
    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str | None = None
    remote: bool = False
    url: str
    tags: list[str] = Field(default_factory=list)
    posted_at: datetime | None = None
    first_seen_at: datetime | None = None
    last_seen_at: datetime | None = None
    is_active: bool = True
    town: str | None = None
    district: str | None = None
    pin_code: str | None = None
    location_confidence: float | None = None


class MarketSource(BaseModel):
    id: str
    name: str
    adapter_type: str
    base_url: str
    enabled: bool = True
    status: str = "healthy"
    last_success_at: str | None = None
    last_failure_at: str | None = None
    failure_count: int = 0
