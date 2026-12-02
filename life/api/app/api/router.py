"""
Main API Router for Meridian Life Layer.
"""
from fastapi import APIRouter
from app.api.endpoints import auth, profile, jobs, pipeline, privacy, admin

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(profile.router, prefix="/me", tags=["Profile & Preferences"])
api_router.include_router(jobs.router, tags=["Jobs & Market Match"])
api_router.include_router(pipeline.router, prefix="/me", tags=["Pipeline"])
api_router.include_router(privacy.router, prefix="/me", tags=["Privacy & DPDP"])
api_router.include_router(admin.router, prefix="/admin", tags=["Admin Control Hub & Redistribution"])
