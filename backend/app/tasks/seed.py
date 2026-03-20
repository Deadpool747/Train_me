from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models.progress import Achievement
from app.models.scenario import Category, Scenario, ScenarioExplanation, ScenarioOption
from app.models.user import User, UserProfile


SEED_CATEGORIES = [
    ("workplace_conflicts", "Handling interpersonal conflict at work"),
    ("leadership", "Leading teams and difficult decisions"),
    ("emotional_regulation", "Managing emotions under pressure"),
    ("social_interactions", "Everyday social dynamics and boundaries"),
    ("financial_decisions", "Practical money decisions under uncertainty"),
    ("crisis_handling", "Calm and structured action during critical situations"),
    ("relationships", "Healthy relationship communication"),
    ("ethical_dilemmas", "Balancing values, rules, and consequences"),
]


ACHIEVEMENTS = [
    ("first_answer", "First Step", "Submit your first scenario response", 10),
    ("session_starter", "Daily Finisher", "Complete one daily session", 30),
    ("consistency_3", "Consistency Builder", "Complete three sessions", 60),
]


BASE_TRAITS = {
    "emotional_intelligence": 0.8,
    "decision_making": 0.7,
    "leadership": 0.6,
    "risk_tolerance": 0.4,
    "communication": 0.9,
    "resilience": 0.7,
}


TEMPLATES = [
    "A colleague challenges your approach in front of the team, and tension is rising.",
    "You receive conflicting priorities from two stakeholders with equal seniority.",
    "An urgent issue appears late in the day and people are starting to panic.",
    "Someone close to you interprets your feedback as criticism and withdraws.",
    "A decision must be made quickly, but available information is incomplete.",
    "A teammate repeatedly misses commitments and trust is slipping.",
    "You notice a process shortcut that could help now but may create future risk.",
    "A high-pressure meeting becomes emotionally charged and unproductive.",
]


async def seed_scenarios(db: AsyncSession) -> None:
    existing = (await db.execute(select(Category.id))).first()
    if existing:
        return

    categories: dict[str, Category] = {}
    for name, description in SEED_CATEGORIES:
        category = Category(name=name, description=description)
        db.add(category)
        await db.flush()
        categories[name] = category

    difficulty = 1
    for category_name, _ in SEED_CATEGORIES:
        for idx, template in enumerate(TEMPLATES, start=1):
            title = f"{category_name.replace('_', ' ').title()} Scenario {idx}"
            scenario = Scenario(
                category_id=categories[category_name].id,
                title=title,
                scenario_text=template,
                difficulty=difficulty,
                source_type="seed",
                quality_score=0.92,
                created_at=datetime.utcnow(),
            )
            db.add(scenario)
            await db.flush()

            options = [
                (
                    "A",
                    "React quickly and blame others to regain control.",
                    False,
                    {
                        "communication": -1.0,
                        "emotional_intelligence": -0.8,
                    },
                ),
                (
                    "B",
                    "Pause, clarify goals, and align stakeholders on a practical next step.",
                    True,
                    BASE_TRAITS,
                ),
                (
                    "C",
                    "Avoid the issue and hope the tension resolves itself.",
                    False,
                    {"decision_making": -0.7, "resilience": -0.5},
                ),
                (
                    "D",
                    "Escalate immediately without gathering context.",
                    False,
                    {"leadership": -0.4, "risk_tolerance": 0.2},
                ),
            ]

            correct_option_id = None
            for label, text, is_correct, rubric in options:
                option = ScenarioOption(
                    scenario_id=scenario.id,
                    option_label=label,
                    option_text=text,
                    is_correct=is_correct,
                    rubric_vector_json=rubric,
                )
                db.add(option)
                await db.flush()
                if is_correct:
                    correct_option_id = option.id

            db.add(
                ScenarioExplanation(
                    scenario_id=scenario.id,
                    option_id=correct_option_id,
                    explanation_text=(
                        "Effective responses combine emotional regulation, clear communication, "
                        "and collaborative problem solving under pressure."
                    ),
                    framework_refs_json=["CBT", "DBT", "Behavioral Coaching"],
                )
            )

            difficulty += 1
            if difficulty > 5:
                difficulty = 1

    for code, name, description, points in ACHIEVEMENTS:
        db.add(Achievement(code=code, name=name, description=description, points=points))

    # Developer convenience accounts.
    admin = User(email="admin@trainme.local", password_hash=hash_password("Admin123!"), role="admin")
    user = User(email="user@trainme.local", password_hash=hash_password("User123!"), role="user")
    db.add(admin)
    db.add(user)
    await db.flush()

    db.add(UserProfile(user_id=admin.id, display_name="Admin", onboarding_complete=True, country_code="GB"))
    db.add(UserProfile(user_id=user.id, display_name="Demo User", onboarding_complete=True, country_code="GB"))

    await db.commit()
