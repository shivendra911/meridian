"""
Authentication and Identity Linking Endpoints for Life API.
"""
import uuid
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_life_user, get_placeflow_client
from app.core import security
from app.models.database import LifeUser, IdentityLink, StudentSnapshot, UserPreferences
from app.adapters.placeflow import PlaceflowClient

router = APIRouter()


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    life_user_id: uuid.UUID


class LinkPlaceflowRequest(BaseModel):
    placeflow_token: str


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, db: AsyncSession = Depends(get_db)):
    # Check existing email
    stmt = select(LifeUser).where(LifeUser.email == payload.email.lower().strip())
    res = await db.execute(stmt)
    if res.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email address already exists",
        )

    pwd_hash = security.hash_password(payload.password)
    user = LifeUser(
        email=payload.email.lower().strip(),
        password_hash=pwd_hash,
        status="active",
    )
    db.add(user)
    await db.flush()

    # Create default user preferences
    prefs = UserPreferences(
        life_user_id=user.id,
        target_roles_json=[],
        target_locations_json=[],
        min_salary=None,
        remote_only=False,
    )
    db.add(prefs)
    await db.commit()

    token = security.create_access_token(str(user.id))
    return TokenResponse(access_token=token, life_user_id=user.id)


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)):
    stmt = select(LifeUser).where(LifeUser.email == payload.email.lower().strip())
    res = await db.execute(stmt)
    user = res.scalars().first()

    if not user or not security.verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is suspended or deactivated",
        )

    token = security.create_access_token(str(user.id))
    return TokenResponse(access_token=token, life_user_id=user.id)


@router.post("/link/placeflow")
async def link_placeflow_identity(
    payload: LinkPlaceflowRequest,
    current_user: LifeUser = Depends(get_current_life_user),
    placeflow_client: PlaceflowClient = Depends(get_placeflow_client),
    db: AsyncSession = Depends(get_db),
):
    """
    Validates placeflow token via read adapter, creates/updates identity link,
    and captures a frozen StudentSnapshot.
    """
    profile = await placeflow_client.get_student_profile(payload.placeflow_token)

    # 1. Identity Link
    stmt = select(IdentityLink).where(
        IdentityLink.life_user_id == current_user.id,
        IdentityLink.provider == "placeflow",
    )
    res = await db.execute(stmt)
    link = res.scalars().first()

    if not link:
        link = IdentityLink(
            life_user_id=current_user.id,
            provider="placeflow",
            external_id=profile.student_id,
            metadata_json={"name": profile.name, "department": profile.department},
        )
        db.add(link)
    else:
        link.external_id = profile.student_id
        link.metadata_json = {"name": profile.name, "department": profile.department}

    # 2. Frozen Student Snapshot
    snapshot = StudentSnapshot(
        life_user_id=current_user.id,
        placeflow_student_id=profile.student_id,
        cgpa=profile.cgpa,
        department=profile.department,
        graduation_year=profile.batch,
        skills_json=profile.skills,
    )
    db.add(snapshot)
    await db.commit()

    return {
        "status": "linked",
        "provider": "placeflow",
        "student_id": profile.student_id,
        "name": profile.name,
        "department": profile.department,
        "skills_count": len(profile.skills),
    }
