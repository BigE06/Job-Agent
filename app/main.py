from __future__ import annotations

import os
from datetime import datetime
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse

app = FastAPI(title="Job Application Assistant — MVP")
templates = Jinja2Templates(directory="templates")

# Static
if os.path.isdir("static"):
    app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/healthz")
def healthz():
    return {"ok": True}

# Jobs router — always include
from app.routers import jobs as jobs_router  # noqa: E402
app.include_router(jobs_router.router)

# Missions — try to include; if it fails, provide simple fallbacks so /missions isn't 404
missions_ok = False
try:
    from app.routers import missions as missions_router  # noqa: E402
    app.include_router(missions_router.router)
    missions_ok = True
except Exception as e:
    missions_ok = False
    _missions_err = str(e)

if not missions_ok:
    def _authorized(request: Request) -> bool:
        try:
            from app.config import get_settings
            expected = (get_settings().admin_token or "").strip()
        except Exception:
            expected = "devsecret"
        provided = (
            (request.query_params.get("token") or "")
            or (request.headers.get("X-Admin-Token") or "")
            or (request.cookies.get("admintoken") or "")
        ).strip()
        return bool(expected and provided and provided == expected)

    @app.get("/missions", response_class=HTMLResponse)
    def missions_index(request: Request):
        # Minimal fallback page
        return HTMLResponse("<div class='p-4'>Missions router not loaded (fallback view). Try seeding and continue.</div>")

    @app.get("/missions/admin", response_class=HTMLResponse)
    def missions_admin(request: Request):
        tok = (request.query_params.get("token") or "").strip()
        ctx = {"request": request}
        if tok:
            resp = templates.TemplateResponse("missions_admin.html", ctx)
            resp.set_cookie("admintoken", tok, max_age=60*60*4, httponly=False, samesite="lax")
            return resp
        if not _authorized(request):
            return HTMLResponse("<div class='p-4 text-red-600'>Not Authorized</div>", status_code=403)
        return templates.TemplateResponse("missions_admin.html", ctx)

    @app.get("/missions/admin/list", response_class=HTMLResponse)
    def missions_admin_list(request: Request):
        if not _authorized(request):
            return HTMLResponse("<tr><td colspan='4' class='p-4 text-red-600'>Not Authorized</td></tr>", status_code=403)
        return HTMLResponse("<tr><td colspan='4' class='p-4 text-gray-500'>No proposals yet (fallback).</td></tr>")

# Dev auto-seed to avoid empty home feed
try:
    from sqlalchemy.orm import Session
    from app.db import SessionLocal
    from app.models import JobPost
except Exception:
    SessionLocal = None  # type: ignore
    JobPost = None       # type: ignore

def _maybe_seed_jobs_dev():
    if not SessionLocal or not JobPost:
        return
    db: Session = SessionLocal()  # type: ignore
    try:
        if db.query(JobPost).count() > 0:
            return
        now = datetime.utcnow()
        demo = [
            dict(company="Cleo", title="Product Analyst (MVP Pilot)", location="London, UK",
                 url="https://example.com/jobs/cleo-pa",
                 description="Own quick-win analytics & experiments.",
                 requirements="SQL, Python, dashboards; UK market context", fetched_at=now),
            dict(company="Wise", title="Data Analyst — Growth", location="London, UK",
                 url="https://example.com/jobs/wise-da",
                 description="Funnel deep-dives, price experiments.",
                 requirements="AB testing, SQL, product sense", fetched_at=now),
            dict(company="Monzo", title="Ops Analyst — Risk", location="Remote (UK)",
                 url="https://example.com/jobs/monzo-ops",
                 description="Incident reviews, KPI automation.",
                 requirements="Python, dashboards, stakeholder comms", fetched_at=now),
            dict(company="Revolut", title="Strategy Analyst", location="Remote (UK)",
                 url="https://example.com/jobs/rev-strat",
                 description="Marketplace strategy & reporting.",
                 requirements="SQL, Tableau/Power BI, exec packs", fetched_at=now),
            dict(company="Deliveroo", title="Business Analyst — Supply", location="London, UK",
                 url="https://example.com/jobs/droo-supply",
                 description="Supply matching & S&OP insights.",
                 requirements="SQL, Python, forecasting basics", fetched_at=now),
        ]
        for d in demo:
            db.add(JobPost(
                id=str(uuid4()),
                company=d["company"],
                title=d["title"],
                location=d["location"],
                url=d["url"],
                description=d["description"],
                requirements=d["requirements"],
                fetched_at=d["fetched_at"],
            ))
        db.commit()
    finally:
        db.close()

@app.get("/__debug/routes")
def _routes():
    return {"routes": [r.path for r in app.router.routes]}

@app.on_event("startup")
def _startup_autoseed():
    _maybe_seed_jobs_dev()

import time, logging
logger = logging.getLogger("app.req")

