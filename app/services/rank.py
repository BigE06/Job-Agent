# app/services/rank.py
from app.models import JobPost

def _count_hits(text: str | None, keywords: list[str]) -> int:
    if not text:
        return 0
    t = text.lower()
    return sum(1 for k in keywords if k.lower() in t)

def rank_job(job: JobPost, keywords: list[str], location_pref: str | None = "london") -> float:
    """
    Simple, fast scoring:
      - Title keyword hits weighted higher than body hits
      - Small boosts for remote and visa_sponsorship
      - Optional tiny boost if location matches preference (e.g., London)
      - Normalized to 0..1
    """
    title = job.title or ""
    body = " ".join([x for x in [(job.description or ""), (job.requirements or "")] if x])

    hits_title = _count_hits(title, keywords)
    hits_body = _count_hits(body, keywords)

    score = hits_title * 2.0 + hits_body * 1.0

    # Small preference boosts
    if getattr(job, "is_remote", False):
        score += 0.2
    if getattr(job, "visa_sponsorship", False):
        score += 0.3

    loc = (job.location or "").lower()
    if location_pref and location_pref.lower() in loc:
        score += 0.2

    # Normalize to 0..1 roughly by the max possible keyword contribution
    denom = max(1.0, (2.0 * len(keywords)) + (1.0 * len(keywords)) + 0.7)
    return min(1.0, score / denom)
