"""
Central Ingestion & Redistribution Admin Control Hub Endpoints.
Provides complete governance over:
1. Central Scraper Orchestrator (sources, health, crawl triggers, logs, on-demand URLs)
2. Centralized Job Hub Catalog (500+ postings, spatial town resolution, search, inspection, deletions)
3. Student Profile Matching & Redistribution Push Engine (single push, broadcast push to all students)
"""
import uuid
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_db, get_market_client
from app.adapters.market_client import MarketClient
from app.models.database import LifeUser, StudentSnapshot, UserPreferences, SavedJob, PipelineEvent
from app.services.matching import (
    DeterministicMatchingEngine,
    MatchingCandidateInput,
    JobMatchResult,
)

router = APIRouter()
_matching_engine = DeterministicMatchingEngine()


class CreateSourceRequest(BaseModel):
    name: str = Field(..., description="Unique source slug, e.g. 'swiggy_careers'")
    company_name: str = Field(..., description="Display company name, e.g. 'Swiggy'")
    ats_type: str = Field(..., pattern="^(lever|greenhouse|smartrecruiters|html)$")
    company_slug: str = Field(..., description="Company slug in ATS API")
    base_url: str = Field(..., description="Base API endpoint")
    schedule_interval_minutes: int = Field(60, ge=10, le=1440)


class ToggleSourceRequest(BaseModel):
    enabled: bool


class ScrapeCareerUrlRequest(BaseModel):
    url: str
    company_name: str | None = None
    town: str | None = None


class PushJobRequest(BaseModel):
    market_job_id: uuid.UUID
    notes: str | None = None
    status: str = Field("saved", pattern="^(saved|applied|interviewing|offered|recommended)$")


class BroadcastPushRequest(BaseModel):
    min_likelihood: float = Field(35.0, ge=0.0, le=100.0)
    max_jobs_per_student: int = Field(3, ge=1, le=10)
    town_filter: str | None = None


# ==============================================================================
# 1. CENTRAL JOB HUB & METRICS
# ==============================================================================

@router.get("/hub/stats")
async def get_hub_stats(
    market_client: MarketClient = Depends(get_market_client),
    db: AsyncSession = Depends(get_db),
):
    """Aggregated metrics across Central Repository and Life Layer."""
    market_stats = await market_client.get_hub_stats()
    source_stats = await market_client.get_sources_stats()

    students_count = (await db.execute(select(func.count(LifeUser.id)))).scalar_one() or 0
    total_pushed_jobs = (await db.execute(select(func.count(SavedJob.id)))).scalar_one() or 0

    return {
        "hub": market_stats,
        "scrapers": source_stats,
        "distribution": {
            "total_students": students_count,
            "total_jobs_distributed": total_pushed_jobs,
        },
    }


@router.get("/hub/jobs")
async def list_hub_jobs(
    q: str | None = None,
    company: str | None = None,
    town: str | None = None,
    remote_only: bool = False,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    market_client: MarketClient = Depends(get_market_client),
):
    """Search and browse all postings stored in the Centralized Repository."""
    jobs = await market_client.search_hub_jobs(
        q=q,
        company=company,
        town=town,
        remote_only=remote_only,
        skip=skip,
        limit=limit,
    )
    return [j.model_dump(mode="json") for j in jobs]


@router.delete("/hub/jobs/{job_id}")
async def delete_hub_job(
    job_id: str,
    market_client: MarketClient = Depends(get_market_client),
):
    """Delete a job from the centralized repository."""
    return await market_client.delete_hub_job(job_id)


# ==============================================================================
# 2. SCRAPER ORCHESTRATOR & SOURCES CONTROL
# ==============================================================================

@router.get("/sources")
async def list_sources(
    market_client: MarketClient = Depends(get_market_client),
):
    """List all registered ATS scraper sources."""
    sources = await market_client.list_sources()
    return [s.model_dump(mode="json") for s in sources]


@router.post("/sources", status_code=status.HTTP_201_CREATED)
async def create_source(
    payload: CreateSourceRequest,
    market_client: MarketClient = Depends(get_market_client),
):
    """Register a new employer ATS feed."""
    return await market_client.create_source(payload.model_dump())


@router.post("/sources/{source_name}/trigger")
async def trigger_source(
    source_name: str,
    market_client: MarketClient = Depends(get_market_client),
):
    """Trigger an immediate live ingestion crawl for an ATS feed."""
    return await market_client.trigger_source(source_name)


@router.patch("/sources/{source_name}/toggle")
async def toggle_source(
    source_name: str,
    payload: ToggleSourceRequest,
    market_client: MarketClient = Depends(get_market_client),
):
    """Enable or pause an employer ATS feed."""
    return await market_client.toggle_source(source_name, payload.enabled)


@router.delete("/sources/{source_name}")
async def delete_source(
    source_name: str,
    market_client: MarketClient = Depends(get_market_client),
):
    """Delete an employer ATS feed."""
    return await market_client.delete_source(source_name)


