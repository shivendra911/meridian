"""
Market Service Client for Meridian Life Layer.

Consumes the Market Service (Job Ingestion Platform) via versioned HTTP contract:
- GET /api/v1/jobs
- GET /api/v1/jobs/{id}
- GET /api/v1/sources
- Passes X-Market-Service-Key if configured.
- Implements exponential backoff retries via tenacity for transient errors.
"""
import uuid
import httpx
import structlog
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.core.config import settings
from app.core.exceptions import LifeError
from app.domain.market import MarketJob, MarketSource

log = structlog.get_logger()


class MarketServiceError(LifeError):
    """Base error for Market Service calls."""
    pass


class MarketJobNotFound(MarketServiceError):
    """Raised when a job ID is not found in the Market catalog."""
    pass


class MarketServiceUnavailable(MarketServiceError):
    """Raised when the Market Service is offline or returns 5xx."""
    pass


class MarketClient:
    """Async HTTP client for Market catalog and ingestion service."""

    def __init__(
        self,
        base_url: str | None = None,
        service_key: str | None = None,
        timeout: float = 10.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self.base_url = (base_url or settings.MARKET_SERVICE_URL).rstrip("/")
        self.service_key = service_key or settings.MARKET_SERVICE_KEY
        self.timeout = timeout
        self.transport = transport

    def _client(self) -> httpx.AsyncClient:
        headers = {
            "Accept": "application/json",
            "User-Agent": "Meridian-Life-Layer/1.0",
        }
        if self.service_key:
            headers["X-Market-Service-Key"] = self.service_key

        return httpx.AsyncClient(
            base_url=self.base_url,
            headers=headers,
            timeout=self.timeout,
            transport=self.transport,
            follow_redirects=True,
        )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=3.0),
        retry=retry_if_exception_type((httpx.NetworkError, httpx.TimeoutException)),
        reraise=True,
    )
    async def list_jobs(
        self,
        skip: int = 0,
        limit: int = 20,
        remote_only: bool = False,
        source_id: uuid.UUID | None = None,
        town: str | None = None,
        location: str | None = None,
    ) -> list[MarketJob]:
        """Fetch paginated active jobs from Market service."""
        params: dict[str, str | int | bool] = {
            "skip": skip,
            "limit": limit,
            "remote_only": remote_only,
        }
        if source_id:
            params["source_id"] = str(source_id)
        if town:
            params["town"] = town
        if location:
            params["location"] = location

        try:
            async with self._client() as client:
                res = await client.get("/api/v1/jobs/", params=params)
                if res.status_code >= 500:
                    raise MarketServiceUnavailable(f"Market service returned {res.status_code}: {res.text}")
                res.raise_for_status()

                items = res.json()
                return [MarketJob.model_validate(item) for item in items]
        except (httpx.TimeoutException, httpx.NetworkError) as exc:
            log.error("market_client.list_jobs.unavailable", error=str(exc))
            raise MarketServiceUnavailable(f"Market service unreachable: {exc}") from exc

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=3.0),
        retry=retry_if_exception_type((httpx.NetworkError, httpx.TimeoutException)),
        reraise=True,
    )
    async def get_job(self, job_id: uuid.UUID | str) -> MarketJob:
        """Fetch single job posting by UUID."""
        try:
            async with self._client() as client:
                res = await client.get(f"/api/v1/jobs/{job_id}")
                if res.status_code == 404:
                    raise MarketJobNotFound(f"Job {job_id} not found in Market service")
                if res.status_code >= 500:
                    raise MarketServiceUnavailable(f"Market service returned {res.status_code}: {res.text}")
                res.raise_for_status()

                return MarketJob.model_validate(res.json())
        except (httpx.TimeoutException, httpx.NetworkError) as exc:
            log.error("market_client.get_job.unavailable", job_id=str(job_id), error=str(exc))
            raise MarketServiceUnavailable(f"Market service unreachable: {exc}") from exc

    @retry(
        stop=stop_after_attempt(2),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=2.0),
        retry=retry_if_exception_type((httpx.NetworkError, httpx.TimeoutException)),
        reraise=True,
    )
    async def list_sources(self) -> list[MarketSource]:
        """Fetch list of registered Market ingestion sources."""
        try:
            async with self._client() as client:
                res = await client.get("/api/v1/sources")
                if res.status_code >= 500:
                    raise MarketServiceUnavailable(f"Market service returned {res.status_code}: {res.text}")
                res.raise_for_status()

                items = res.json()
                return [MarketSource.model_validate(item) for item in items]
        except (httpx.TimeoutException, httpx.NetworkError) as exc:
            log.error("market_client.list_sources.unavailable", error=str(exc))
            raise MarketServiceUnavailable(f"Market service unreachable: {exc}") from exc

    async def scrape_url(self, url: str, company_name: str | None = None, town: str | None = None) -> dict:
        """Trigger on-demand ingestion of an employer career page directly into the centralized source."""
        try:
            async with self._client() as client:
                res = await client.post(
                    "/api/v1/crawler/scrape-url",
                    json={"url": url, "company_name": company_name, "town": town, "save_to_catalog": True},
                )
                if res.status_code >= 500:
                    raise MarketServiceUnavailable(f"Market service returned {res.status_code}: {res.text}")
                res.raise_for_status()
                return res.json()
        except (httpx.TimeoutException, httpx.NetworkError) as exc:
            log.error("market_client.scrape_url.unavailable", url=url, error=str(exc))
            raise MarketServiceUnavailable(f"Market service unreachable: {exc}") from exc

    async def get_hub_stats(self) -> dict:
        """Fetch aggregated Central Job Hub metrics."""
        try:
            async with self._client() as client:
                res = await client.get("/api/v1/jobs/admin/stats")
                res.raise_for_status()
                return res.json()
        except Exception as exc:
            log.error("market_client.get_hub_stats.failed", error=str(exc))
            return {
                "total_jobs": 0,
                "active_jobs": 0,
                "remote_jobs": 0,
                "by_town": [],
                "by_company": [],
                "by_ats": [],
            }

    async def get_sources_stats(self) -> dict:
        """Fetch scraping health and run metrics."""
        try:
            async with self._client() as client:
                res = await client.get("/api/v1/sources/stats")
                res.raise_for_status()
                return res.json()
        except Exception as exc:
            log.error("market_client.get_sources_stats.failed", error=str(exc))
            return {
                "total_sources": 0,
                "active_sources": 0,
                "total_runs": 0,
                "success_runs": 0,
                "failed_runs": 0,
                "success_rate": 100.0,
            }

    async def get_source_logs(self, limit: int = 20) -> list[dict]:
        """Fetch recent crawler and scraper run logs."""
        try:
            async with self._client() as client:
                res = await client.get(f"/api/v1/sources/logs?limit={limit}")
                res.raise_for_status()
                return res.json()
        except Exception as exc:
            log.error("market_client.get_source_logs.failed", error=str(exc))
            return []

    async def create_source(self, payload: dict) -> dict:
        """Register a new ATS employer feed."""
        try:
            async with self._client() as client:
                res = await client.post("/api/v1/sources/", json=payload)
                res.raise_for_status()
                return res.json()
        except Exception as exc:
            log.error("market_client.create_source.failed", error=str(exc))
            raise

    async def trigger_source(self, source_name: str) -> dict:
        """Trigger instant ingestion run for a source."""
        try:
            async with self._client() as client:
                res = await client.post(f"/api/v1/sources/{source_name}/trigger")
                res.raise_for_status()
                return res.json()
        except Exception as exc:
            log.error("market_client.trigger_source.failed", source=source_name, error=str(exc))
            raise

    async def toggle_source(self, source_name: str, enabled: bool) -> dict:
        """Pause or resume a source feed."""
        try:
            async with self._client() as client:
                res = await client.patch(f"/api/v1/sources/{source_name}/toggle", json={"enabled": enabled})
                res.raise_for_status()
                return res.json()
        except Exception as exc:
            log.error("market_client.toggle_source.failed", source=source_name, error=str(exc))
            raise

    async def delete_source(self, source_name: str) -> dict:
        """Delete an employer source."""
        try:
            async with self._client() as client:
                res = await client.delete(f"/api/v1/sources/{source_name}")
                res.raise_for_status()
                return res.json()
        except Exception as exc:
            log.error("market_client.delete_source.failed", source=source_name, error=str(exc))
            raise

    async def search_hub_jobs(
        self,
        q: str | None = None,
        company: str | None = None,
        town: str | None = None,
        remote_only: bool = False,
        skip: int = 0,
        limit: int = 50,
    ) -> list[MarketJob]:
        """Search and filter the centralized job catalog."""
        params: dict = {"skip": skip, "limit": limit, "remote_only": remote_only}
        if q:
            params["q"] = q
        if company:
            params["company"] = company
        if town:
            params["town"] = town

        try:
            async with self._client() as client:
                res = await client.get("/api/v1/jobs/", params=params)
                res.raise_for_status()
                return [MarketJob.model_validate(item) for item in res.json()]
        except Exception as exc:
            log.error("market_client.search_hub_jobs.failed", error=str(exc))
            return []

    async def delete_hub_job(self, job_id: str) -> dict:
        """Delete a job from the central repository."""
        try:
            async with self._client() as client:
                res = await client.delete(f"/api/v1/jobs/{job_id}")
                res.raise_for_status()
                return res.json()
        except Exception as exc:
            log.error("market_client.delete_hub_job.failed", job_id=job_id, error=str(exc))
            raise
