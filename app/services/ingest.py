# app/services/ingest.py
from __future__ import annotations
from datetime import datetime
from sqlalchemy.orm import Session

from app.models import JobPost
from app.utils import uid

# Minimal sample roles for demo. NOTE: no "source" or "external_id".
SAMPLE_JOBS = [
    {
        "company": "monzo",
        "title": "Group Product Manager, Business Banking",
        "location": "London; Remote (UK)",
        "url": "https://jobs.monzo.com/gpm-business-banking",
        "description": "Own the Business Banking product area and outcomes.",
        "requirements": "Experience leading multi-squad strategy; risk, growth, and ops alignment.",
    },
    {
        "company": "stripe",
        "title": "Lead Product Designer — Money Management",
        "location": "London",
        "url": "https://stripe.com/jobs/lead-designer-money",
        "description": "Design money tools at scale.",
        "requirements": "Design systems, prototyping, experimentation mindset.",
    },
    {
        "company": "monzo",
        "title": "Lead Product Manager, Recommendations",
        "location": "London; Remote (UK)",
        "url": "https://monzo.com/jobs/lpm-recs",
        "description": "Own recs platform & customer growth outcomes.",
        "requirements": "Strong SQL; experimentation; stakeholder comms.",
    },
    {
        "company": "monzo",
        "title": "Lead PM, Recs (Personalisation)",
        "location": "London (Hybrid)",
        "url": "https://monzo.com/jobs/lpm-recs",
        "description": "Personalisation & ML ranking platform.",
        "requirements": "SQL, Python, experimentation, platforms.",
    },
]


def seed_sample_jobs(db: Session) -> None:
    """
    Seed a few demo roles only if the table is empty.
    Matches the current JobPost schema (no 'source' / 'external_id').
    """
    if db.query(JobPost).count() > 0:
        return

    now = datetime.utcnow()
    for rec in SAMPLE_JOBS:
        job = JobPost(
            id=uid(),
            company=rec["company"],
            title=rec["title"],
            location=rec.get("location"),
            url=rec.get("url"),
            description=rec.get("description"),
            requirements=rec.get("requirements"),
            fetched_at=now,
        )
        db.add(job)

    db.commit()