@router.get("/sources/logs")
async def get_source_logs(
    limit: int = Query(20, ge=1, le=100),
    market_client: MarketClient = Depends(get_market_client),
):
    """Fetch live scraper activity and execution logs."""
    return await market_client.get_source_logs(limit=limit)


@router.post("/crawler/scrape-url")
async def scrape_career_url(
    payload: ScrapeCareerUrlRequest,
    market_client: MarketClient = Depends(get_market_client),
):
    """On-demand crawler for an individual career page or ATS link."""
    return await market_client.scrape_url(
        url=payload.url,
        company_name=payload.company_name,
        town=payload.town,
    )


# ==============================================================================
# 3. STUDENT REDISTRIBUTION & PUSH ENGINE
# ==============================================================================

@router.get("/students")
async def list_students(
    db: AsyncSession = Depends(get_db),
):
    """List all registered students with verified academic dossiers and pipeline counts."""
    users_stmt = select(LifeUser).order_by(LifeUser.created_at.desc())
    res_users = await db.execute(users_stmt)
    users = res_users.scalars().all()

    students = []
    for u in users:
        # Latest snapshot
        snap_stmt = (
            select(StudentSnapshot)
            .where(StudentSnapshot.life_user_id == u.id)
            .order_by(StudentSnapshot.snapshot_at.desc())
            .limit(1)
        )
        snap = (await db.execute(snap_stmt)).scalars().first()

        # Preferences
        pref_stmt = select(UserPreferences).where(UserPreferences.life_user_id == u.id)
        pref = (await db.execute(pref_stmt)).scalars().first()

        # Saved jobs count
        saved_count = (await db.execute(
            select(func.count(SavedJob.id)).where(SavedJob.life_user_id == u.id)
        )).scalar_one() or 0

        students.append({
            "id": str(u.id),
            "email": u.email,
            "status": u.status,
            "created_at": u.created_at.isoformat(),
            "cgpa": snap.cgpa if snap else None,
            "department": snap.department if snap else "General",
            "skills": snap.skills_json if snap else [],
            "target_locations": pref.target_locations_json if pref else ["Pune", "Bengaluru"],
            "target_roles": pref.target_roles_json if pref else [],
            "remote_only": pref.remote_only if pref else False,
            "pipeline_count": saved_count,
        })

    return students


