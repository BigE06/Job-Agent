# app/main.py
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.db import init_db
from app.routers import jobs as jobs_router
from app.routers import missions as missions_router  # comment out if you don't want missions yet

# Create the FastAPI app
app = FastAPI(title="Job Agent MVP", version="0.1.0")

# (Optional) CORS: keep wide open for local dev
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files (CSS/JS)
app.mount("/static", StaticFiles(directory="static"), name="static")

# DB init on startup
@app.on_event("startup")
def _startup() -> None:
    init_db()

# Routers
app.include_router(jobs_router.router)
app.include_router(missions_router.router)  # comment this line if missions router not ready
