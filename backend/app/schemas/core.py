from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field


class SignupRequest(BaseModel):
    email: str
    password: str
    role: str = "user"


class LoginRequest(BaseModel):
    email: str
    password: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    role: str


class UserOut(BaseModel):
    id: int
    email: str
    role: str

    class Config:
        from_attributes = True


class UserProfileUpsert(BaseModel):
    display_name: str | None = None
    age: int | None = None
    gender: str | None = None
    country_code: str | None = None
    profession: str | None = None
    goals_json: dict[str, Any] = Field(default_factory=dict)
    personality_traits_json: dict[str, Any] = Field(default_factory=dict)
    language: str = "en"
    timezone: str = "Europe/London"


class UserProfileOut(BaseModel):
    user_id: int
    display_name: str | None
    age: int | None
    gender: str | None
    country_code: str | None
    profession: str | None
    goals_json: dict[str, Any]
    personality_traits_json: dict[str, Any]
    language: str
    timezone: str
    onboarding_complete: bool

    class Config:
        from_attributes = True


class CategoryCreate(BaseModel):
    name: str
    description: str = ""


class CategoryOut(BaseModel):
    id: int
    name: str
    description: str

    class Config:
        from_attributes = True


class ScenarioOptionIn(BaseModel):
    option_label: str
    option_text: str
    is_correct: bool = False
    rubric_vector_json: dict[str, float] = Field(default_factory=dict)


class ScenarioCreate(BaseModel):
    category_id: int
    title: str
    scenario_text: str
    difficulty: int = 3
    culture_tags_json: list[str] = Field(default_factory=list)
    profession_tags_json: list[str] = Field(default_factory=list)
    options: list[ScenarioOptionIn]


class ScenarioOptionOut(BaseModel):
    id: int
    option_label: str
    option_text: str

    class Config:
        from_attributes = True


class ScenarioOut(BaseModel):
    id: int
    title: str
    scenario_text: str
    difficulty: int
    category: str
    options: list[ScenarioOptionOut]


class DailySessionOut(BaseModel):
    session_id: int
    session_date: date
    completed_count: int
    completion_status: str
    scenarios: list[ScenarioOut]


class SessionStartRequest(BaseModel):
    session_date: date | None = None


class ResponseSubmit(BaseModel):
    scenario_id: int
    selected_option_id: int | None = None
    free_text_response: str | None = None
    confidence: int = 3
    response_time_ms: int = 0


class ResponseFeedbackOut(BaseModel):
    response_id: int
    explanation: str
    trait_deltas: dict[str, float]
    updated_scores: dict[str, float]


class TraitScoreOut(BaseModel):
    trait_name: str
    score_value: float
    uncertainty: float


class ProgressOut(BaseModel):
    streak_days: int
    completion_rate_7d: float
    total_sessions: int
    trait_scores: list[TraitScoreOut]


class AchievementOut(BaseModel):
    code: str
    name: str
    description: str
    points: int
    unlocked_at: datetime


class LeaderboardEntryOut(BaseModel):
    rank: int
    user_id: int
    display_name: str
    score: float


class AdminAnalyticsOut(BaseModel):
    total_users: int
    total_scenarios: int
    completed_sessions_7d: int
    pending_review: int
