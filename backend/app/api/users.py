from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.progress import DailySession, ResponseEvaluation, UserResponse
from app.models.user import User, UserProfile
from app.schemas.core import UserOut, UserProfileOut, UserProfileUpsert


router = APIRouter()


@router.get("/me", response_model=UserOut)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.get("/me/profile", response_model=UserProfileOut)
async def get_my_profile(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    profile = (await db.execute(select(UserProfile).where(UserProfile.user_id == current_user.id))).scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="User profile not found")
    return profile


@router.put("/me/profile", response_model=UserProfileOut)
async def upsert_my_profile(
    payload: UserProfileUpsert,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    profile = (await db.execute(select(UserProfile).where(UserProfile.user_id == current_user.id))).scalar_one_or_none()
    if not profile:
        profile = UserProfile(user_id=current_user.id)
        db.add(profile)

    previous_snapshot = {
        "age": profile.age,
        "gender": profile.gender,
        "country_code": profile.country_code,
        "profession": profile.profession,
        "goals_json": profile.goals_json or {},
        "personality_traits_json": profile.personality_traits_json or {},
    }

    for key, value in payload.model_dump().items():
        setattr(profile, key, value)

    profile.onboarding_complete = True
    current_user.last_active_at = datetime.utcnow()

    new_snapshot = {
        "age": profile.age,
        "gender": profile.gender,
        "country_code": profile.country_code,
        "profession": profile.profession,
        "goals_json": profile.goals_json or {},
        "personality_traits_json": profile.personality_traits_json or {},
    }

    profile_changed = previous_snapshot != new_snapshot
    if profile_changed:
        today_session = (
            await db.execute(
                select(DailySession).where(
                    DailySession.user_id == current_user.id,
                    DailySession.session_date == date.today(),
                )
            )
        ).scalar_one_or_none()
        if today_session:
            response_ids = (
                await db.execute(select(UserResponse.id).where(UserResponse.session_id == today_session.id))
            ).scalars().all()
            if response_ids:
                await db.execute(delete(ResponseEvaluation).where(ResponseEvaluation.response_id.in_(response_ids)))
            await db.execute(delete(UserResponse).where(UserResponse.session_id == today_session.id))
            today_session.assigned_scenarios_json = []
            today_session.completed_count = 0
            today_session.completion_status = "in_progress"
            today_session.engagement_score = 0.0

    await db.commit()
    await db.refresh(profile)
    return profile
