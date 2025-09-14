# app/services/micro_ai.py
from app.services.llm import complete

def ai_scope_brief(raw_text: str) -> str:
    system = (
        "You are a project scoper. Turn short briefs into clear, concise micro-scopes "
        "with goals, deliverables, acceptance criteria, and constraints. UK tone, bullet-heavy."
    )
    user = f"Brief:\n{raw_text}\n\nProduce a crisp scope (120–180 words) with bullets."
    return complete(system, user)

def ai_write_proposal(role_title: str, mission_title: str, skills_csv: str, candidate_highlights: str) -> str:
    system = (
        "You write short proposals (UK tone). 120–160 words, 2 small paragraphs + 3 bullets. "
        "Be concrete, outcome oriented. No greetings/closings; just the body."
    )
    user = (
        f"Mission: {mission_title}\nRole: {role_title}\nTags: {skills_csv}\n"
        f"Candidate highlights: {candidate_highlights}\n\nWrite the proposal body."
    )
    return complete(system, user)
