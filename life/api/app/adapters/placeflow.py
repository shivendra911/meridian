"""
Placeflow Anti-Corruption Read Adapter.

Implements Rule R1 and Rule R3:
- Provides strictly READ-ONLY access to Placeflow.
- Uses the student's authenticated Bearer token.
- Translates raw institutional responses into Life domain models.
- Explicitly raises domain exceptions (PlaceflowAuthError, PlaceflowUserNotFound, PlaceflowUnavailable).
"""
from typing import Any
import httpx
import structlog

from app.core.exceptions import (
    PlaceflowAuthError,
    PlaceflowUserNotFound,
    PlaceflowUnavailable,
)
from app.domain.placeflow import (
    PlaceflowStudentProfile,
    PlaceflowSkill,
    PlaceflowAcademicSummary,
)

log = structlog.get_logger()


class PlaceflowClient:
    """
    Read-only anti-corruption client for Placeflow Campus ERP.
    Interacts exclusively via REST with student Bearer tokens.
    """

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8000",
        timeout: float = 10.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.transport = transport

    def _client(self, token: str) -> httpx.AsyncClient:
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "User-Agent": "Meridian-Life-Layer/1.0",
        }
        return httpx.AsyncClient(
            base_url=self.base_url,
            headers=headers,
            timeout=self.timeout,
            transport=self.transport,
        )

    def _handle_response_status(self, response: httpx.Response, endpoint: str) -> None:
        if response.status_code in (401, 403):
            log.warning("placeflow.auth_error", status_code=response.status_code, endpoint=endpoint)
            raise PlaceflowAuthError(f"Placeflow authentication failed ({response.status_code}): {response.text}")
        elif response.status_code == 404:
            log.info("placeflow.user_not_found", endpoint=endpoint)
            raise PlaceflowUserNotFound(f"Candidate record not found in Placeflow: {response.text}")
        elif response.status_code >= 500:
            log.error("placeflow.server_error", status_code=response.status_code, endpoint=endpoint)
            raise PlaceflowUnavailable(f"Placeflow server returned error ({response.status_code}): {response.text}")
        elif response.status_code != 200:
            raise PlaceflowUnavailable(f"Unexpected Placeflow response status ({response.status_code}): {response.text}")

    async def get_student_profile(self, token: str) -> PlaceflowStudentProfile:
        """
        Fetch authoritative candidate dossier snapshot from GET /api/student/me/.
        """
        endpoint = "/api/student/me/"
        try:
            async with self._client(token) as client:
                res = await client.get(endpoint)
                self._handle_response_status(res, endpoint)
                data = res.json()

                return PlaceflowStudentProfile(
                    student_id=data.get("student_id", ""),
                    name=data.get("name", ""),
                    email=data.get("email", ""),
                    department=data.get("department", ""),
                    batch=data.get("batch"),
                    year=data.get("year"),
                    cgpa=data.get("cgpa"),
                    skills=data.get("skills") or [],
                    placement_status=data.get("placement_status"),
                    phone=data.get("phone"),
                    remarks=data.get("remarks"),
                    ml_opt_out=bool(data.get("ml_opt_out", False)),
                    mentorship_relations=data.get("mentorship_relations") or [],
                )
        except (httpx.TimeoutException, httpx.NetworkError, httpx.ConnectError) as exc:
            log.error("placeflow.network_unavailable", endpoint=endpoint, error=str(exc))
            raise PlaceflowUnavailable(f"Placeflow unreachable at {self.base_url}: {exc}") from exc

    async def get_student_skills(self, token: str) -> list[PlaceflowSkill]:
        """
        Fetch verified candidate skills from dossier and recommendations.
        """
        # Primary: Dossier skills from /api/student/me/
        profile = await self.get_student_profile(token)
        skills: list[PlaceflowSkill] = []
        seen_names = set()

        for skill_name in profile.skills:
            clean_name = skill_name.strip()
            if clean_name and clean_name.lower() not in seen_names:
                seen_names.add(clean_name.lower())
                skills.append(
                    PlaceflowSkill(
                        name=clean_name,
                        category="Dossier",
                        demand_weight=1.0,
                        is_verified=True,
                    )
                )

        # Secondary: Query recommended skill gaps if available
        endpoint = "/api/student/insights/skills/"
        try:
            async with self._client(token) as client:
                res = await client.get(endpoint)
                if res.status_code == 200:
                    insights = res.json()
                    for gap in insights.get("skill_gaps", []):
                        gname = (gap.get("skill") or "").strip()
                        if gname and gname.lower() not in seen_names:
                            seen_names.add(gname.lower())
                            skills.append(
                                PlaceflowSkill(
                                    name=gname,
                                    category=gap.get("category", "Recommended"),
                                    demand_weight=float(gap.get("demand_weight", 0.8)),
                                    is_verified=False,
                                )
                            )
        except Exception as exc:
            log.info("placeflow.insights_skills_skipped", reason=str(exc))

        return skills

    async def get_academic_summary(self, token: str) -> PlaceflowAcademicSummary:
        """
        Fetch academic standing, progression, and ledger from GET /api/student/academics/.
        """
        endpoint = "/api/student/academics/"
        try:
            async with self._client(token) as client:
                res = await client.get(endpoint)
                self._handle_response_status(res, endpoint)
                data = res.json()

                courses = data.get("courses") or []
                completed = sum(1 for c in courses if c.get("status") == "COMPLETED")

                return PlaceflowAcademicSummary(
                    student_id=data.get("student_id", ""),
                    cgpa=float(data.get("cgpa", 0.0) or 0.0),
                    attendance=float(data.get("attendance", 0.0) or 0.0),
                    backlogs=int(data.get("backlogs", 0) or 0),
                    department=data.get("department", ""),
                    year=data.get("year"),
                    batch=data.get("batch"),
                    courses_completed=completed,
                    courses=courses,
                )
        except (httpx.TimeoutException, httpx.NetworkError, httpx.ConnectError) as exc:
            log.error("placeflow.network_unavailable", endpoint=endpoint, error=str(exc))
            raise PlaceflowUnavailable(f"Placeflow unreachable at {self.base_url}: {exc}") from exc
