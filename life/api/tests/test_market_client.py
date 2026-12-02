"""
Unit tests for MarketClient against mock ASGI transport.
"""
import uuid
import httpx
import pytest
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.requests import Request

from app.adapters.market_client import (
    MarketClient,
    MarketJobNotFound,
    MarketServiceUnavailable,
)
from app.domain.market import MarketJob, MarketSource

TEST_JOB_ID = "550e8400-e29b-41d4-a716-446655440000"

SAMPLE_JOB_DATA = {
    "id": TEST_JOB_ID,
    "source_id": "0626616e-7cd1-4ac7-af49-61cb0ea81878",
    "source_job_id": "py-eng-100",
    "title": "Software Engineer",
    "company": "Stripe",
    "location": "Remote",
    "description": "Building payment infrastructure.",
    "employment_type": "Full-time",
    "salary_min": 130000.0,
    "salary_max": 170000.0,
    "salary_currency": "USD",
    "remote": True,
    "url": "https://stripe.com/jobs/100",
    "tags": ["Python", "API"],
    "is_active": True,
}


async def mock_list_jobs(request: Request):
    return JSONResponse([SAMPLE_JOB_DATA])


async def mock_get_job(request: Request):
    job_id = request.path_params.get("job_id")
    if job_id == TEST_JOB_ID:
        return JSONResponse(SAMPLE_JOB_DATA)
    elif job_id == "500-error":
        return JSONResponse({"error": "Internal Error"}, status_code=500)
    return JSONResponse({"detail": "Job not found"}, status_code=404)


async def mock_list_sources(request: Request):
    return JSONResponse([
        {
            "id": "src-1",
            "name": "arbeitnow",
            "adapter_type": "arbeitnow",
            "base_url": "https://arbeitnow.com",
            "enabled": True,
            "status": "healthy",
            "failure_count": 0,
        }
    ])


@pytest.fixture
def mock_market_client():
    routes = [
        Route("/api/v1/jobs", mock_list_jobs, methods=["GET"]),
        Route("/api/v1/jobs/{job_id}", mock_get_job, methods=["GET"]),
        Route("/api/v1/sources", mock_list_sources, methods=["GET"]),
    ]
    app = Starlette(routes=routes)
    transport = httpx.ASGITransport(app=app)
    return MarketClient(base_url="http://mock-market", transport=transport)


@pytest.mark.asyncio
async def test_market_client_list_jobs(mock_market_client):
    jobs = await mock_market_client.list_jobs(skip=0, limit=10)
    assert isinstance(jobs, list)
    assert len(jobs) == 1
    assert str(jobs[0].id) == TEST_JOB_ID
    assert jobs[0].company == "Stripe"


@pytest.mark.asyncio
async def test_market_client_get_job(mock_market_client):
    job = await mock_market_client.get_job(uuid.UUID(TEST_JOB_ID))
    assert isinstance(job, MarketJob)
    assert job.title == "Software Engineer"


@pytest.mark.asyncio
async def test_market_client_get_job_not_found(mock_market_client):
    with pytest.raises(MarketJobNotFound):
        await mock_market_client.get_job(uuid.uuid4())


@pytest.mark.asyncio
async def test_market_client_list_sources(mock_market_client):
    sources = await mock_market_client.list_sources()
    assert isinstance(sources, list)
    assert len(sources) == 1
    assert sources[0].name == "arbeitnow"
