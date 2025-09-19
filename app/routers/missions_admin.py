from fastapi import APIRouter, Depends, Request, Query
from starlette.responses import HTMLResponse
from starlette.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

from app.config import get_settings
from app.models import MissionProposal

templates = Jinja2Templates(directory="templates")
router = APIRouter()
settings = get_settings()

# --- robust get_db resolution (no hard crash at import) -------------------------
def _resolve_get_db():
    # Try usual spots
    try:
        from app.db import get_db as _g
        return _g
    except Exception:
        pass
    try:
        from app.database import get_db as _g
        return _g
    except Exception:
        pass
    # Fallback: build from SessionLocal if available
    try:
        from app.db import SessionLocal  # typical name
        def _gen():
            db = SessionLocal()
            try:
                yield db
            finally:
                db.close()
        return _gen
    except Exception:
        try:
            from app.database import SessionLocal
            def _gen():
                db = SessionLocal()
                try:
                    yield db
                finally:
                    db.close()
            return _gen
        except Exception as e:
            # Last resort: raise a clear error when route is actually hit
            def _broken():
                raise RuntimeError("No get_db/SessionLocal found. Export get_db in app.db or app.database.")
            return _broken

get_db = _resolve_get_db()

# --- routes ---------------------------------------------------------------------
@router.get("/missions/admin")
def admin_page(request: Request, token: str | None = None):
    if token != settings.admin_token:
        return HTMLResponse("unauthorized", status_code=403)
    return templates.TemplateResponse("missions_admin.html", {"request": request, "token": token})

@router.get("/missions/admin/list")
def admin_list(
    request: Request,
    token: str | None = None,
    status: str | None = Query(None),
    sort: str = Query("newest"),
    db: Session = Depends(get_db),
):
    if token != settings.admin_token:
        return HTMLResponse("", status_code=403)

    q = db.query(MissionProposal)
    if status:
        q = q.filter(MissionProposal.status == status)

    if sort == "rate_desc":
        try:
            q = q.order_by(MissionProposal.proposed_rate.desc())
        except Exception:
            q = q.order_by(desc(MissionProposal.id))
    else:
        try:
            q = q.order_by(MissionProposal.created_at.desc())
        except Exception:
            q = q.order_by(desc(MissionProposal.id))

    rows = q.limit(200).all()
    return templates.TemplateResponse("missions_admin_table.html", {"request": request, "rows": rows})

@router.get("/missions/admin/counts", response_class=HTMLResponse)
def admin_counts(token: str | None = None, db: Session = Depends(get_db)):
    if token != settings.admin_token:
        return HTMLResponse("", status_code=403)
    counts = dict(
        db.query(MissionProposal.status, func.count(MissionProposal.id))
          .group_by(MissionProposal.status)
          .all()
    )
    total = db.query(func.count(MissionProposal.id)).scalar() or 0
    html = f"""
<div class="text-sm text-gray-600 flex gap-3">
  <span>Total: {total}</span>
  <span>Proposed: {counts.get('proposed', 0)}</span>
  <span>Accepted: {counts.get('accepted', 0)}</span>
  <span>Declined: {counts.get('declined', 0)}</span>
  <span>Contacted: {counts.get('contacted', 0)}</span>
</div>
"""
    return HTMLResponse(html)
