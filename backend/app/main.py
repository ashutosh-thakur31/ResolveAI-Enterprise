"""
ResolveAI Enterprise - FastAPI application entrypoint.

On startup:
  - creates all database tables (idempotent; safe to run every boot)
  - seeds the four SLA rules if they don't exist yet
  - starts an APScheduler background job that runs the SLA monitor
    (warnings + automatic escalation) every 2 minutes
"""
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from apscheduler.schedulers.background import BackgroundScheduler

from app.core.config import settings
from app.core.database import Base, engine, SessionLocal
from app.models.models import SLARule
from app.models.enums import TicketPriority
from app.services.sla_engine import run_sla_check, SLA_HOURS

from app.api import auth, users, org, tickets, resumes, notifications, knowledge_base, dashboard, admin
from app.api.auth import limiter

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("resolveai.main")

app = FastAPI(
    title=settings.APP_NAME,
    description="AI-Powered Intelligent IT Service Desk & Smart Ticket Assignment Platform",
    version="1.0.0",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten this to your real frontend origin(s) in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(org.router)
app.include_router(tickets.router)
app.include_router(resumes.router)
app.include_router(notifications.router)
app.include_router(knowledge_base.router)
app.include_router(dashboard.router)
app.include_router(admin.router)

scheduler = BackgroundScheduler()


def _sla_job():
    db = SessionLocal()
    try:
        summary = run_sla_check(db)
        logger.info("SLA check: %s", summary)
    finally:
        db.close()


def _seed_sla_rules():
    db = SessionLocal()
    try:
        for priority in TicketPriority:
            if not db.query(SLARule).filter(SLARule.priority == priority).first():
                db.add(SLARule(priority=priority, resolution_hours=SLA_HOURS[priority]))
        db.commit()
    finally:
        db.close()


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    _seed_sla_rules()

    scheduler.add_job(_sla_job, "interval", minutes=2, id="sla_monitor", replace_existing=True)
    scheduler.start()
    logger.info("ResolveAI backend started. SLA monitor scheduled every 2 minutes.")


@app.on_event("shutdown")
def on_shutdown():
    scheduler.shutdown(wait=False)


@app.get("/")
def root():
    return {
        "name": settings.APP_NAME,
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception on %s %s", request.method, request.url)
    return JSONResponse(status_code=500, content={"detail": "An unexpected error occurred. Please try again."})
