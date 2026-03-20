from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_admin
from app.db.session import get_db
from app.models.progress import AdminLog, DailySession, ResponseEvaluation
from app.models.scenario import Category, Scenario, ScenarioOption
from app.models.user import User, UserProfile
from app.schemas.core import AdminAnalyticsOut, CategoryCreate, CategoryOut, ScenarioCreate


router = APIRouter()


async def _log(
    db: AsyncSession,
    admin_user_id: int,
    action: str,
    entity_type: str | None = None,
    entity_id: int | None = None,
    details_json: dict | None = None,
) -> None:
    db.add(
        AdminLog(
            admin_user_id=admin_user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details_json=details_json or {},
        )
    )


@router.get("/health")
async def admin_health(db: AsyncSession = Depends(get_db), admin_user: User = Depends(require_admin)):
    scenario_count = (await db.execute(select(func.count(Scenario.id)))).scalar_one()
    review_count = (
        await db.execute(select(func.count(ResponseEvaluation.id)).where(ResponseEvaluation.review_needed.is_(True)))
    ).scalar_one()
    active_sessions = (
        await db.execute(select(func.count(DailySession.id)).where(DailySession.completion_status == "in_progress"))
    ).scalar_one()

    return {
        "scenario_count": scenario_count,
        "moderation_review_queue": review_count,
        "active_sessions": active_sessions,
    }


@router.get("/categories", response_model=list[CategoryOut])
async def list_categories(db: AsyncSession = Depends(get_db), admin_user: User = Depends(require_admin)):
    return (await db.execute(select(Category).order_by(Category.name))).scalars().all()


@router.post("/categories", response_model=CategoryOut)
async def create_category(
    payload: CategoryCreate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    existing = (await db.execute(select(Category).where(Category.name == payload.name))).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail="Category already exists")

    category = Category(name=payload.name, description=payload.description)
    db.add(category)
    await db.flush()

    await _log(db, admin_user.id, "create_category", "category", category.id, {"name": category.name})
    await db.commit()
    await db.refresh(category)
    return category


@router.get("/scenarios")
async def list_scenarios(
    category_id: int | None = None,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    stmt = select(Scenario).order_by(Scenario.id.desc()).limit(limit)
    if category_id:
        stmt = stmt.where(Scenario.category_id == category_id)

    scenarios = (await db.execute(stmt)).scalars().all()
    return [
        {
            "id": s.id,
            "title": s.title,
            "difficulty": s.difficulty,
            "category_id": s.category_id,
            "active_flag": s.active_flag,
        }
        for s in scenarios
    ]


@router.post("/scenarios")
async def create_scenario(
    payload: ScenarioCreate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    category = (await db.execute(select(Category).where(Category.id == payload.category_id))).scalar_one_or_none()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    scenario = Scenario(
        category_id=payload.category_id,
        title=payload.title,
        scenario_text=payload.scenario_text,
        difficulty=payload.difficulty,
        culture_tags_json=payload.culture_tags_json,
        profession_tags_json=payload.profession_tags_json,
        source_type="admin",
        quality_score=0.9,
        active_flag=True,
    )
    db.add(scenario)
    await db.flush()

    for option in payload.options:
        db.add(
            ScenarioOption(
                scenario_id=scenario.id,
                option_label=option.option_label,
                option_text=option.option_text,
                is_correct=option.is_correct,
                rubric_vector_json=option.rubric_vector_json,
            )
        )

    await _log(db, admin_user.id, "create_scenario", "scenario", scenario.id, {"title": scenario.title})
    await db.commit()
    return {"scenario_id": scenario.id}


@router.put("/scenarios/{scenario_id}")
async def update_scenario(
    scenario_id: int,
    payload: ScenarioCreate,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    scenario = (await db.execute(select(Scenario).where(Scenario.id == scenario_id))).scalar_one_or_none()
    if not scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")

    scenario.category_id = payload.category_id
    scenario.title = payload.title
    scenario.scenario_text = payload.scenario_text
    scenario.difficulty = payload.difficulty
    scenario.culture_tags_json = payload.culture_tags_json
    scenario.profession_tags_json = payload.profession_tags_json

    existing_options = (await db.execute(select(ScenarioOption).where(ScenarioOption.scenario_id == scenario_id))).scalars().all()
    for option in existing_options:
        await db.delete(option)

    for option in payload.options:
        db.add(
            ScenarioOption(
                scenario_id=scenario.id,
                option_label=option.option_label,
                option_text=option.option_text,
                is_correct=option.is_correct,
                rubric_vector_json=option.rubric_vector_json,
            )
        )

    await _log(db, admin_user.id, "update_scenario", "scenario", scenario.id)
    await db.commit()
    return {"updated": True}


@router.post("/scenarios/bulk-upload")
async def bulk_upload_scenarios(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    content = (await file.read()).decode("utf-8", errors="ignore")
    line_count = len([line for line in content.splitlines() if line.strip()])

    await _log(
        db,
        admin_user.id,
        "bulk_upload_scenarios",
        "upload",
        None,
        {"filename": file.filename, "line_count": line_count},
    )
    await db.commit()

    return {"status": "processed", "filename": file.filename, "rows_seen": line_count}


@router.get("/analytics/overview", response_model=AdminAnalyticsOut)
async def analytics_overview(db: AsyncSession = Depends(get_db), admin_user: User = Depends(require_admin)):
    total_users = (await db.execute(select(func.count(User.id)))).scalar_one()
    total_scenarios = (await db.execute(select(func.count(Scenario.id)))).scalar_one()

    since = datetime.utcnow().date() - timedelta(days=7)
    completed_7d = (
        await db.execute(
            select(func.count(DailySession.id)).where(
                DailySession.session_date >= since,
                DailySession.completion_status == "completed",
            )
        )
    ).scalar_one()

    pending_review = (
        await db.execute(select(func.count(ResponseEvaluation.id)).where(ResponseEvaluation.review_needed.is_(True)))
    ).scalar_one()

    return AdminAnalyticsOut(
        total_users=total_users,
        total_scenarios=total_scenarios,
        completed_sessions_7d=completed_7d,
        pending_review=pending_review,
    )


@router.get("/analytics/users")
async def analytics_users(db: AsyncSession = Depends(get_db), admin_user: User = Depends(require_admin)):
    rows = (
        await db.execute(
            select(User, UserProfile)
            .join(UserProfile, UserProfile.user_id == User.id, isouter=True)
            .order_by(User.id.desc())
            .limit(200)
        )
    ).all()

    return [
        {
            "user_id": user.id,
            "email": user.email,
            "role": user.role,
            "country": profile.country_code if profile else None,
            "profession": profile.profession if profile else None,
            "onboarding_complete": profile.onboarding_complete if profile else False,
        }
        for user, profile in rows
    ]


@router.get("/users")
async def list_users(db: AsyncSession = Depends(get_db), admin_user: User = Depends(require_admin)):
    users = (await db.execute(select(User).order_by(User.id.desc()).limit(200))).scalars().all()
    return [{"id": u.id, "email": u.email, "role": u.role, "status": u.status} for u in users]