@router.get("/students/{user_id}/matches")
async def get_student_matches(
    user_id: uuid.UUID,
    limit: int = Query(30, ge=1, le=100),
    market_client: MarketClient = Depends(get_market_client),
    db: AsyncSession = Depends(get_db),
):
    """Evaluate and preview deterministic & ML placement matches for a student."""
    # Find user
    user = await db.get(LifeUser, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Student not found")

    snap_stmt = (
        select(StudentSnapshot)
        .where(StudentSnapshot.life_user_id == user_id)
        .order_by(StudentSnapshot.snapshot_at.desc())
        .limit(1)
    )
    snap = (await db.execute(snap_stmt)).scalars().first()

    pref_stmt = select(UserPreferences).where(UserPreferences.life_user_id == user_id)
    pref = (await db.execute(pref_stmt)).scalars().first()

    candidate = MatchingCandidateInput(
        skills=snap.skills_json if snap else [],
        target_roles=pref.target_roles_json if pref else [],
        target_locations=pref.target_locations_json if pref else ["Pune", "Bengaluru"],
        min_salary=pref.min_salary if pref else None,
        remote_preference=pref.remote_only if pref else False,
        cgpa=snap.cgpa if snap else None,
    )

    # Fetch jobs from central repository
    market_jobs = await market_client.list_jobs(skip=0, limit=200, remote_only=False)

    scored = _matching_engine.rank_jobs(candidate, market_jobs)

    # Fetch currently saved job IDs for this student
    saved_res = await db.execute(
        select(SavedJob.market_job_id).where(SavedJob.life_user_id == user_id)
    )
    saved_set = {str(r[0]) for r in saved_res.all()}

    output = []
    for item in scored[:limit]:
        m_dict = item.model_dump(mode="json")
        m_dict["is_pushed"] = str(item.job.id) in saved_set
        output.append(m_dict)

    return {
        "student_id": str(user_id),
        "email": user.email,
        "skills": candidate.skills,
        "target_locations": candidate.target_locations,
        "matches": output,
    }


@router.post("/students/{user_id}/push")
async def push_job_to_student(
    user_id: uuid.UUID,
    payload: PushJobRequest,
    market_client: MarketClient = Depends(get_market_client),
    db: AsyncSession = Depends(get_db),
):
    """Push a single job from the Central Hub into a student's career pipeline."""
    user = await db.get(LifeUser, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Student not found")

    # Check if already in pipeline
    stmt = select(SavedJob).where(
        SavedJob.life_user_id == user_id,
        SavedJob.market_job_id == payload.market_job_id,
    )
    existing = (await db.execute(stmt)).scalars().first()
    if existing:
        return {
            "status": "already_pushed",
            "saved_job_id": str(existing.id),
            "message": "Job is already present in student pipeline",
        }

    # Fetch from central market
    market_job = await market_client.get_job(payload.market_job_id)
    frozen_json = market_job.model_dump(mode="json")

    saved = SavedJob(
        life_user_id=user_id,
        market_job_id=payload.market_job_id,
        frozen_job_json=frozen_json,
        notes=payload.notes or "Pushed by Career Admin based on profile match",
        status=payload.status,
    )
    db.add(saved)
    await db.flush()

    event = PipelineEvent(
        saved_job_id=saved.id,
        from_status="none",
        to_status=payload.status,
        note=payload.notes or "Redistributed from Central Hub by Career Admin",
    )
    db.add(event)
    await db.commit()

    return {
        "status": "pushed",
        "saved_job_id": str(saved.id),
        "student_email": user.email,
        "job_title": market_job.title,
        "company": market_job.company,
    }


@router.post("/push/broadcast")
async def broadcast_push_to_students(
    payload: BroadcastPushRequest,
    market_client: MarketClient = Depends(get_market_client),
    db: AsyncSession = Depends(get_db),
):
    """
    Batch Redistribution Engine:
    Evaluates all registered students against the central catalog, and automatically
    pushes top matching opportunities directly to each student's career pipeline!
    """
    users_stmt = select(LifeUser).where(LifeUser.status == "active")
    users = (await db.execute(users_stmt)).scalars().all()

    # Pre-fetch candidate pool from central repository
    market_jobs = await market_client.list_jobs(skip=0, limit=200, remote_only=False)

    summary = []
    total_pushed = 0

    for u in users:
        # Snapshot
        snap = (await db.execute(
            select(StudentSnapshot)
            .where(StudentSnapshot.life_user_id == u.id)
            .order_by(StudentSnapshot.snapshot_at.desc())
            .limit(1)
        )).scalars().first()

        # Preferences
        pref = (await db.execute(
            select(UserPreferences).where(UserPreferences.life_user_id == u.id)
        )).scalars().first()

        candidate = MatchingCandidateInput(
            skills=snap.skills_json if snap else [],
            target_roles=pref.target_roles_json if pref else [],
            target_locations=pref.target_locations_json if pref else ["Pune", "Bengaluru"],
            min_salary=pref.min_salary if pref else None,
            remote_preference=pref.remote_only if pref else False,
            cgpa=snap.cgpa if snap else None,
        )

        scored = _matching_engine.rank_jobs(candidate, market_jobs)

        # Existing saved
        saved_res = await db.execute(
            select(SavedJob.market_job_id).where(SavedJob.life_user_id == u.id)
        )
        saved_ids = {r[0] for r in saved_res.all()}

        pushed_for_user = []
        for m in scored:
            if len(pushed_for_user) >= payload.max_jobs_per_student:
                break
            if m.job.id in saved_ids:
                continue
            if m.breakdown.placement_likelihood < payload.min_likelihood:
                continue

            # Push this job
            frozen_json = m.job.model_dump(mode="json")
            note_text = f"Pushed by Admin Broadcast ({m.breakdown.placement_likelihood:.0f}% Placement Likelihood - {m.breakdown.likelihood_tier})"
            
            saved = SavedJob(
                life_user_id=u.id,
                market_job_id=m.job.id,
                frozen_job_json=frozen_json,
                notes=note_text,
                status="saved",
            )
            db.add(saved)
            await db.flush()

            event = PipelineEvent(
                saved_job_id=saved.id,
                from_status="none",
                to_status="saved",
                note=note_text,
            )
            db.add(event)
            pushed_for_user.append(f"{m.job.company}: {m.job.title}")
            saved_ids.add(m.job.id)

        if pushed_for_user:
            total_pushed += len(pushed_for_user)
            summary.append({
                "student_email": u.email,
                "count": len(pushed_for_user),
                "jobs": pushed_for_user,
            })

    await db.commit()

    return {
        "status": "success",
        "students_evaluated": len(users),
        "total_jobs_pushed": total_pushed,
        "details": summary,
    }


@router.get("/distribution/history")
async def get_distribution_history(
    limit: int = Query(30, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """View recent distribution activity and pushed jobs across all students."""
    stmt = (
        select(SavedJob, LifeUser)
        .join(LifeUser, SavedJob.life_user_id == LifeUser.id)
        .order_by(SavedJob.saved_at.desc())
        .limit(limit)
    )
    res = await db.execute(stmt)
    rows = res.all()

    history = []
    for saved, user in rows:
        job_data = saved.frozen_job_json or {}
        history.append({
            "saved_job_id": str(saved.id),
            "student_email": user.email,
            "job_id": str(saved.market_job_id),
            "title": job_data.get("title", "Unknown Role"),
            "company": job_data.get("company", "Unknown Employer"),
            "town": job_data.get("town", "Unknown"),
            "status": saved.status,
            "saved_at": saved.saved_at.isoformat(),
            "notes": saved.notes,
        })

    return history
