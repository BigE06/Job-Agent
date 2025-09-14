# app/services/llm.py
from __future__ import annotations
import httpx
from app.config import get_settings

def _extract_text(resp: dict) -> str:
    """
    Try multiple shapes from the Responses API:
      - top-level 'output_text'
      - inside output -> message -> content[] (type 'output_text' or 'text')
    If nothing is found, return a short diagnostic string.
    """
    # 1) Simple case
    t = resp.get("output_text")
    if isinstance(t, str) and t.strip():
        return t.strip()

    # 2) Walk the output list
    out = resp.get("output")
    if isinstance(out, list):
        for item in out:
            if item.get("type") == "message":
                for c in item.get("content", []):
                    if c.get("type") in ("output_text", "text"):
                        txt = c.get("text", "")
                        if isinstance(txt, str) and txt.strip():
                            return txt.strip()

    # 3) If we got here, we didn't find usable text
    reason = resp.get("incomplete_details", {}).get("reason")
    if reason:
        return f"(LLM returned no text; status={resp.get('status')}, reason={reason})"
    return "(LLM returned no text.)"

def complete(system: str, user: str, *, model: str | None = None) -> str:
    """
    Call OpenAI Responses API with conservative settings for small models:
      - low reasoning effort to avoid spending tokens before the message
      - slightly higher max_output_tokens so short letters fit
    If no key is present, return a graceful fallback that keeps the UI working.
    """
    settings = get_settings()
    api_key = (settings.openai_api_key or "").strip()
    project_id = (settings.openai_project_id or "").strip()
    mdl = (model or settings.model_name or "gpt-5-nano").strip()

    if not api_key:
        # Keep the app usable without a key.
        return user.strip() + "\n\n(LLM fallback: set OPENAI_API_KEY in .env to enable generation.)"

    prompt = f"SYSTEM:\n{system.strip()}\n\nUSER:\n{user.strip()}\n\nASSISTANT:"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    if project_id:
        headers["OpenAI-Project"] = project_id

    body = {
        "model": mdl,
        "input": prompt,
        # Keep the letter short, but give enough tokens for the actual text:
        "max_output_tokens": 700,
        # Ask for minimal “thinking” so nano doesn't spend all tokens on reasoning:
        "reasoning": {"effort": "low"},
        "text": {"verbosity": "low"},
        # Avoid params that some nano builds reject (e.g., temperature)
    }

    try:
        r = httpx.post(
            "https://api.openai.com/v1/responses",
            headers=headers,
            json=body,
            timeout=40,
        )
        if r.status_code == 401:
            return "(LLM error: 401 Unauthorized — check API key/project settings.)"
        if r.status_code == 429:
            return "(LLM error: 429 Rate limited — wait a moment and try again.)"

        r.raise_for_status()
        return _extract_text(r.json())

    except Exception as e:
        # Keep UI responsive even if the call fails
        return f"(LLM error: {e})\n\n" + user.strip()
