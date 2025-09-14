# Job Application Assistant — MVP (Monolith, Cost-Efficient)

This is a minimal, **cost-efficient** scaffold for a personal MVP that can prepare ~25 job applications/day in **assist mode**. 
It uses **FastAPI + Jinja2 + HTMX + Tailwind CDN + SQLite + APScheduler**. No Redis/Celery/React required.

## Quick start
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Run the app
uvicorn app.main:app --reload
```

Then open: http://127.0.0.1:8000/

## What’s included
- **FastAPI** app with Jinja2 templates and HTMX for interactive pages.
- **SQLite** via SQLAlchemy (file at `./data/app.db`).
- **Models** for users, resumes, job posts, applications, events, prompts.
- **Ingestion** stub that seeds a few sample jobs and a scheduled task (APScheduler).
- **Ranking** stub (keyword-based), easy to upgrade to embeddings later.
- **Tailoring** stub that shows how to call an LLM provider via a pluggable adapter (currently returns a deterministic placeholder if no key).
- **Assist-apply** placeholder: opens job detail and assembles a simple apply packet.

## Environment
Copy `.env.example` to `.env` and fill values as needed.
- `OPENAI_API_KEY` — optional; if missing, tailoring uses a placeholder.
- `MODEL_NAME` — optional; defaults to `gpt-4o-mini` when present.

## Next steps
- Implement real ingestion (Lever/Greenhouse public boards).
- Swap keyword ranking for hybrid BM25 + embeddings.
- Flesh out apply packet + clipboard helpers; track statuses.
- Add file upload for resumes and structured parsing.
- Write tests and add error logging.
