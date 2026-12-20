"""Request schemas (pydantic). Responses are plain dicts built by the
serializers in services.py so hidden test data can be excluded by
construction for student-facing views."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from .judge import COMPARE_MODES, SCORING_MODES
from .models import LANGUAGES, ROLES


class RegisterIn(BaseModel):
    email: EmailStr
    name: str = Field(min_length=1, max_length=160)
    password: str = Field(min_length=6, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class UserCreateIn(RegisterIn):
    role: str = "student"

    @field_validator("role")
    @classmethod
    def _role(cls, v: str) -> str:
        if v not in ROLES:
            raise ValueError(f"role must be one of {ROLES}")
        return v


class UserUpdateIn(BaseModel):
    name: str | None = None
    role: str | None = None
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=6)

    @field_validator("role")
    @classmethod
    def _role(cls, v: str | None) -> str | None:
        if v is not None and v not in ROLES:
            raise ValueError(f"role must be one of {ROLES}")
        return v


class TestCaseIn(BaseModel):
    stdin: str = ""
    expected_output: str = ""
    is_public: bool = False
    weight: float = Field(default=1.0, gt=0)


class ProblemIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    statement: str = ""
    difficulty: str = "easy"
    time_limit_s: float = Field(default=2.0, gt=0, le=30)
    memory_mb: int = Field(default=256, ge=16, le=4096)
    output_limit: int = Field(default=1_000_000, gt=0)
    compare_mode: str = "token"
    scoring: str = "partial"
    ai_weight: float = Field(default=0.2, ge=0, le=1)
    starter_code: dict[str, str] = {}
    reference_solution: str = ""
    reference_language: str = "python"
    test_cases: list[TestCaseIn] = []

    @field_validator("compare_mode")
    @classmethod
    def _cmp(cls, v: str) -> str:
        if v not in COMPARE_MODES:
            raise ValueError(f"compare_mode must be one of {COMPARE_MODES}")
        return v

    @field_validator("scoring")
    @classmethod
    def _scoring(cls, v: str) -> str:
        if v not in SCORING_MODES:
            raise ValueError(f"scoring must be one of {SCORING_MODES}")
        return v

    @field_validator("reference_language")
    @classmethod
    def _lang(cls, v: str) -> str:
        if v not in LANGUAGES:
            raise ValueError(f"language must be one of {LANGUAGES}")
        return v


class ProblemUpdateIn(ProblemIn):
    title: str | None = None  # type: ignore[assignment]
    test_cases: list[TestCaseIn] | None = None  # type: ignore[assignment]


class ExamIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = ""
    access_code: str | None = Field(default=None, max_length=32)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    duration_minutes: int = Field(default=120, gt=0)
    problem_ids: list[int] = []


class ExamUpdateIn(ExamIn):
    title: str | None = None  # type: ignore[assignment]
    problem_ids: list[int] | None = None  # type: ignore[assignment]


class JoinExamIn(BaseModel):
    access_code: str = Field(min_length=1, max_length=32)


class RunIn(BaseModel):
    language: str
    code: str = Field(min_length=1, max_length=100_000)
    custom_input: str | None = None

    @field_validator("language")
    @classmethod
    def _lang(cls, v: str) -> str:
        if v not in LANGUAGES:
            raise ValueError(f"language must be one of {LANGUAGES}")
        return v


class SubmitIn(RunIn):
    exam_id: int | None = None


class DraftIn(BaseModel):
    language: str = "python"
    code: str = ""
    exam_id: int | None = None


class OverrideIn(BaseModel):
    override_score: float | None = Field(default=None, ge=0, le=100)


class SettingIn(BaseModel):
    value: str
