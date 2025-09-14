from datetime import datetime
import io, zipfile, textwrap
from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, StreamingResponse, PlainTextResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from jinja2 import TemplateNotFound

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

from app.db import SessionLocal
from app.models import JobPost, Application, ApplicationRevision, ScreeningAnswer
from app.services.ingest import seed_sample_jobs
from app.services.rank import rank_job
from app.services.tailor import draft_cover_letter
from app.services.ingest_ats import run_ingest
from app.utils import uid
from app.config import get_settings

templates = Jinja2Templates(directory="templates")
router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Tweak to your target profile
PROFILE_KEYWORDS = ["python", "sql", "analytics", "experimentation", "product"]

def _render_apply_packet(db: Session, job: JobPost, app_row: Application) -> HTMLResponse:
    revs = (
        db.query(ApplicationRevision)
        .filter(ApplicationRevision.application_id == app_row.id)
        .order_by(ApplicationRevision.created_at.desc())
        .all()
    )
    answers = (
        db.query(ScreeningAnswer)
        .filter(ScreeningAnswer.application_id == app_row.id)
        .order_by(ScreeningAnswer.created_at.asc())
        .all()
    )
    try:
        html = templates.get_template("_apply_packet.html").render(
            job=job, app=app_row, revisions=revs, answers=answers
        )
    except TemplateNotFound:
        html = (
            f"<div class='bg-white rounded-xl shadow p-4'>"
            f"<h3 class='font-semibold'>Apply Packet — {job.title or 'Role'} at {job.company or 'Company'}</h3>"
            f"<pre class='mt-2 whitespace-pre-wrap text-sm'>{app_row.cover_letter_md or ''}</pre>"
            f"</div>"
        )
    return HTMLResponse(html)

def _text_to_pdf_bytes(text: str) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4
    x = 48
    y = height - 48
    for line in text.splitlines():
        if y < 48:
            c.showPage()
            y = height - 48
        c.drawString(x, y, line[:120])
        y -= 14
    c.save()
    buf.seek(0)
    return buf.getvalue()

@router.get("/", response_class=HTMLResponse)
def home(request: Request, db: Session = Depends(get_db)):
    try:
        seed_sample_jobs(db)
    except Exception:
        pass

    jobs = (
        db.query(JobPost)
        .order_by(JobPost.fetched_at.desc())
        .limit(50)
        .all()
    )

    # >>> THIS IS THE IMPORTANT BIT <<<
    rows = [(j, rank_job(j, PROFILE_KEYWORDS)) for j in jobs]

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "rows": rows,          # template uses: {% for job, score in rows %}
            "jobs": jobs,          # fallbacks for older templates
            "job_posts": jobs,
            "items": jobs,
            "feature_missions": get_settings().feature_missions,
        },
    )

@router.post("/ingest", response_class=HTMLResponse)
def ingest(db: Session = Depends(get_db)):
    details = run_ingest(db)
    lever_bits = ", ".join(f"{k}: {v}" for k, v in details.get("lever", {}).items()) or "—"
    gh_bits = ", ".join(f"{k}: {v}" for k, v in details.get("greenhouse", {}).items()) or "—"
    return (
        f'<span class="text-sm text-gray-700">'
        f'Ingested {details.get("total", 0)} job(s) '
        f'• Lever [{lever_bits}] '
        f'• Greenhouse [{gh_bits}]'
        f"</span>"
    )

@router.post("/jobs/{job_id}/tailor", response_class=HTMLResponse)
def tailor(job_id: str, request: Request, db: Session = Depends(get_db)):
    job = db.get(JobPost, job_id)
    if not job:
        return HTMLResponse("<div class='text-red-600'>Job not found.</div>", status_code=404)

    cl = draft_cover_letter(
        job.company or "Company",
        job.title or "Role",
        (job.requirements or job.description or ""),
        ["SQL", "Python", "stakeholder comms"],
    )

    app_row = (
        db.query(Application)
        .filter(Application.job_post_id == job_id, Application.user_id == "me")
        .order_by(Application.created_at.desc())
        .first()
    )
    if not app_row:
        app_row = Application(
            id=uid(), user_id="me", job_post_id=job_id,
            status="prepared", score=None, cover_letter_md=cl,
            qa_json=None, notes=None,
        )
        db.add(app_row)
        db.commit()
    else:
        app_row.cover_letter_md = cl
        db.commit()

    rev = ApplicationRevision(
        id=uid(), application_id=app_row.id, cover_letter_md=cl, reason="initial"
    )
    db.add(rev)
    db.commit()

    return _render_apply_packet(db, job, app_row)

