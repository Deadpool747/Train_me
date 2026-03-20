from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import asc, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.progress import Achievement, DailySession, LeaderboardEntry, TraitScore, UserAchievement
from app.models.user import User, UserProfile
from app.schemas.core import AchievementOut, LeaderboardEntryOut, ProgressOut, TraitScoreOut


router = APIRouter()


@router.get("/me", response_model=ProgressOut)
async def get_progress(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    trait_rows = (await db.execute(select(TraitScore).where(TraitScore.user_id == current_user.id))).scalars().all()

    all_sessions = (await db.execute(select(DailySession).where(DailySession.user_id == current_user.id))).scalars().all()

    since = date.today() - timedelta(days=6)
    recent_sessions = [s for s in all_sessions if s.session_date >= since]

    completion_rate = 0.0
    if recent_sessions:
        completion_rate = sum(min(1.0, s.completed_count / 10.0) for s in recent_sessions) / len(recent_sessions)

    streak = 0
    day_cursor = date.today()
    session_map = {s.session_date: s for s in all_sessions}
    while True:
        current = session_map.get(day_cursor)
        if current and current.completed_count >= 10:
            streak += 1
            day_cursor = day_cursor - timedelta(days=1)
            continue
        break

    return ProgressOut(
        streak_days=streak,
        completion_rate_7d=round(completion_rate * 100, 1),
        total_sessions=len(all_sessions),
        trait_scores=[
            TraitScoreOut(trait_name=t.trait_name, score_value=t.score_value, uncertainty=t.uncertainty) for t in trait_rows
        ],
    )


@router.get("/behavioral-scores/me", response_model=dict)
async def get_behavior_scores(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    traits = (await db.execute(select(TraitScore).where(TraitScore.user_id == current_user.id).order_by(asc(TraitScore.trait_name)))).scalars().all()
    avg = round(sum(t.score_value for t in traits) / len(traits), 2) if traits else 50.0
    return {
        "average_score": avg,
        "traits": [{"trait": t.trait_name, "score": round(t.score_value, 2)} for t in traits],
    }


@router.get("/achievements/me", response_model=list[AchievementOut])
async def get_achievements(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    rows = (
        await db.execute(
            select(UserAchievement, Achievement)
            .join(Achievement, Achievement.id == UserAchievement.achievement_id)
            .where(UserAchievement.user_id == current_user.id)
            .order_by(desc(UserAchievement.unlocked_at))
        )
    ).all()

    return [
        AchievementOut(
            code=ach.code,
            name=ach.name,
            description=ach.description,
            points=ach.points,
            unlocked_at=ua.unlocked_at,
        )
        for ua, ach in rows
    ]


@router.get("/leaderboard", response_model=list[LeaderboardEntryOut])
async def get_leaderboard(
    period: str = "all_time",
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        await db.execute(
            select(LeaderboardEntry, UserProfile)
            .join(UserProfile, UserProfile.user_id == LeaderboardEntry.user_id, isouter=True)
            .where(LeaderboardEntry.period_key == period)
            .order_by(asc(LeaderboardEntry.rank))
            .limit(limit)
        )
    ).all()

    output = []
    for entry, profile in rows:
        display_name = profile.display_name if profile and profile.display_name else f"User {entry.user_id}"
        output.append(
            LeaderboardEntryOut(
                rank=entry.rank or 0,
                user_id=entry.user_id,
                display_name=display_name,
                score=round(entry.score, 2),
            )
        )
    return output


@router.get("/dashboard/me", response_model=dict)
async def get_dashboard_summary(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    progress = await get_progress(db=db, current_user=current_user)
    achievements = await get_achievements(db=db, current_user=current_user)

    return {
        "streak_days": progress.streak_days,
        "completion_rate_7d": progress.completion_rate_7d,
        "total_sessions": progress.total_sessions,
        "traits_tracked": len(progress.trait_scores),
        "achievement_count": len(achievements),
    }
