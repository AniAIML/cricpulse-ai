from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field, field_validator


def _validate_email_str(v: str) -> str:
    val = v.strip().lower()
    if "@" not in val or "." not in val.split("@")[-1]:
        raise ValueError("Enter a valid email address.")
    return val


class RegisterRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    username: str = Field(min_length=3, max_length=40)
    full_name: str = Field(default="", max_length=120)
    password: str = Field(min_length=6, max_length=100)

    _check_email = field_validator("email")(_validate_email_str)


class LoginRequest(BaseModel):
    email_or_username: str
    password: str


class ForgotPasswordRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)

    _check_email = field_validator("email")(_validate_email_str)


class PreferencesUpdateRequest(BaseModel):
    preferred_language: str = Field(default="en", pattern="^(en|hi|bn)$")
    theme: str = Field(default="dark", pattern="^(dark|light|system)$")
    favorite_team_ids: list[str] = Field(default_factory=list)
    favorite_player_ids: list[str] = Field(default_factory=list)
    favorite_tournament_ids: list[str] = Field(default_factory=list)
    notify_match_start: bool = True
    notify_toss: bool = True
    notify_wickets: bool = True
    notify_milestones: bool = True
    notify_innings_break: bool = True
    notify_result: bool = True


class PlayerCompareRequest(BaseModel):
    player_a_id: str
    player_b_id: str
    format: str = "T20I"


class TeamCompareRequest(BaseModel):
    team_a_id: str
    team_b_id: str


class DlsCalcRequest(BaseModel):
    team1_score: int = Field(ge=0, le=999)
    team1_resources_used_pct: float = Field(default=100.0, gt=0.0, le=100.0)
    team2_overs_available: float = Field(gt=0.0, le=50.0)
    team2_wickets_lost: int = Field(default=0, ge=0, le=9)
    max_overs: int = Field(default=20, ge=5, le=50)


class AiChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=800)
    language: str = Field(default="en", pattern="^(en|hi|bn)$")
    match_id: str | None = None
    conversation_id: str | None = None


class AiMatchAnalysisRequest(BaseModel):
    match_id: str
    language: str = Field(default="en", pattern="^(en|hi|bn)$")


class AdminNewsCreateRequest(BaseModel):
    category: str = Field(min_length=2, max_length=40)
    title_en: str = Field(min_length=5, max_length=200)
    summary_en: str = Field(min_length=10, max_length=800)
    title_hi: str = ""
    summary_hi: str = ""
    title_bn: str = ""
    summary_bn: str = ""
    tags: list[str] = Field(default_factory=list)
    is_trending: bool = False


class RoleUpdateRequest(BaseModel):
    role: str = Field(pattern="^(USER|ADMIN)$")


class SubscriptionUpdateRequest(BaseModel):
    tier: str = Field(pattern="^(FREE|PRO|ELITE)$")


class ApiEnvelope(BaseModel):
    status: str = "ok"
    data: Any
