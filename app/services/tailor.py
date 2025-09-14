# app/services/tailor.py
from __future__ import annotations
from typing import Iterable, Optional

from app.services.llm import complete
from app.config import get_settings


def _build_prompts(
    company: str,
    title: str,
    requirements: str,
    highlights: Iterable[str] | None,
    *,
    variant_note: str = "",
) -> tuple[str, str]:
    """
    Returns (system, user) prompts for the cover-letter generator.
    """
    hl = "- " + "\n- ".join([h for h in (highlights or []) if h]) if highlights else "(none provided)"

    system = (
        "You are a concise UK-tone career assistant. "
        "Write short, professional cover letters that sound human and avoid fluff. "
        "Reflect the job description and keep to ~150–200 words, 2 short paragraphs "
        "plus a 3-bullet highlight list. Use plain text only (no markdown headings)."
    )

    user = (
        f"Company: {company}\n"
        f"Role: {title}\n\n"
        f"Job requirements (rough):\n{requirements.strip() if requirements else ''}\n\n"
        f"Candidate highlights to weave in:\n{hl}\n\n"
        "Please produce:\n"
        "- A brief greeting (Dear Hiring Team,)\n"
        "- 2 short paragraphs linking skills/impact to the role\n"
        "- 3 concise bullet highlights (skills or outcomes)\n"
        "- A polite close (Kind regards,)\n"
        "- Do NOT include the candidate's name; the app will add it.\n"
    )
    if variant_note:
        user += f"\nAdditional note: {variant_note}\n"

    return system, user


def _append_signature_if_needed(text: str, candidate_name: Optional[str]) -> str:
    """
    If a candidate name is provided and the text does not end with a signature,
    append a simple closing block.
    """
    if not candidate_name:
        return text

    normalized = text.strip()
    # Heuristic: if it already ends with the name, don't duplicate
    if candidate_name.lower() in normalized.lower().splitlines()[-1]:
        return normalized

    # If it already ends with 'Kind regards,' but no name, add name on next line
    if normalized.endswith("Kind regards,") or normalized.endswith("Kind regards"):
        return normalized + f"\n{candidate_name}"

    # Otherwise, add a standard close + name
    return normalized + f"\n\nKind regards,\n{candidate_name}"


def draft_cover_letter(
    company: str,
    title: str,
    requirements: str,
    highlights: Iterable[str] | None = None,
    candidate_name: Optional[str] = None,
) -> str:
    """
    Generate a first cover-letter draft. If OPENAI_API_KEY is missing, complete()
    will return a readable fallback string (so the UI never breaks).
    """
    system, user = _build_prompts(company, title, requirements, highlights)
    text = complete(system, user)  # our complete() handles API or fallback
    return _append_signature_if_needed(text, candidate_name)


def regenerate_cover_letter(
    company: str,
    title: str,
    requirements: str,
    highlights: Iterable[str] | None = None,
    candidate_name: Optional[str] = None,
) -> str:
    """
    Generate an alternative variant (for 'Regenerate' button).
    """
    # Tiny nudge so the model intentionally gives a different take
    system, user = _build_prompts(
        company,
        title,
        requirements,
        highlights,
        variant_note="Provide a different variant than before: vary phrasing and focus while staying concise.",
    )
    text = complete(system, user)
    return _append_signature_if_needed(text, candidate_name)
