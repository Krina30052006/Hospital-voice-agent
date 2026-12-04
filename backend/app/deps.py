from fastapi import Header, HTTPException, status

from app.config import settings
from app.db import get_db


def get_database():
    return get_db()


def require_agent_key(x_agent_key: str | None = Header(default=None)) -> str:
    if x_agent_key != settings.AGENT_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "UNAUTHORIZED", "message": "Invalid or missing agent API key."},
        )
    return x_agent_key


def require_dashboard_auth(x_dashboard_password: str | None = Header(default=None)) -> str:
    if x_dashboard_password != settings.DASHBOARD_PASSWORD:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "UNAUTHORIZED", "message": "Invalid or missing dashboard password."},
        )
    return x_dashboard_password


def get_call_id(x_call_id: str | None = Header(default=None)) -> str:
    return x_call_id or "unknown"
