"""
SQLAlchemy 2.0 database models for Meridian Life Layer.

Tables:
- life_users
- identity_links
- consent_records
- student_snapshots
- saved_jobs
- pipeline_events
- user_preferences
"""
import uuid
from datetime import datetime, timezone
from typing import Any
from sqlalchemy import (
    String,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    JSON,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class LifeUser(Base):
    __tablename__ = "life_users"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    status: Mapped[str] = mapped_column(String(32), default="active")  # active, suspended, deleted

    # Relationships
    identity_links: Mapped[list["IdentityLink"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    consent_records: Mapped[list["ConsentRecord"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    snapshots: Mapped[list["StudentSnapshot"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    saved_jobs: Mapped[list["SavedJob"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    preferences: Mapped["UserPreferences"] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan")


class IdentityLink(Base):
    __tablename__ = "identity_links"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    life_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("life_users.id", ondelete="CASCADE"), index=True, nullable=False)
    provider: Mapped[str] = mapped_column(String(64), nullable=False)  # placeflow, google, linkedin
    external_id: Mapped[str] = mapped_column(String(255), nullable=False)
    linked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)

    user: Mapped["LifeUser"] = relationship(back_populates="identity_links")


class ConsentRecord(Base):
    __tablename__ = "consent_records"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    life_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("life_users.id", ondelete="CASCADE"), index=True, nullable=False)
    purpose: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)  # granted, withdrawn
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    ip_hash: Mapped[str] = mapped_column(String(64), nullable=True)

    user: Mapped["LifeUser"] = relationship(back_populates="consent_records")


class StudentSnapshot(Base):
    __tablename__ = "student_snapshots"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    life_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("life_users.id", ondelete="CASCADE"), index=True, nullable=False)
    placeflow_student_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    cgpa: Mapped[float | None] = mapped_column(Float, nullable=True)
    department: Mapped[str | None] = mapped_column(String(128), nullable=True)
    graduation_year: Mapped[int | None] = mapped_column(nullable=True)
    skills_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    snapshot_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    user: Mapped["LifeUser"] = relationship(back_populates="snapshots")


class SavedJob(Base):
    __tablename__ = "saved_jobs"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    life_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("life_users.id", ondelete="CASCADE"), index=True, nullable=False)
    market_job_id: Mapped[uuid.UUID] = mapped_column(index=True, nullable=False)  # Loose reference, no cross-DB FK
    frozen_job_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    saved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="saved")  # saved, applied, interviewing, offered, rejected, archived

    user: Mapped["LifeUser"] = relationship(back_populates="saved_jobs")
    pipeline_events: Mapped[list["PipelineEvent"]] = relationship(back_populates="saved_job", cascade="all, delete-orphan")


class PipelineEvent(Base):
    __tablename__ = "pipeline_events"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    saved_job_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("saved_jobs.id", ondelete="CASCADE"), index=True, nullable=False)
    from_status: Mapped[str] = mapped_column(String(32), nullable=False)
    to_status: Mapped[str] = mapped_column(String(32), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    saved_job: Mapped["SavedJob"] = relationship(back_populates="pipeline_events")


class UserPreferences(Base):
    __tablename__ = "user_preferences"

    life_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("life_users.id", ondelete="CASCADE"), primary_key=True)
    target_roles_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    target_locations_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    min_salary: Mapped[float | None] = mapped_column(Float, nullable=True)
    remote_only: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user: Mapped["LifeUser"] = relationship(back_populates="preferences")
