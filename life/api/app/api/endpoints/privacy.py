"""
DPDP Act 2023 Privacy, Consent Ledger, and Data Subject Rights Endpoints.
"""
import hashlib
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_db, get_current_life_user
from app.models.database import (
    LifeUser,
    ConsentRecord,
    StudentSnapshot,
    IdentityLink,
    SavedJob,
    PipelineEvent,
    UserPreferences,
)

router = APIRouter()


class ConsentRequest(BaseModel):
    purpose: str = Field(..., description="Consent purpose e.g. 'market_job_matching', 'skills_gap_analysis'")
    status: str = Field(..., pattern="^(granted|withdrawn)$", description="Affirmative grant or withdrawal")


@router.post("/consent")
async def record_user_consent(
    payload: ConsentRequest,
    request: Request,
    current_user: LifeUser = Depends(get_current_life_user),
    db: AsyncSession = Depends(get_db),
):
    """Record an affirmative DPDP consent grant or withdrawal in immutable ledger."""
    # Hash IP for privacy preservation
    client_ip = request.client.host if request.client else "unknown"
    ip_hash = hashlib.sha256(client_ip.encode("utf-8")).hexdigest()[:16]

    record = ConsentRecord(
        life_user_id=current_user.id,
        purpose=payload.purpose,
        status=payload.status,
        ip_hash=ip_hash,
    )
    db.add(record)
    await db.commit()

    return {
        "status": "recorded",
        "consent_id": str(record.id),
        "purpose": record.purpose,
        "action": record.status,
        "timestamp": record.timestamp.isoformat(),
    }


@router.get("/consent")
async def get_consent_history(
    current_user: LifeUser = Depends(get_current_life_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(ConsentRecord)
        .where(ConsentRecord.life_user_id == current_user.id)
        .order_by(ConsentRecord.timestamp.desc())
    )
    res = await db.execute(stmt)
    records = res.scalars().all()
    return [
        {
            "id": str(r.id),
            "purpose": r.purpose,
            "status": r.status,
            "timestamp": r.timestamp.isoformat(),
        }
        for r in records
    ]


@router.get("/export")
@router.post("/export")
async def export_my_data(
    current_user: LifeUser = Depends(get_current_life_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Data Portability Right (DPDP Section 10).
    Returns complete, machine-readable JSON bundle of all personal data held.
    """
    # 1. Identity Links
    stmt_links = select(IdentityLink).where(IdentityLink.life_user_id == current_user.id)
    links = (await db.execute(stmt_links)).scalars().all()

    # 2. Snapshots
    stmt_snaps = select(StudentSnapshot).where(StudentSnapshot.life_user_id == current_user.id)
    snaps = (await db.execute(stmt_snaps)).scalars().all()

    # 3. Preferences
    stmt_pref = select(UserPreferences).where(UserPreferences.life_user_id == current_user.id)
    pref = (await db.execute(stmt_pref)).scalars().first()

    # 4. Saved Jobs & Events
    stmt_jobs = (
        select(SavedJob)
        .options(selectinload(SavedJob.pipeline_events))
        .where(SavedJob.life_user_id == current_user.id)
    )
    saved_jobs = (await db.execute(stmt_jobs)).scalars().all()

    # 5. Consent Records
    stmt_consent = select(ConsentRecord).where(ConsentRecord.life_user_id == current_user.id)
    consents = (await db.execute(stmt_consent)).scalars().all()

    return {
        "export_metadata": {
            "entity": "Meridian Life Layer",
            "format_version": "1.0",
            "dpdp_compliant": True,
        },
        "user_profile": {
            "id": str(current_user.id),
            "email": current_user.email,
            "created_at": current_user.created_at.isoformat(),
            "status": current_user.status,
        },
        "identity_links": [
            {
                "provider": l.provider,
                "external_id": l.external_id,
                "linked_at": l.linked_at.isoformat(),
                "metadata": l.metadata_json,
            }
            for l in links
        ],
        "academic_snapshots": [
            {
                "placeflow_student_id": s.placeflow_student_id,
                "cgpa": s.cgpa,
                "department": s.department,
                "graduation_year": s.graduation_year,
                "skills": s.skills_json,
                "snapshot_at": s.snapshot_at.isoformat(),
            }
            for s in snaps
        ],
        "preferences": {
            "target_roles": pref.target_roles_json if pref else [],
            "target_locations": pref.target_locations_json if pref else [],
            "min_salary": pref.min_salary if pref else None,
            "remote_only": pref.remote_only if pref else False,
        },
        "career_pipeline": [
            {
                "saved_job_id": str(j.id),
                "market_job_id": str(j.market_job_id),
                "status": j.status,
                "saved_at": j.saved_at.isoformat(),
                "notes": j.notes,
                "frozen_posting": j.frozen_job_json,
                "timeline": [
                    {
                        "from_status": e.from_status,
                        "to_status": e.to_status,
                        "timestamp": e.timestamp.isoformat(),
                        "note": e.note,
                    }
                    for e in j.pipeline_events
                ],
            }
            for j in saved_jobs
        ],
        "consent_history": [
            {
                "purpose": c.purpose,
                "status": c.status,
                "timestamp": c.timestamp.isoformat(),
            }
            for c in consents
        ],
    }


@router.delete("", status_code=status.HTTP_200_OK)
@router.delete("/account", status_code=status.HTTP_200_OK)
async def delete_my_account(
    current_user: LifeUser = Depends(get_current_life_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Right to Erasure (DPDP Section 10).
    Performs hard cascading deletion of all user records, snapshots, saved jobs, and preferences.
    """
    user_id = current_user.id
    await db.delete(current_user)
    await db.commit()

    return {
        "status": "deleted",
        "message": f"All personal data and records for user {user_id} have been irreversibly erased.",
    }
