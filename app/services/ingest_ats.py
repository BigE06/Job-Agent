# app/services/ingest_ats.py
from __future__ import annotations
from datetime import datetime
from typing import Dict, List
from sqlalchemy.orm import Session

from app.models import JobPost
from app.utils import uid


def _upsert_by_url(db: Session, rec: Dict) -> str:
    """
    Merge JobPost rows by URL. If URL matches, update; otherwise insert new.
    Fields supported: company, title, location, url, description, requirements.
    """
    assert rec.get("url"), "record needs a 'url' to upsert"
    row = db.query(JobPost).filter(JobPost.url == rec["url"]).first()
    if row:
        # Update
        row.company = rec.get("company", row.company)
        row.title = rec.get("title", row.title)
        row.location = rec.get("location", row.location)
        row.description = rec.get("description", row.description)
        row.requirements = rec.get("requirements", row.requirements)
        row.fetched_at = datetime.utcnow()
        return "updated"
    else:
        # Insert
        db.add(
            JobPost(
                id=uid(),
                company=rec.get("company"),
                title=rec.get("title"),
                location=rec.get("location"),
                url=rec.get("url"),
                description=rec.get("description"),
                requirements=rec.get("requirements"),
                fetched_at=datetime.utcnow(),
            )
        )
        return "created"


def run_ingest(db: Session) -> Dict:
    """
    Fake ATS ingest for MVP. Returns counts like:
    { total, lever: {created,updated}, greenhouse: {created,updated} }
    """
    lever_feed: List[Dict] = [
        {
            "company": "monzo",
            "title": "Group Product Manager, Business Banking",
            "location": "London; Remote (UK)",
            "url": "https://jobs.monzo.com/gpm-business-banking",
            "description": "Own the Business Banking product area and outcomes.",
            "requirements": "Experience leading multi-squad strategy; risk, growth, and ops alignment.",
        }
    ]

    greenhouse_feed: List[Dict] = [
        {
            "company": "stripe",
            "title": "Lead Product Designer — Money Management",
            "location": "London",
            "url": "https://stripe.com/jobs/lead-designer-money",
            "description": "Design money tools at scale.",
            "requirements": "Design systems, prototyping, experimentation mindset.",
        }
    ]

    stats = {
        "total": 0,
        "lever": {"created": 0, "updated": 0},
        "greenhouse": {"created": 0, "updated": 0},
    }

    # Lever
    for rec in lever_feed:
        action = _upsert_by_url(db, rec)
        stats["lever"][action] += 1
        stats["total"] += 1

    # Greenhouse
    for rec in greenhouse_feed:
        action = _upsert_by_url(db, rec)
        stats["greenhouse"][action] += 1
        stats["total"] += 1

    db.commit()
    return stats
