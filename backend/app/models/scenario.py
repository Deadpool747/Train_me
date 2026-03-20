from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    description: Mapped[str] = mapped_column(Text, default="")

    scenarios: Mapped[list["Scenario"]] = relationship(back_populates="category")


class Scenario(Base):
    __tablename__ = "scenario_bank"

    id: Mapped[int] = mapped_column(primary_key=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), index=True)
    title: Mapped[str] = mapped_column(String(255))
    scenario_text: Mapped[str] = mapped_column(Text)
    difficulty: Mapped[int] = mapped_column(Integer, default=1, index=True)
    culture_tags_json: Mapped[list] = mapped_column(JSON, default=list)
    profession_tags_json: Mapped[list] = mapped_column(JSON, default=list)
    age_band_tags_json: Mapped[list] = mapped_column(JSON, default=list)
    source_type: Mapped[str] = mapped_column(String(32), default="human")
    quality_score: Mapped[float] = mapped_column(Float, default=0.8)
    active_flag: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    category: Mapped[Category] = relationship(back_populates="scenarios")
    options: Mapped[list["ScenarioOption"]] = relationship(back_populates="scenario")
    explanations: Mapped[list["ScenarioExplanation"]] = relationship(back_populates="scenario")


class ScenarioOption(Base):
    __tablename__ = "scenario_options"

    id: Mapped[int] = mapped_column(primary_key=True)
    scenario_id: Mapped[int] = mapped_column(ForeignKey("scenario_bank.id", ondelete="CASCADE"), index=True)
    option_label: Mapped[str] = mapped_column(String(4))
    option_text: Mapped[str] = mapped_column(Text)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False)
    rubric_vector_json: Mapped[dict] = mapped_column(JSON, default=dict)

    scenario: Mapped[Scenario] = relationship(back_populates="options")


class ScenarioExplanation(Base):
    __tablename__ = "scenario_explanations"

    id: Mapped[int] = mapped_column(primary_key=True)
    scenario_id: Mapped[int] = mapped_column(ForeignKey("scenario_bank.id", ondelete="CASCADE"), index=True)
    option_id: Mapped[int | None] = mapped_column(ForeignKey("scenario_options.id"), nullable=True)
    explanation_text: Mapped[str] = mapped_column(Text)
    framework_refs_json: Mapped[list] = mapped_column(JSON, default=list)
    safety_review_status: Mapped[str] = mapped_column(String(32), default="approved")

    scenario: Mapped[Scenario] = relationship(back_populates="explanations")
