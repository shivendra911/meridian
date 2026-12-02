"""
User Profile and Preferences Endpoints.
"""
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_life_user
from app.models.database import LifeUser, StudentSnapshot, UserPreferences

router = APIRouter()


class PreferencesPayload(BaseModel):
    target_roles: list[str] = Field(default_factory=list)
    target_locations: list[str] = Field(default_factory=list)
    min_salary: float | None = None
    remote_only: bool = False


@router.get("/profile")
async def get_my_profile(
    current_user: LifeUser = Depends(get_current_life_user),
    db: AsyncSession = Depends(get_db),
):
    # Fetch latest snapshot
    stmt = (
        select(StudentSnapshot)
        .where(StudentSnapshot.life_user_id == current_user.id)
        .order_by(StudentSnapshot.snapshot_at.desc())
        .limit(1)
    )
    res = await db.execute(stmt)
    latest_snapshot = res.scalars().first()

    links = [
        {
            "provider": link.provider,
            "external_id": link.external_id,
            "linked_at": link.linked_at.isoformat(),
            "metadata": link.metadata_json,
        }
        for link in current_user.identity_links
    ]

    snapshot_data = None
    if latest_snapshot:
        snapshot_data = {
            "id": str(latest_snapshot.id),
            "placeflow_student_id": latest_snapshot.placeflow_student_id,
            "cgpa": latest_snapshot.cgpa,
            "department": latest_snapshot.department,
            "graduation_year": latest_snapshot.graduation_year,
            "skills": latest_snapshot.skills_json,
            "snapshot_at": latest_snapshot.snapshot_at.isoformat(),
        }

    return {
        "id": str(current_user.id),
        "email": current_user.email,
        "status": current_user.status,
        "created_at": current_user.created_at.isoformat(),
        "identity_links": links,
        "latest_snapshot": snapshot_data,
    }


@router.get("/preferences")
async def get_my_preferences(
    current_user: LifeUser = Depends(get_current_life_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(UserPreferences).where(UserPreferences.life_user_id == current_user.id)
    res = await db.execute(stmt)
    prefs = res.scalars().first()
    if not prefs:
        return {
            "target_roles": [],
            "target_locations": [],
            "min_salary": None,
            "remote_only": False,
        }

    return {
        "target_roles": prefs.target_roles_json or [],
        "target_locations": prefs.target_locations_json or [],
        "min_salary": prefs.min_salary,
        "remote_only": prefs.remote_only,
        "updated_at": prefs.updated_at.isoformat() if prefs.updated_at else None,
    }


@router.put("/preferences")
async def update_my_preferences(
    payload: PreferencesPayload,
    current_user: LifeUser = Depends(get_current_life_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(UserPreferences).where(UserPreferences.life_user_id == current_user.id)
    res = await db.execute(stmt)
    prefs = res.scalars().first()

    if not prefs:
        prefs = UserPreferences(
            life_user_id=current_user.id,
            target_roles_json=payload.target_roles,
            target_locations_json=payload.target_locations,
            min_salary=payload.min_salary,
            remote_only=payload.remote_only,
        )
        db.add(prefs)
    else:
        prefs.target_roles_json = payload.target_roles
        prefs.target_locations_json = payload.target_locations
        prefs.min_salary = payload.min_salary
        prefs.remote_only = payload.remote_only

    await db.commit()
    return {"status": "updated", "preferences": payload.model_dump()}
