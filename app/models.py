# app/models.py
from __future__ import annotations

from enum import Enum
from sqlalchemy import (
    Column, String, Text, DateTime, Float, ForeignKey, Integer, Enum as SAEnum
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

# IMPORTANT: Base comes from your app.db
from app.db import Base


# -----------------------------
# Existing core models
# -----------------------------

class JobPost(Base):
    __tablename__ = "job_posts"

    id = Column(String, primary_key=True)  # uid()
    company = Column(String, nullable=True)
    title = Column(String, nullable=True)
    location = Column(String, nullable=True)
    url = Column(String, nullable=True)
    description = Column(Text, nullable=True)
    requirements = Column(Text, nullable=True)
    fetched_at = Column(DateTime, server_default=func.now(), nullable=False)


class Application(Base):
    __tablename__ = "applications"

    id = Column(String, primary_key=True)  # uid()
    user_id = Column(String, nullable=False)
    job_post_id = Column(String, ForeignKey("job_posts.id"), nullable=False)
    status = Column(String, nullable=False, default="prepared")
    score = Column(Float, nullable=True)
    cover_letter_md = Column(Text, nullable=True)
    qa_json = Column(Text, nullable=True)  # store small JSON as text
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    # (Optional) relationship to JobPost if you want to eager load later
    job_post = relationship("JobPost", primaryjoin="Application.job_post_id == JobPost.id")


# -----------------------------
# Micro-missions marketplace
# -----------------------------

class MissionStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class RateType(str, Enum):
    HOURLY = "hourly"
    FIXED = "fixed"
    VOLUNTEER = "volunteer"


class MicroMission(Base):
    __tablename__ = "micro_missions"

    id = Column(String, primary_key=True)  # uid()
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    # Store comma-separated list of skills for now (simple MVP)
    skills = Column(Text, nullable=True)
    # budget is an integer for MVP; switch to Decimal for currency later if needed
    budget = Column(Integer, nullable=True)
    rate_type = Column(SAEnum(RateType), nullable=False, default=RateType.FIXED)
    status = Column(SAEnum(MissionStatus), nullable=False, default=MissionStatus.OPEN)
    posted_by = Column(String, nullable=True)  # simple user id/email string for MVP
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    # proposals relationship
    proposals = relationship("MicroProposal", back_populates="mission", cascade="all, delete-orphan")


class ProposalStatus(str, Enum):
    SUBMITTED = "submitted"
    ACCEPTED = "accepted"
    DECLINED = "declined"


class MicroProposal(Base):
    __tablename__ = "micro_proposals"

    id = Column(String, primary_key=True)  # uid()
    mission_id = Column(String, ForeignKey("micro_missions.id"), nullable=False)
    proposer_id = Column(String, nullable=True)  # MVP: plain string user id/email
    message = Column(Text, nullable=True)
    # Optional rate override when proposing
    rate_amount = Column(Integer, nullable=True)
    rate_type = Column(SAEnum(RateType), nullable=True)
    status = Column(SAEnum(ProposalStatus), nullable=False, default=ProposalStatus.SUBMITTED)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    mission = relationship("MicroMission", back_populates="proposals")


class PortfolioItem(Base):
    __tablename__ = "portfolio_items"

    id = Column(String, primary_key=True)  # uid()
    user_id = Column(String, nullable=False)
    title = Column(String, nullable=False)
    url = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
# === Added: revisions & screening answers ===
from sqlalchemy import Column, String, Text, ForeignKey, DateTime, func
from sqlalchemy.orm import relationship

class ApplicationRevision(Base):
    __tablename__ = "application_revisions"
    id = Column(String, primary_key=True)
    application_id = Column(String, ForeignKey("applications.id"), nullable=False, index=True)
    cover_letter_md = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    reason = Column(String, nullable=True)

    application = relationship("Application", backref="revisions")

class ScreeningAnswer(Base):
    __tablename__ = "screening_answers"
    id = Column(String, primary_key=True)
    application_id = Column(String, ForeignKey("applications.id"), nullable=False, index=True)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, server_default=func.now())

    application = relationship("Application", backref="screening_answers")

# --- Micro-Missions models (v0) ---------------------------------------------
from sqlalchemy import Column, String, Integer, Boolean, DateTime, ForeignKey, Text, Numeric, func
from sqlalchemy.orm import relationship
from app.utils import uid

class Mission(Base):
    __tablename__ = "missions"

    id = Column(String, primary_key=True, default=uid)
    title = Column(String, nullable=False)
    description_short = Column(Text, nullable=True)

    est_minutes_min = Column(Integer, nullable=True)
    est_minutes_max = Column(Integer, nullable=True)

    pay_min_gbp = Column(Numeric(10, 2), nullable=True)
    pay_max_gbp = Column(Numeric(10, 2), nullable=True)

    allow_portfolio_free = Column(Boolean, nullable=False, default=True)
    posted_by = Column(String, nullable=True, default="demo_employer")

    created_at = Column(DateTime, nullable=False, server_default=func.now())

    proposals = relationship("MissionProposal", back_populates="mission", cascade="all, delete-orphan")

class MissionProposal(Base):
    __tablename__ = "mission_proposals"

    id = Column(String, primary_key=True, default=uid)
    mission_id = Column(String, ForeignKey("missions.id"), nullable=False)
    user_id = Column(String, nullable=False, default="me")

    proposed_rate_gbp = Column(Numeric(10, 2), nullable=True)
    proposed_note = Column(Text, nullable=True)

    status = Column(String, nullable=False, default="proposed")  # proposed|accepted|rejected|withdrawn
    created_at = Column(DateTime, nullable=False, server_default=func.now())

    mission = relationship("Mission", back_populates="proposals")
# ---------------------------------------------------------------------------
