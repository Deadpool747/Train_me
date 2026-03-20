from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.progress import TraitScore
from app.models.scenario import Scenario
from app.models.user import User, UserProfile
from app.schemas.core import DailySessionOut, ScenarioOut
from app.services.llm import generate_scenario_mcq
from app.services.personalization import select_difficulty, weighted_gap_traits
from app.services.scenario_service import build_daily_scenarios, get_or_create_daily_session


router = APIRouter()


def _virtual_option_id(scenario_id: int, idx: int) -> int:
    return 100000000 + (scenario_id * 10) + idx


def _normalize_trait_vector(raw: dict) -> dict[str, float]:
    def clamp(v: int | float) -> float:
        x = float(v)
        return max(-2.0, min(2.0, x))

    return {
        "emotional_intelligence": clamp(raw.get("emotional_intelligence", 0)),
        "decision_making": clamp(raw.get("decision_making", 0)),
        "communication": clamp(raw.get("communication", 0)),
        "leadership": clamp(raw.get("leadership", 0)),
        "risk_tolerance": clamp(raw.get("risk_awareness", 0)),
        "resilience": clamp(raw.get("self_control", 0)),
    }


async def _build_generated_pack(
    scenario: Scenario,
    profile: UserProfile,
    focus_trait: str,
) -> dict:
    profession = (profile.profession or "").strip()
    country_code = (profile.country_code or "").strip()

    def with_profile_context(text: str) -> str:
        cleaned = (text or "").strip()
        if not cleaned:
            cleaned = scenario.scenario_text

        context_bits = []
        if profession:
            context_bits.append(f"you are working as a {profession}")
        if country_code:
            context_bits.append(f"in {country_code}")

        if not context_bits:
            return cleaned

        lower = cleaned.lower()
        profession_in_text = profession.lower() in lower if profession else True
        country_in_text = country_code.lower() in lower if country_code else True
        if profession_in_text and country_in_text:
            return cleaned

        profile_line = f"For context, {', '.join(context_bits)}."
        return f"{profile_line} {cleaned}"

    goals = profile.goals_json or {}
    primary_goal = goals.get("primary_goal") if isinstance(goals, dict) else None
    experience_level = goals.get("experience_level") if isinstance(goals, dict) else None
    goal = primary_goal or (",".join(goals.keys()) if isinstance(goals, dict) else "better decision making")

    personality = profile.personality_traits_json or {}
    stress_level = personality.get("stress_level") if isinstance(personality, dict) else None

    llm_payload = await generate_scenario_mcq(
        age=profile.age,
        gender=profile.gender,
        country=profile.country_code,
        profession=profile.profession,
        goal=goal,
        experience_level=experience_level,
        stress_level=stress_level,
        category=scenario.category.name if scenario.category else "workplace",
        difficulty=scenario.difficulty,
        context_hint=scenario.scenario_text,
    )

    if llm_payload and isinstance(llm_payload.get("options"), list) and len(llm_payload.get("options")) == 4:
        scenario_text = with_profile_context(str(llm_payload.get("scenario", scenario.scenario_text)).strip())
        generated_category = str(llm_payload.get("category", scenario.category.name if scenario.category else "workplace")).strip()
        generated_title = str(llm_payload.get("title", "")).strip()
        if not generated_title:
            persona = profession.title() if profession else "Learner"
            generated_title = f"{generated_category.title()} Practice - {persona}"

        options = []
        for idx, opt in enumerate(llm_payload["options"]):
            options.append(
                {
                    "id": _virtual_option_id(scenario.id, idx),
                    "option_label": opt.get("id", chr(ord("A") + idx)),
                    "option_text": str(opt.get("text", "")).strip(),
                    "rubric": _normalize_trait_vector(opt.get("traits", {})),
                    "reasoning": str(opt.get("reasoning", "")).strip(),
                    "is_best": bool(opt.get("is_best", False)),
                }
            )

        correct = str(llm_payload.get("correct_option", "")).strip().upper()
        if correct:
            for opt in options:
                opt["is_best"] = opt["option_label"].upper() == correct

        return {
            "scenario_id": scenario.id,
            "title": generated_title,
            "scenario_text": scenario_text,
            "category": generated_category,
            "difficulty": str(llm_payload.get("difficulty", "medium")),
            "llm_generated": True,
            "options": options,
            "best_option": str(llm_payload.get("correct_option", "")),
            "best_explanation": str(llm_payload.get("explanation", "")),
            "focus_trait": focus_trait,
        }

    fallback_options = []
    for idx, opt in enumerate(scenario.options[:4]):
        fallback_options.append(
            {
                "id": opt.id,
                "option_label": opt.option_label,
                "option_text": opt.option_text,
                "rubric": opt.rubric_vector_json or {},
                "reasoning": "Fallback option",
                "is_best": False,
            }
        )

    return {
        "scenario_id": scenario.id,
        "title": scenario.title,
        "scenario_text": scenario.scenario_text,
        "category": scenario.category.name if scenario.category else "workplace",
        "difficulty": "medium",
        "llm_generated": False,
        "options": fallback_options,
        "best_option": "",
        "best_explanation": "",
        "focus_trait": focus_trait,
    }