@app.middleware("http")
async def timing_logger(request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    dur = (time.perf_counter() - start) * 1000
    logger.info("%s %s -> %s in %.1f ms", request.method, request.url.path, response.status_code, dur)
    return response
# --- M2-B: logging + request-id/timing + error page (append) ---
try:
    from app.logging import setup_logging
    setup_logging()

    from app.middleware.observability import RequestIdTimingMiddleware
    app.add_middleware(RequestIdTimingMiddleware)  # type: ignore

    import os
    from fastapi import Request
    from starlette.status import HTTP_500_INTERNAL_SERVER_ERROR
    from starlette.templating import Jinja2Templates

    _templates = Jinja2Templates("templates")  # type: ignore
    _DEBUG = os.getenv("APP_DEBUG", "1") == "1"

    @app.exception_handler(Exception)  # type: ignore
    async def _m2b_server_error(request: Request, exc: Exception):
        if _DEBUG:
            raise exc
        rid = getattr(request.state, "request_id", None)
        return _templates.TemplateResponse(
            "500.html", {"request": request, "rid": rid},
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
        )
except Exception as _m2b_e:  # pragma: no cover
    import logging
    logging.getLogger(__name__).warning("M2-B setup skipped: %s", _m2b_e)
# --- M2-B: observability ---
try:
    from app.logging_config import configure_logging
    configure_logging("logs/app.log")
except Exception as e:
    print("logging config failed:", e)

try:
    from app.middleware.reqlog import RequestLogMiddleware
    app.add_middleware(RequestLogMiddleware)
except Exception as e:
    print("reqlog middleware failed:", e)

# Friendly 500 page when not in debug
import os
from fastapi import Request
from starlette import status
from starlette.responses import HTMLResponse
try:
    templates  # may already exist
except NameError:
    from starlette.templating import Jinja2Templates
    templates = Jinja2Templates(directory="templates")

@app.exception_handler(Exception)
async def _m2b_error_handler(request: Request, exc: Exception):
    if os.getenv("APP_DEBUG") in ("1","true","True"):
        raise exc  # bubble up to see full trace in dev
    return templates.TemplateResponse("error_500.html", {"request": request},
                                     status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)
# --- M2-A: admin router ---
try:
    from app.routers import missions_admin as _admin
    app.include_router(_admin.router)
except Exception as e:
    print('admin router load failed:', e)
# --- M2-B: versions rename/delete ---
try:
    from app.routers import app_versions as _app_versions_router
    app.include_router(_app_versions_router.router)
except Exception as e:
    print("versions router load failed:", e)
# --- M2-B: versions router ---
try:
    from app.routers import app_versions as _app_versions
    app.include_router(_app_versions.router)
except Exception as e:
    print("versions router load failed:", e)
# --- M2-B: versions inline fallback ---
# Inline fallback: versions list + rename + delete
try:
    from app.db import get_db
except Exception:
    try:
        from app.database import get_db  # pragma: no cover
    except Exception:
        get_db = None

ApplicationVersion = None
try:
    from app.models import ApplicationVersion as _AV
    ApplicationVersion = _AV
except Exception:
    pass

from fastapi import Request, Depends, Form
from starlette.responses import HTMLResponse
try:
    templates  # may already exist
except NameError:
    from starlette.templating import Jinja2Templates
    templates = Jinja2Templates(directory="templates")

def _versions_na():
    return HTMLResponse("<div class='text-sm text-gray-500'>Version storage not available in this build.</div>")

@app.get("/applications/{app_id}/versions", response_class=HTMLResponse)
def _versions_list(request: Request, app_id: str, db = Depends(get_db) if get_db else None):
    if ApplicationVersion is None or get_db is None:
        return _versions_na()
    q = db.query(ApplicationVersion).filter(ApplicationVersion.application_id == app_id)
    try:
        q = q.order_by(ApplicationVersion.created_at.desc())
    except Exception:
        q = q.order_by(ApplicationVersion.id)
    rows = q.all()
    return templates.TemplateResponse("versions_list.html", {"request": request, "rows": rows})

@app.post("/applications/versions/{version_id}/rename", response_class=HTMLResponse)
def _versions_rename(version_id: str, name: str = Form(""), db = Depends(get_db) if get_db else None):
    if ApplicationVersion is None or get_db is None:
        return _versions_na()
    v = db.query(ApplicationVersion).get(version_id)
    if not v: return HTMLResponse("not found", status_code=404)
    if   hasattr(v, "name"):  v.name  = name
    elif hasattr(v, "label"): v.label = name
    elif hasattr(v, "title"): v.title = name
    db.commit()
    return HTMLResponse("ok")

@app.post("/applications/versions/{version_id}/delete", response_class=HTMLResponse)
def _versions_delete(version_id: str, db = Depends(get_db) if get_db else None):
    if ApplicationVersion is None or get_db is None:
        return _versions_na()
    v = db.query(ApplicationVersion).get(version_id)
    if not v: return HTMLResponse("not found", status_code=404)
    db.delete(v); db.commit()
    return HTMLResponse("ok")
# --- M2-B: versions autodetect ---
# Try to find a model in app.models that looks like a version table
try:
    import app.models as _models
    def _pick_version_model():
        preferred = ["ApplicationVersion", "CoverLetterVersion", "ApplicationText", "Version"]
        for name in preferred:
            if hasattr(_models, name):
                return getattr(_models, name)
        # Heuristic: any model with application_id and some text field
        for name, cls in _models.__dict__.items():
            if getattr(cls, "__tablename__", None):
                if hasattr(cls, "application_id") and any(
                    hasattr(cls, f) for f in ("content", "text", "body", "value", "cl_text")
                ):
                    return cls
        return None
    _auto = _pick_version_model()
    if _auto is not None and ApplicationVersion is None:
        ApplicationVersion = _auto
except Exception:
    pass
