from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.progress import (
    Achievement,
    DailySession,
    LeaderboardEntry,
    ResponseEvaluation,
    TraitScore,
    TraitScoreHistory,
    UserAchievement,
    UserResponse,
)
from app.models.scenario import Scenario, ScenarioOption
from app.models.user import User
from app.schemas.core import ResponseFeedbackOut, ResponseSubmit, SessionStartRequest
from app.services.evaluation import evaluate_response
from app.services.moderation import moderation_flags
from app.services.scoring import bayesian_like_update, with_recency


router = APIRouter()
TRAITS = ["emotional_intelligence", "decision_making", "leadership", "risk_tolerance", "communication", "resilience"]


async def _recompute_leaderboard(db: AsyncSession, period_key: str = "all_time") -> None:
    totals = (
        await db.execute(
            select(UserResponse.user_id, func.count(UserResponse.id).label("answers"))
            .group_by(UserResponse.user_id)
            .order_by(desc("answers"))
        )
    ).all()

    for idx, row in enumerate(totals, start=1):
        entry = (
            await db.execute(
                select(LeaderboardEntry).where(
                    LeaderboardEntry.period_key == period_key,
                    LeaderboardEntry.user_id == row.user_id,
                )
            )
        ).scalar_one_or_none()
        if not entry:
            entry = LeaderboardEntry(period_key=period_key, user_id=row.user_id)
            db.add(entry)
        entry.score = float(row.answers)
        entry.rank = idx
        entry.updated_at = datetime.utcnow()


async def _unlock_achievements(db: AsyncSession, user_id: int) -> None:
    total_answers = (await db.execute(select(func.count(UserResponse.id)).where(UserResponse.user_id == user_id))).scalar_one() or 0
    completed_sessions = (
        await db.execute(
            select(func.count(DailySession.id)).where(
                DailySession.user_id == user_id, DailySession.completion_status == "completed"
            )
        )
    ).scalar_one() or 0

    available = (await db.execute(select(Achievement))).scalars().all()
    existing_ids = {
        row.achievement_id
        for row in (await db.execute(select(UserAchievement).where(UserAchievement.user_id == user_id))).scalars().all()
    }

    for ach in available:
        should_unlock = False
        if ach.code == "first_answer" and total_answers >= 1:
            should_unlock = True
        elif ach.code == "session_starter" and completed_sessions >= 1:
            should_unlock = True
        elif ach.code == "consistency_3" and completed_sessions >= 3:
            should_unlock = True

        if should_unlock and ach.id not in existing_ids:
            db.add(UserAchievement(user_id=user_id, achievement_id=ach.id))