def _daily_out_from_pack(session_id: int, session_date, completed_count: int, status: str, packs: list[dict]) -> DailySessionOut:
    return DailySessionOut(
        session_id=session_id,
        session_date=session_date,
        completed_count=completed_count,
        completion_status=status,
        scenarios=[
            ScenarioOut(
                id=item["scenario_id"],
                title=item["title"],
                scenario_text=item["scenario_text"],
                difficulty=3 if item.get("difficulty") == "medium" else (2 if item.get("difficulty") == "easy" else 4),
                category=item["category"],
                options=[
                    {
                        "id": opt["id"],
                        "option_label": opt["option_label"],
                        "option_text": opt["option_text"],
                    }
                    for opt in item["options"]
                ],
            )
            for item in packs
        ],
    )


@router.get("/daily", response_model=DailySessionOut)
async def get_daily_scenarios(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    profile = (await db.execute(select(UserProfile).where(UserProfile.user_id == current_user.id))).scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    trait_rows = (await db.execute(select(TraitScore).where(TraitScore.user_id == current_user.id))).scalars().all()
    trait_map = {t.trait_name: t.score_value for t in trait_rows}
    avg_score = sum(trait_map.values()) / len(trait_map) if trait_map else 50.0

    difficulty = select_difficulty(avg_score)
    focus_traits = weighted_gap_traits(trait_map, profile.goals_json or {})
    focus_trait = focus_traits[0] if focus_traits else "communication"

    session = await get_or_create_daily_session(db, current_user.id)

    if session.assigned_scenarios_json and isinstance(session.assigned_scenarios_json, list):
        first = session.assigned_scenarios_json[0] if session.assigned_scenarios_json else None
        if isinstance(first, dict) and first.get("scenario_id"):
            return _daily_out_from_pack(
                session_id=session.id,
                session_date=session.session_date,
                completed_count=session.completed_count,
                status=session.completion_status,
                packs=session.assigned_scenarios_json,
            )

    scenarios = await build_daily_scenarios(db, difficulty, profile.profession, profile.country_code)

    packs = []
    for scenario in scenarios:
        packs.append(await _build_generated_pack(scenario, profile, focus_trait))

    session.assigned_scenarios_json = packs
    await db.commit()

    return _daily_out_from_pack(
        session_id=session.id,
        session_date=session.session_date,
        completed_count=session.completed_count,
        status=session.completion_status,
        packs=packs,
    )


@router.get("/{scenario_id}", response_model=ScenarioOut)
async def get_scenario(scenario_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    scenario = (
        await db.execute(
            select(Scenario)
            .options(selectinload(Scenario.options), selectinload(Scenario.category))
            .where(Scenario.id == scenario_id)
        )
    ).scalar_one_or_none()
    if not scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")

    return ScenarioOut(
        id=scenario.id,
        title=scenario.title,
        scenario_text=scenario.scenario_text,
        difficulty=scenario.difficulty,
        category=scenario.category.name if scenario.category else "workplace",
        options=[
            {
                "id": o.id,
                "option_label": o.option_label,
                "option_text": o.option_text,
            }
            for o in scenario.options
        ],
    )
