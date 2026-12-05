import os
import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.logging_config import call_id_var, setup_logging
from app.routes.admin import router as admin_router
from app.routes.calls import router as calls_router
from app.routes.appointments import router as appointments_router
from app.routes.auth import router as auth_router
from app.routes.auth_accounts import router as auth_accounts_router
from app.routes.catalog import router as catalog_router
from app.routes.dashboard import router as dashboard_router
from app.routes.me import router as me_router
from app.routes.operations import agent_router as ops_agent_router
from app.routes.operations import dashboard_router as ops_dashboard_router
from app.schemas import ok

setup_logging()
logger = logging.getLogger(__name__)

app = FastAPI(title="Sunrise Hospital Voice Agent API", version="0.1.0")
app.include_router(catalog_router)
app.include_router(auth_router)
app.include_router(auth_accounts_router)
app.include_router(appointments_router)
app.include_router(ops_agent_router)
app.include_router(ops_dashboard_router)
app.include_router(dashboard_router)
app.include_router(me_router)
app.include_router(admin_router)
app.include_router(calls_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def trace_call_id(request: Request, call_next):
    cid = request.headers.get("X-Call-Id")
    token = call_id_var.set(cid)
    try:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["X-Frame-Options"] = "DENY"
        return response
    finally:
        call_id_var.reset(token)


if os.getenv("ENV") == "production" and settings.JWT_SECRET == "dev-jwt-secret-change-in-prod":
    raise RuntimeError("JWT_SECRET must be set to a strong secret in production.")


@app.get("/health")
async def health():
    logger.info("Health check")
    return ok({"status": "ok", "hospital": "Sunrise Multispeciality Hospital"})
