from datetime import date
import hashlib

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.progress import DailySession
from app.models.scenario import Scenario, ScenarioOption


async def get_or_create_daily_session(db: AsyncSession, user_id: int) -> DailySession:
    today = date.today()
    stmt = select(DailySession).where(DailySession.user_id == user_id, DailySession.session_date == today)
    session = (await db.execute(stmt)).scalar_one_or_none()
    if session:
        return session

    session = DailySession(user_id=user_id, session_date=today, assigned_scenarios_json=[])
    db.add(session)
    await db.flush()
    return session


async def build_daily_scenarios(db: AsyncSession, target_difficulty: int, profession: str | None, country: str | None) -> list[Scenario]:
    stmt = (
        select(Scenario)
        .options(selectinload(Scenario.options), selectinload(Scenario.category))
        .where(Scenario.active_flag.is_(True))
        .order_by(func.abs(Scenario.difficulty - target_difficulty), Scenario.id)
        .limit(60)
    )
    items = (await db.execute(stmt)).scalars().all()

    filtered = []
    for s in items:
        prof_ok = (not profession) or (not s.profession_tags_json) or (profession in s.profession_tags_json)
        country_ok = (not country) or (not s.culture_tags_json) or (country in s.culture_tags_json)
        if prof_ok and country_ok:
            filtered.append(s)
        if len(filtered) == 10:
            break

    if len(filtered) < 10:
        filtered = items[:10]
    return filtered


def _stable_sort_key(seed: str, option_id: int) -> str:
    return hashlib.sha256(f"{seed}:{option_id}".encode("utf-8")).hexdigest()


def _age_style(age: int | None) -> str:
    if not age:
        return ""
    if age <= 25:
        return "Keep your response direct and confidence-building."
    if age >= 45:
        return "Anchor your response in clarity, calm, and long-term trust."
    return "Balance assertiveness with collaborative language."


def _personality_style(personality: dict) -> str:
    intro = float(personality.get("introversion", 0) or 0)
    neuro = float(personality.get("neuroticism", 0) or 0)
    if intro > 0.6:
        return "Use low-drama, clear wording that sets boundaries without confrontation."
    if neuro > 0.6:
        return "Pause first, then choose the option that reduces emotional escalation."
    return "Choose the option that is calm, specific, and action-oriented."


def personalize_options(
    options: list[ScenarioOption],
    user_id: int,
    scenario_id: int,
    age: int | None,
    profession: str | None,
    country_code: str | None,
    focus_trait: str,
    personality_traits: dict,
) -> list[dict]:
    profession_hint = f"Context for your {profession} role." if profession else "Context for your daily decisions."
    region_hint = f"Consider social norms in {country_code}." if country_code else "Consider local context."
    age_hint = _age_style(age)
    personality_hint = _personality_style(personality_traits)

    seed = f"{date.today().isoformat()}:{user_id}:{scenario_id}:{focus_trait}"
    ordered = sorted(options, key=lambda opt: _stable_sort_key(seed, opt.id))

    rewritten = []
    for idx, opt in enumerate(ordered):
        coaching_suffix = ""
        if idx == 0:
            coaching_suffix = f" {profession_hint}"
        elif idx == 1:
            coaching_suffix = f" {region_hint}"
        elif idx == 2:
            coaching_suffix = f" {age_hint}"
        else:
            coaching_suffix = f" {personality_hint}"

        rewritten.append(
            {
                "id": opt.id,
                "option_label": chr(ord("A") + idx),
                "option_text": f"{opt.option_text} {coaching_suffix}".strip(),
            }
        )

    return rewritten
