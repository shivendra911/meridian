"""
Saved Jobs, Market Proxy, Deterministic Matching, and Skills-Gap Endpoints.
"""
import uuid
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_db, get_current_life_user, get_market_client, get_gemini_service
from app.models.database import LifeUser, SavedJob, PipelineEvent, StudentSnapshot, UserPreferences
from app.adapters.market_client import MarketClient
from app.services.gemini import MeridianGeminiService
from app.services.matching import (
    DeterministicMatchingEngine,
    MatchingCandidateInput,
    JobMatchResult,
)

router = APIRouter()


class SaveJobRequest(BaseModel):
    market_job_id: uuid.UUID
    notes: str | None = None


class UpdateSavedJobRequest(BaseModel):
    status: str = Field(..., pattern="^(saved|applied|interviewing|offered|rejected|archived)$")
    notes: str | None = None


@router.get("/me/saved-jobs")
async def list_my_saved_jobs(
    current_user: LifeUser = Depends(get_current_life_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(SavedJob)
        .options(selectinload(SavedJob.pipeline_events))
        .where(SavedJob.life_user_id == current_user.id)
        .order_by(SavedJob.saved_at.desc())
    )
    res = await db.execute(stmt)
    jobs = res.scalars().all()

    return [
        {
            "id": str(j.id),
            "market_job_id": str(j.market_job_id),
            "status": j.status,
            "saved_at": j.saved_at.isoformat(),
            "notes": j.notes,
            "job": j.frozen_job_json,
            "events_count": len(j.pipeline_events),
        }
        for j in jobs
    ]


@router.post("/me/saved-jobs", status_code=status.HTTP_201_CREATED)
async def save_job(
    payload: SaveJobRequest,
    current_user: LifeUser = Depends(get_current_life_user),
    market_client: MarketClient = Depends(get_market_client),
    db: AsyncSession = Depends(get_db),
):
    # Check if already saved
    stmt = select(SavedJob).where(
        SavedJob.life_user_id == current_user.id,
        SavedJob.market_job_id == payload.market_job_id,
    )
    res = await db.execute(stmt)
    existing = res.scalars().first()
    if existing:
        return {
            "status": "already_saved",
            "saved_job_id": str(existing.id),
            "job": existing.frozen_job_json,
        }

    # Fetch and freeze posting from Market Service
    market_job = await market_client.get_job(payload.market_job_id)
    frozen_json = market_job.model_dump(mode="json")

    saved = SavedJob(
        life_user_id=current_user.id,
        market_job_id=payload.market_job_id,
        frozen_job_json=frozen_json,
        notes=payload.notes,
        status="saved",
    )
    db.add(saved)
    await db.flush()

    # Initial pipeline event
    event = PipelineEvent(
        saved_job_id=saved.id,
        from_status="none",
        to_status="saved",
        note="Job saved to personal pipeline",
    )
    db.add(event)
    await db.commit()

    return {
        "status": "saved",
        "saved_job_id": str(saved.id),
        "job": frozen_json,
    }


@router.patch("/me/saved-jobs/{saved_job_id}")
async def update_saved_job_status(
    saved_job_id: uuid.UUID,
    payload: UpdateSavedJobRequest,
    current_user: LifeUser = Depends(get_current_life_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(SavedJob).where(
        SavedJob.id == saved_job_id,
        SavedJob.life_user_id == current_user.id,
    )
    res = await db.execute(stmt)
    saved = res.scalars().first()
    if not saved:
        raise HTTPException(status_code=404, detail="Saved job not found")

    old_status = saved.status
    saved.status = payload.status
    if payload.notes is not None:
        saved.notes = payload.notes

    event = PipelineEvent(
        saved_job_id=saved.id,
        from_status=old_status,
        to_status=payload.status,
        note=payload.notes or f"Status transitioned from {old_status} to {payload.status}",
    )
    db.add(event)
    await db.commit()

    return {
        "saved_job_id": str(saved.id),
        "from_status": old_status,
        "to_status": payload.status,
        "status": "updated",
    }


@router.get("/market/jobs")
async def proxy_market_jobs(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    remote_only: bool = False,
    town: str | None = None,
    location: str | None = None,
    market_client: MarketClient = Depends(get_market_client),
):
    jobs = await market_client.list_jobs(
        skip=skip,
        limit=limit,
        remote_only=remote_only,
        town=town,
        location=location,
    )
    return [j.model_dump(mode="json") for j in jobs]


class ScrapeCareerPageRequest(BaseModel):
    url: str
    company_name: str | None = None
    town: str | None = None


@router.post("/market/scrape-url")
async def trigger_scrape_career_url(
    payload: ScrapeCareerPageRequest,
    current_user: LifeUser = Depends(get_current_life_user),
    market_client: MarketClient = Depends(get_market_client),
):
    """
    On-Demand Centralized Ingestion:
    Scrapes an employer career page or ATS link once, stores all postings in the
    centralized database, and makes them instantly available for all student searches.
    """
    return await market_client.scrape_url(
        url=payload.url,
        company_name=payload.company_name,
        town=payload.town,
    )


@router.get("/market/match")
async def get_market_matches(
    limit: int = Query(50, ge=1, le=200),
    location: str | None = None,
    remote_only: bool | None = None,
    current_user: LifeUser = Depends(get_current_life_user),
    market_client: MarketClient = Depends(get_market_client),
    db: AsyncSession = Depends(get_db),
):
    """
    Returns deterministically scored and ranked open-market jobs.
    Evaluates candidate skills from latest snapshot + user preferences.
    Supports optional location filtering to rank matches for specific towns.
    """
    # 1. Gather latest snapshot skills and CGPA
    stmt_snap = (
        select(StudentSnapshot)
        .where(StudentSnapshot.life_user_id == current_user.id)
        .order_by(StudentSnapshot.snapshot_at.desc())
        .limit(1)
    )
    res_snap = await db.execute(stmt_snap)
    snap = res_snap.scalars().first()

    skills = snap.skills_json if snap else []
    cgpa = snap.cgpa if snap else None

    # 2. Gather user preferences
    stmt_pref = select(UserPreferences).where(UserPreferences.life_user_id == current_user.id)
    res_pref = await db.execute(stmt_pref)
    pref = res_pref.scalars().first()

    is_remote_only = remote_only if remote_only is not None else (pref.remote_only if pref else False)

    candidate = MatchingCandidateInput(
        skills=skills,
        cgpa=cgpa,
        target_roles=pref.target_roles_json if pref else [],
        target_locations=pref.target_locations_json if pref else [],
        min_salary=pref.min_salary if pref else None,
        remote_only=is_remote_only,
    )

    # 3. Fetch candidate jobs from Market service
    jobs_pool = []
    seen_ids = set()

    # Determine query locations
    query_locations = []
    if location and location.strip() and location.strip().lower() not in ("all", "remote"):
        query_locations.append(location.strip())
    elif candidate.target_locations:
        query_locations.extend([tl.strip() for tl in candidate.target_locations if tl.strip()])

    for loc in query_locations:
        loc_jobs = await market_client.list_jobs(skip=0, limit=100, town=loc)
        for j in loc_jobs:
            if j.id not in seen_ids:
                jobs_pool.append(j)
                seen_ids.add(j.id)

    # Always fetch recent general catalog postings as well
    general_jobs = await market_client.list_jobs(skip=0, limit=200, remote_only=candidate.remote_only)
    for j in general_jobs:
        if j.id not in seen_ids:
            jobs_pool.append(j)
            seen_ids.add(j.id)

    # 4. Rank with Deterministic Matching Engine
    ranked = DeterministicMatchingEngine.rank_jobs(candidate, jobs_pool)

    # Optional post-filter if specific location was explicitly requested
    if location and location.strip().lower() not in ("all", "remote"):
        loc_req = location.strip().lower()
        filtered_ranked = []
        for match in ranked:
            loc_text = f"{match.job.location or ''} {match.job.town or ''} {match.job.district or ''}".lower()
            if loc_req in loc_text:
                filtered_ranked.append(match)
            elif loc_req in ("delhi ncr", "delhi", "ncr") and any(k in loc_text for k in ("delhi", "noida", "gurgaon", "gurugram", "faridabad", "ghaziabad")):
                filtered_ranked.append(match)
            elif loc_req in ("bengaluru", "bangalore") and any(k in loc_text for k in ("bengaluru", "bangalore", "whitefield", "electronic city", "koramangala")):
                filtered_ranked.append(match)
            elif loc_req in ("mumbai", "bombay") and any(k in loc_text for k in ("mumbai", "bombay", "navi mumbai", "thane", "bkc", "powai", "andheri")):
                filtered_ranked.append(match)
            elif loc_req in ("pune", "poona") and any(k in loc_text for k in ("pune", "poona", "hinjewadi", "magarpatta", "baner", "wakad")):
                filtered_ranked.append(match)
            elif loc_req in ("hyderabad", "secunderabad") and any(k in loc_text for k in ("hyderabad", "secunderabad", "cyberabad", "hitec city")):
                filtered_ranked.append(match)
        ranked = filtered_ranked
    elif location and location.strip().lower() == "remote":
        ranked = [m for m in ranked if m.job.remote]

    results = []
    for match in ranked[:limit]:
        results.append({
            "overall_score": match.overall_score,
            "explanation": match.explanation,
            "breakdown": match.breakdown.model_dump(),
            "job": match.job.model_dump(mode="json"),
        })

    return results


@router.get("/ai/status")
async def get_ai_status(
    gemini: MeridianGeminiService = Depends(get_gemini_service),
):
    """Report whether Gemini API is configured for Meridian Life API."""
    return {
        "gemini_enabled": gemini.is_available(),
        "model": gemini.model,
        "fallback": "deterministic_fallback",
    }


@router.get("/market/{job_id}/ai-fit")
async def get_job_ai_fit(
    job_id: uuid.UUID,
    current_user: LifeUser = Depends(get_current_life_user),
    market_client: MarketClient = Depends(get_market_client),
    gemini: MeridianGeminiService = Depends(get_gemini_service),
    db: AsyncSession = Depends(get_db),
):
    """
    Combines deterministic match scoring with a grounded Gemini API fit explanation
    for a specific open-market job.
    """
    job = await market_client.get_job(job_id)

    stmt_snap = (
        select(StudentSnapshot)
        .where(StudentSnapshot.life_user_id == current_user.id)
        .order_by(StudentSnapshot.snapshot_at.desc())
        .limit(1)
    )
    snap = (await db.execute(stmt_snap)).scalars().first()
    skills = snap.skills_json if snap else []
    cgpa = snap.cgpa if snap else None

    stmt_pref = select(UserPreferences).where(UserPreferences.life_user_id == current_user.id)
    pref = (await db.execute(stmt_pref)).scalars().first()
    target_roles = pref.target_roles_json if pref else []

    candidate = MatchingCandidateInput(
        skills=skills,
        cgpa=cgpa,
        target_roles=target_roles,
        target_locations=pref.target_locations_json if pref else [],
        min_salary=pref.min_salary if pref else None,
        remote_only=pref.remote_only if pref else False,
    )
    match_res = DeterministicMatchingEngine.match_job(candidate, job)

    analysis = await gemini.analyze_job_fit(
        candidate_skills=skills,
        candidate_cgpa=cgpa,
        target_roles=target_roles,
        job_title=job.title,
        job_company=job.company,
        job_description=job.description,
        matched_skills=match_res.breakdown.matched_skills,
        missing_skills=match_res.breakdown.missing_skills,
        deterministic_score=match_res.overall_score,
    )

    return {
        "job_id": str(job.id),
        "overall_score": match_res.overall_score,
        "breakdown": match_res.breakdown.model_dump(),
        "analysis": analysis.model_dump(),
    }


@router.get("/me/skills-gap")
async def get_skills_gap(
    include_ai_roadmap: bool = Query(False, description="Include Gemini-generated upskilling roadmap"),
    current_user: LifeUser = Depends(get_current_life_user),
    market_client: MarketClient = Depends(get_market_client),
    gemini: MeridianGeminiService = Depends(get_gemini_service),
    db: AsyncSession = Depends(get_db),
):
    """
    Analyzes missing skills across open-market postings matching user's target roles.
    """
    stmt_snap = (
        select(StudentSnapshot)
        .where(StudentSnapshot.life_user_id == current_user.id)
        .order_by(StudentSnapshot.snapshot_at.desc())
        .limit(1)
    )
    res_snap = await db.execute(stmt_snap)
    snap = res_snap.scalars().first()
    user_skills = set(s.lower() for s in (snap.skills_json if snap else []))

    stmt_pref = select(UserPreferences).where(UserPreferences.life_user_id == current_user.id)
    res_pref = await db.execute(stmt_pref)
    pref = res_pref.scalars().first()
    target_roles = [r.lower() for r in (pref.target_roles_json if pref else [])]

    jobs = await market_client.list_jobs(skip=0, limit=100)

    # Filter jobs matching target roles if any
    relevant_jobs = []
    for j in jobs:
        if target_roles:
            if any(r in j.title.lower() for r in target_roles):
                relevant_jobs.append(j)
        else:
            relevant_jobs.append(j)

    missing_skill_counts: dict[str, int] = {}
    total_relevant = len(relevant_jobs)

    for job in relevant_jobs:
        for tag in job.tags:
            tag_clean = tag.strip()
            if tag_clean and tag_clean.lower() not in user_skills:
                missing_skill_counts[tag_clean] = missing_skill_counts.get(tag_clean, 0) + 1

    ranked_gaps = sorted(
        [
            {
                "skill": skill,
                "frequency": count,
                "demand_pct": round((count / max(1, total_relevant)) * 100, 1),
            }
            for skill, count in missing_skill_counts.items()
        ],
        key=lambda x: x["frequency"],
        reverse=True,
    )

    response: dict[str, Any] = {
        "user_skills_count": len(user_skills),
        "target_roles": pref.target_roles_json if pref else [],
        "jobs_analyzed": total_relevant,
        "skill_gaps": ranked_gaps[:10],
    }

    if include_ai_roadmap:
        roadmap = await gemini.generate_skills_roadmap(
            user_skills=list(snap.skills_json if snap else []),
            target_roles=pref.target_roles_json if pref else [],
            top_gaps=ranked_gaps[:5],
        )
        response["ai_roadmap"] = roadmap.model_dump()

    return response