@router.post("", response_model=dict)
async def start_session(
    payload: SessionStartRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    target_date = payload.session_date or date.today()
    session = (
        await db.execute(
            select(DailySession).where(DailySession.user_id == current_user.id, DailySession.session_date == target_date)
        )
    ).scalar_one_or_none()
    if not session:
        session = DailySession(user_id=current_user.id, session_date=target_date)
        db.add(session)
        await db.commit()
        await db.refresh(session)

    return {
        "session_id": session.id,
        "session_date": str(session.session_date),
        "completed_count": session.completed_count,
        "completion_status": session.completion_status,
    }


@router.get("/{session_id}", response_model=dict)
async def get_session(session_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    session = (
        await db.execute(select(DailySession).where(DailySession.id == session_id, DailySession.user_id == current_user.id))
    ).scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    responses = (
        await db.execute(select(UserResponse).where(UserResponse.session_id == session.id).order_by(UserResponse.id))
    ).scalars().all()

    return {
        "session_id": session.id,
        "session_date": str(session.session_date),
        "completed_count": session.completed_count,
        "completion_status": session.completion_status,
        "responses": [
            {
                "response_id": r.id,
                "scenario_id": r.scenario_id,
                "selected_option_id": r.selected_option_id,
                "submitted_at": r.submitted_at.isoformat(),
            }
            for r in responses
        ],
    }


def _get_generated_option(session: DailySession, scenario_id: int, option_id: int | None) -> tuple[dict | None, dict | None]:
    payload = session.assigned_scenarios_json
    if not isinstance(payload, list) or not payload:
        return None, None
    if not isinstance(payload[0], dict):
        return None, None

    for scenario_pack in payload:
        if int(scenario_pack.get("scenario_id", -1)) != scenario_id:
            continue
        for opt in scenario_pack.get("options", []):
            if option_id is not None and int(opt.get("id", -1)) == option_id:
                return scenario_pack, opt
    return None, None


@router.post("/{session_id}/answers", response_model=ResponseFeedbackOut)
async def submit_answer(
    session_id: int,
    payload: ResponseSubmit,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = (
        await db.execute(select(DailySession).where(DailySession.id == session_id, DailySession.user_id == current_user.id))
    ).scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    scenario = (
        await db.execute(select(Scenario).options(selectinload(Scenario.category)).where(Scenario.id == payload.scenario_id))
    ).scalar_one_or_none()
    if not scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")

    existing_response = (
        await db.execute(
            select(UserResponse).where(
                UserResponse.session_id == session.id,
                UserResponse.scenario_id == payload.scenario_id,
            )
        )
    ).scalar_one_or_none()
    if existing_response:
        raise HTTPException(status_code=409, detail="Scenario already answered in this session")

    selected_option_text = "No option selected"
    rubric: dict[str, float] = {}
    selected_option_db_id: int | None = None
    scenario_text_for_eval = scenario.scenario_text

    generated_pack, generated_option = _get_generated_option(session, payload.scenario_id, payload.selected_option_id)
    if generated_pack and generated_option:
        selected_option_text = str(generated_option.get("option_text", "No option selected"))
        rubric = generated_option.get("rubric", {}) or {}
        scenario_text_for_eval = str(generated_pack.get("scenario_text", scenario.scenario_text))
    else:
        if payload.selected_option_id:
            option = (
                await db.execute(
                    select(ScenarioOption).where(
                        ScenarioOption.id == payload.selected_option_id,
                        ScenarioOption.scenario_id == payload.scenario_id,
                    )
                )
            ).scalar_one_or_none()
            if option:
                rubric = option.rubric_vector_json or {}
                selected_option_text = option.option_text
                selected_option_db_id = option.id

    response = UserResponse(
        session_id=session.id,
        user_id=current_user.id,
        scenario_id=payload.scenario_id,
        selected_option_id=selected_option_db_id,
        free_text_response=payload.free_text_response,
        confidence=payload.confidence,
        response_time_ms=payload.response_time_ms,
    )
    db.add(response)
    await db.flush()

    # Defensive cleanup for legacy SQLite rows where orphan evaluations may exist.
    await db.execute(delete(ResponseEvaluation).where(ResponseEvaluation.response_id == response.id))

    trait_deltas, explanation, llm_used = await evaluate_response(
        scenario_category=scenario.category.name if scenario.category else "general",
        scenario_text=scenario_text_for_eval,
        option_text=selected_option_text,
        option_rubric=rubric,
        free_text=payload.free_text_response,
    )
    safety = moderation_flags(payload.free_text_response)

    db.add(
        ResponseEvaluation(
            response_id=response.id,
            llm_eval_json={"explanation": explanation, "llm_used": llm_used},
            rule_eval_json={
                "option_rubric": rubric,
                "selected_option_virtual_id": payload.selected_option_id,
                "selected_option_text": selected_option_text,
            },
            final_score_json={"trait_deltas": trait_deltas},
            safety_flags_json=safety,
            review_needed=safety.get("flagged", False),
        )
    )

    existing_scores = (await db.execute(select(TraitScore).where(TraitScore.user_id == current_user.id))).scalars().all()
    score_map = {s.trait_name: s for s in existing_scores}

    updated_scores: dict[str, float] = {}
    for trait in TRAITS:
        delta = float(trait_deltas.get(trait, 0.0))
        current = score_map.get(trait)
        if not current:
            current = TraitScore(user_id=current_user.id, trait_name=trait, score_value=50.0, uncertainty=20.0)
            db.add(current)
            await db.flush()

        observed = max(0.0, min(100.0, current.score_value + (delta * 4)))
        recency_adjusted = with_recency(current.score_value, observed)
        upd = bayesian_like_update(current.score_value, current.uncertainty, recency_adjusted)

        db.add(
            TraitScoreHistory(
                user_id=current_user.id,
                trait_name=trait,
                old_value=current.score_value,
                new_value=upd.new_value,
                delta=upd.new_value - current.score_value,
                source_session_id=session.id,
                created_at=datetime.utcnow(),
            )
        )

        current.score_value = upd.new_value
        current.uncertainty = upd.new_uncertainty
        current.updated_at = datetime.utcnow()
        updated_scores[trait] = round(upd.new_value, 2)

    completed_responses = (
        await db.execute(select(func.count(UserResponse.id)).where(UserResponse.session_id == session.id))
    ).scalar_one() or 0
    session.completed_count = completed_responses
    session.completion_status = "completed" if session.completed_count >= 10 else "in_progress"
    session.engagement_score = min(100.0, session.completed_count * 10.0)

    await _unlock_achievements(db, current_user.id)
    await _recompute_leaderboard(db)

    await db.commit()

    return ResponseFeedbackOut(
        response_id=response.id,
        explanation=explanation,
        trait_deltas={k: float(v) for k, v in trait_deltas.items()},
        updated_scores=updated_scores,
    )


@router.get("/{session_id}/explanations/{scenario_id}", response_model=dict)
async def get_explanation(
    session_id: int,
    scenario_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    response = (
        await db.execute(
            select(UserResponse)
            .where(
                UserResponse.session_id == session_id,
                UserResponse.user_id == current_user.id,
                UserResponse.scenario_id == scenario_id,
            )
            .order_by(desc(UserResponse.id))
        )
    ).scalar_one_or_none()
    if not response:
        raise HTTPException(status_code=404, detail="Response not found")

    evaluation = (
        await db.execute(select(ResponseEvaluation).where(ResponseEvaluation.response_id == response.id))
    ).scalar_one_or_none()
    if not evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")

    selected_virtual = evaluation.rule_eval_json.get("selected_option_virtual_id") if evaluation.rule_eval_json else None
    selected = response.selected_option_id if response.selected_option_id is not None else selected_virtual

    return {
        "session_id": session_id,
        "scenario_id": scenario_id,
        "response_id": response.id,
        "selected_option_id": selected,
        "selected_option_text": (evaluation.rule_eval_json or {}).get("selected_option_text", ""),
        "explanation": evaluation.llm_eval_json.get("explanation", "No explanation available."),
        "llm_used": bool(evaluation.llm_eval_json.get("llm_used", False)),
        "trait_deltas": evaluation.final_score_json.get("trait_deltas", {}),
        "safety_flags": evaluation.safety_flags_json,
    }


@router.post("/{session_id}/complete", response_model=dict)
async def complete_session(
    session_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = (
        await db.execute(select(DailySession).where(DailySession.id == session_id, DailySession.user_id == current_user.id))
    ).scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    session.completion_status = "completed"
    await _unlock_achievements(db, current_user.id)
    await _recompute_leaderboard(db)
    await db.commit()

    return {
        "session_id": session.id,
        "completion_status": session.completion_status,
        "completed_count": session.completed_count,
        "engagement_score": session.engagement_score,
    }
