"""
Personal Career Pipeline Endpoints for Life API.
"""
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_db, get_current_life_user
from app.models.database import LifeUser, SavedJob, PipelineEvent

router = APIRouter()


@router.get("/pipeline")
async def get_my_pipeline(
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
    saved_jobs = res.scalars().all()

    buckets: dict[str, list[dict]] = {
        "saved": [],
        "applied": [],
        "interviewing": [],
        "offered": [],
        "rejected": [],
        "archived": [],
    }

    all_events = []
    for sj in saved_jobs:
        job_card = {
            "id": str(sj.id),
            "market_job_id": str(sj.market_job_id),
            "title": sj.frozen_job_json.get("title", ""),
            "company": sj.frozen_job_json.get("company", ""),
            "location": sj.frozen_job_json.get("location", ""),
            "remote": sj.frozen_job_json.get("remote", False),
            "url": sj.frozen_job_json.get("url", ""),
            "status": sj.status,
            "saved_at": sj.saved_at.isoformat(),
            "notes": sj.notes,
        }
        if sj.status in buckets:
            buckets[sj.status].append(job_card)
        else:
            buckets["saved"].append(job_card)

        for ev in sj.pipeline_events:
            all_events.append({
                "event_id": str(ev.id),
                "saved_job_id": str(sj.id),
                "job_title": sj.frozen_job_json.get("title", ""),
                "company": sj.frozen_job_json.get("company", ""),
                "from_status": ev.from_status,
                "to_status": ev.to_status,
                "note": ev.note,
                "timestamp": ev.timestamp.isoformat(),
            })

    # Sort timeline chronologically descending
    all_events.sort(key=lambda x: x["timestamp"], reverse=True)

    summary_counts = {k: len(v) for k, v in buckets.items()}
    summary_counts["total_active"] = sum(
        len(buckets[k]) for k in ["saved", "applied", "interviewing", "offered"]
    )

    return {
        "summary": summary_counts,
        "stages": buckets,
        "timeline": all_events,
    }
