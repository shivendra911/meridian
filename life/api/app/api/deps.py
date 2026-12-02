"""
FastAPI dependencies for Meridian Life API.
"""
import uuid
from typing import AsyncGenerator
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core import security
from app.core.config import settings
from app.database.session import async_session_factory
from app.models.database import LifeUser
from app.adapters.market_client import MarketClient
from app.adapters.placeflow import PlaceflowClient
from app.services.gemini import MeridianGeminiService

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_factory() as session:
        yield session


async def get_current_life_user(
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> LifeUser:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = security.decode_access_token(token)
        user_id_str: str | None = payload.get("sub")
        if not user_id_str:
            raise unauthorized
        user_id = uuid.UUID(user_id_str)
    except Exception:
        raise unauthorized

    stmt = (
        select(LifeUser)
        .options(
            selectinload(LifeUser.identity_links),
            selectinload(LifeUser.snapshots),
            selectinload(LifeUser.preferences),
        )
        .where(LifeUser.id == user_id, LifeUser.status == "active")
    )
    result = await db.execute(stmt)
    user = result.scalars().first()
    if not user:
        raise unauthorized
    return user


def get_market_client() -> MarketClient:
    return MarketClient(
        base_url=settings.MARKET_SERVICE_URL,
        service_key=settings.MARKET_SERVICE_KEY,
    )


def get_placeflow_client() -> PlaceflowClient:
    return PlaceflowClient(base_url=settings.PLACEFLOW_BASE_URL)


def get_gemini_service() -> MeridianGeminiService:
    return MeridianGeminiService()
