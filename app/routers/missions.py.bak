from decimal import Decimal
from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import Mission, MissionProposal
from app.utils import uid

templates = Jinja2Templates(directory="templates")
router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/missions", response_class=HTMLResponse)
def missions_home(request: Request, db: Session = Depends(get_db)):
    missions = db.query(Mission).order_by(Mission.created_at.asc()).all()
    return templates.TemplateResponse(
        "missions.html",
        {"request": request, "missions": missions},
    )


@router.get("/missions/{mission_id}/propose_form", response_class=HTMLResponse)
def propose_form(mission_id: str, db: Session = Depends(get_db)):
    m = db.get(Mission, mission_id)
    if not m:
        return HTMLResponse("<div class='text-red-600'>Mission not found.</div>", status_code=404)

    html = f"""
<form id="mission-{m.id}-form"
      hx-post="/missions/{m.id}/propose"
      hx-target="#mission-{m.id}-actions"
      hx-swap="innerHTML"
      class="flex items-center gap-2">
  <input name="rate" type="number" step="1" min="0"
         class="px-2 py-1 border rounded w-28" placeholder="Your rate (£)" required>
  <button type="submit" class="px-3 py-1 rounded bg-indigo-600 text-white">Send</button>
  <button type="button"
          hx-get="/missions/{m.id}/propose_cancel"
          hx-target="#mission-{m.id}-actions"
          hx-swap="innerHTML"
          class="px-3 py-1 rounded border">Cancel</button>
</form>
"""
    return HTMLResponse(html)


@router.get("/missions/{mission_id}/propose_cancel", response_class=HTMLResponse)
def propose_cancel(mission_id: str):
    html = f"""
<button
  hx-get="/missions/{mission_id}/propose_form"
  hx-target="#mission-{mission_id}-actions"
  hx-swap="innerHTML"
  class="px-3 py-1 rounded bg-indigo-600 text-white"
>Propose</button>
"""
    return HTMLResponse(html)


@router.post("/missions/{mission_id}/propose", response_class=HTMLResponse)
def propose(
    mission_id: str,
    rate: str = Form(...),
    db: Session = Depends(get_db),
):
    m = db.get(Mission, mission_id)
    if not m:
        return HTMLResponse("<div class='text-red-600'>Mission not found.</div>", status_code=404)

    try:
        rate_val = Decimal(str(rate))
        if rate_val < 0:
            raise ValueError()
    except Exception:
        return HTMLResponse("<div class='text-red-600'>Enter a valid rate (£).</div>", status_code=400)

    # Only fields that exist on your model
    prop = MissionProposal(
        id=uid(),
        mission_id=mission_id,
        proposed_rate_gbp=rate_val,
        status="proposed",
    )
    db.add(prop)
    db.commit()

    return HTMLResponse(
        "<div class='text-sm text-green-700'>Proposal submitted. We’ll notify you when the poster reviews it.</div>"
    )