@router.post("/jobs/{job_id}/regenerate", response_class=HTMLResponse)
def regenerate(job_id: str, db: Session = Depends(get_db)):
    job = db.get(JobPost, job_id)
    if not job:
        return HTMLResponse("<div class='text-red-600'>Job not found.</div>", status_code=404)

    app_row = (
        db.query(Application)
        .filter(Application.job_post_id == job_id, Application.user_id == "me")
        .order_by(Application.created_at.desc())
        .first()
    )
    if not app_row:
        return HTMLResponse("<div class='text-red-600'>No application to regenerate.</div>", status_code=400)

    cl = draft_cover_letter(
        job.company or "Company",
        job.title or "Role",
        (job.requirements or job.description or ""),
        ["SQL", "Python", "stakeholder comms"],
    )
    app_row.cover_letter_md = cl
    db.add(ApplicationRevision(id=uid(), application_id=app_row.id, cover_letter_md=cl, reason="regenerate"))
    db.commit()

    return _render_apply_packet(db, job, app_row)

@router.post("/applications/{app_id}/qa", response_class=PlainTextResponse)
def save_qa(app_id: str, request: Request, db: Session = Depends(get_db)):
    import json
    payload = json.loads(request.body())
    items = payload.get("qa", [])

    db.query(ScreeningAnswer).filter(ScreeningAnswer.application_id == app_id).delete()

    for it in items:
        q = (it.get("q") or "").strip()
        a = (it.get("a") or "").strip()
        if q and a:
            db.add(ScreeningAnswer(id=uid(), application_id=app_id, question=q, answer=a))
    db.commit()
    return PlainTextResponse("saved")

@router.post("/applications/{app_id}/revisions/{rev_id}/restore", response_class=HTMLResponse)
def restore_revision(app_id: str, rev_id: str, db: Session = Depends(get_db)):
    app_row = db.get(Application, app_id)
    if not app_row:
        return HTMLResponse("<div class='text-red-600'>Application not found.</div>", status_code=404)
    rev = db.get(ApplicationRevision, rev_id)
    if not rev or rev.application_id != app_id:
        return HTMLResponse("<div class='text-red-600'>Revision not found.</div>", status_code=404)

    app_row.cover_letter_md = rev.cover_letter_md
    db.add(ApplicationRevision(id=uid()), application_id=app_id, cover_letter_md=rev.cover_letter_md, reason="restore")
    db.commit()

    job = db.get(JobPost, app_row.job_post_id)
    return _render_apply_packet(db, job, app_row)

@router.get("/applications/{app_id}/bundle", response_class=StreamingResponse)
def bundle(app_id: str, db: Session = Depends(get_db)):
    app_row = db.get(Application, app_id)
    if not app_row:
        return HTMLResponse("<div class='text-red-600'>Application not found.</div>", status_code=404)
    job = db.get(JobPost, app_row.job_post_id)

    cl_txt = app_row.cover_letter_md or ""
    qa_rows = (
        db.query(ScreeningAnswer)
        .filter(ScreeningAnswer.application_id == app_id)
        .order_by(ScreeningAnswer.created_at.asc())
        .all()
    )
    qa_txt = "\n\n".join([f"Q: {r.question}\nA: {r.answer}" for r in qa_rows]) or "No screening Q&A saved."

    pdf_bytes = _text_to_pdf_bytes(cl_txt)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        title_safe = (job.title or "role").replace("/", "-")
        company_safe = (job.company or "company").replace("/", "-")
        z.writestr(f"{company_safe} — {title_safe} — cover_letter.txt", cl_txt)
        z.writestr(f"{company_safe} — {title_safe} — cover_letter.pdf", pdf_bytes)
        z.writestr(f"{company_safe} — {title_safe} — screening_QA.txt", qa_txt)
    buf.seek(0)
    filename = f"apply_packet__{company_safe}__{title_safe}.zip"
    headers = {"Content-Disposition": f"attachment; filename={filename}"}
    return StreamingResponse(buf, media_type="application/zip", headers=headers)
