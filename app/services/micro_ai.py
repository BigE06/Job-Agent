from __future__ import annotations

from typing import Iterable, Optional
from app.services.llm import complete

def _as_text(x) -> str:
    # Handle Enum or None gracefully
    try:
        return getattr(x, "value", x) or ""
    except Exception:
        return str(x or "")

def ai_scope_brief(mission) -> str:
    """
    Produce a tight, 3–5 line scope summary for a micro-mission.
    Uses your LLM if OPENAI_API_KEY is set; otherwise returns a
    sensible deterministic summary so the UI still works.
    """
    title = (mission.title or "").strip()
    desc = (mission.description or "").strip()
    skills = (mission.skills or "").strip()
    budget = str(getattr(mission, "budget", "") or "")
    rate   = _as_text(getattr(mission, "rate_type", ""))

    system = (
        "You are a concise product/delivery consultant. "
        "Write a short scope brief (3–5 lines). No headings, no markdown."
    )
    user = (
        f"Mission title: {title}\n"
        f"Description: {desc}\n"
        f"Skills: {skills}\n"
        f"Budget: {budget}\n"
        f"Rate type: {rate}\n\n"
        "Write a compact brief that restates the problem, approach, and expected output."
    )

    try:
        return (complete(system, user) or "").strip()
    except Exception:
        # Fallback keeps the app functional if the LLM call fails
        bits = []
        if title: bits.append(f"Title: {title}.")
        if desc:  bits.append(f"Scope: {desc[:220]}{'…' if len(desc) > 220 else ''}")
        if skills: bits.append(f"Skills: {skills}.")
        if budget: bits.append(f"Budget: {budget}.")
        if rate:   bits.append(f"Rate: {rate}.")
        return " ".join(bits) or "Short scope unavailable."

def ai_write_proposal(
    mission,
    highlights: Optional[Iterable[str]] = None,
    candidate_name: Optional[str] = None,
) -> str:
    """
    Draft a crisp proposal message for a mission.
    """
    title = (mission.title or "").strip()
    desc = (mission.description or "").strip()
    skills = (mission.skills or "").strip()
    budget = str(getattr(mission, "budget", "") or "")
    rate   = _as_text(getattr(mission, "rate_type", ""))

    name = (candidate_name or "").strip() or "Candidate"
    hl = list(highlights or [])
    hl_txt = "- " + "\n- ".join(hl) if hl else "- Reliable delivery\n- Clear comms\n- Practical solutions"

    system = (
        "You are a concise, friendly professional. "
        "Write a short proposal (120–180 words), UK tone, no headings."
    )
    user = (
        f"Mission title: {title}\n"
        f"Description: {desc}\n"
        f"Skills requested: {skills}\n"
        f"Budget: {budget} | Rate type: {rate}\n"
        f"Candidate: {name}\n\n"
        "Please produce:\n"
        "- A 2–3 sentence opener matching the mission\n"
        "- 1 short paragraph on approach & outcomes\n"
        "- 3 bullet highlights based on candidate strengths\n"
        "Bullets:\n"
        f"{hl_txt}\n"
        "End with a polite line about availability. No markdown headings."
    )

    try:
        return (complete(system, user) or "").strip()
    except Exception:
        return (
            f"Hello,\n\nI'd like to help with “{title}”. I have relevant experience and can deliver "
            f"quickly with clear, practical communication.\n\n"
            f"Approach: clarify goals, implement the core solution, and validate outcomes against your requirements. "
            f"I’ll provide concise updates and a clean handover.\n\n"
            f"- {hl[0] if len(hl)>0 else 'Reliable delivery'}\n"
            f"- {hl[1] if len(hl)>1 else 'Clear comms'}\n"
            f"- {hl[2] if len(hl)>2 else 'Practical solutions'}\n\n"
            "Kind regards,\n"
            f"{name}"
        )
