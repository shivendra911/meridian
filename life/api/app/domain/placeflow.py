"""
Anti-corruption domain models translating raw Placeflow responses into Life domain types.
"""
from typing import Any
from pydantic import BaseModel, Field


class PlaceflowSkill(BaseModel):
    """Domain model for a verified or extracted candidate skill."""
    name: str = Field(..., description="Canonical name of the skill")
    category: str | None = Field(default=None, description="Domain or discipline category")
    demand_weight: float = Field(default=1.0, ge=0.0, le=1.0, description="Relative market demand weight")
    is_verified: bool = Field(default=True, description="Whether skill was verified through academic coursework or dossier")


class PlaceflowAcademicSummary(BaseModel):
    """Domain model summarizing academic records, progression, and attendance."""
    student_id: str
    cgpa: float = Field(default=0.0, ge=0.0, le=10.0)
    attendance: float = Field(default=0.0, ge=0.0, le=100.0)
    backlogs: int = Field(default=0, ge=0)
    department: str = Field(default="")
    year: int | None = None
    batch: int | None = None
    courses_completed: int = Field(default=0, ge=0)
    courses: list[dict[str, Any]] = Field(default_factory=list)


class PlaceflowStudentProfile(BaseModel):
    """Domain model representing a verified student career dossier snapshot from Placeflow."""
    student_id: str
    name: str
    email: str
    department: str
    batch: int | None = None
    year: int | None = None
    cgpa: float | None = None
    skills: list[str] = Field(default_factory=list)
    placement_status: str | None = None
    phone: str | None = None
    remarks: str | None = None
    ml_opt_out: bool = False
    mentorship_relations: list[dict[str, Any]] = Field(default_factory=list)
