from fastapi import Cookie, Depends, Header, HTTPException, status

from app.config import settings
from app.db import get_db
from app.services.accounts import get_user_from_token


def get_database():
    return get_db()


def require_agent_key(x_agent_key: str | None = Header(default=None)) -> str:
    if x_agent_key != settings.AGENT_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "UNAUTHORIZED", "message": "Invalid or missing agent API key."},
        )
    return x_agent_key


async def require_user(
    session: str | None = Cookie(default=None),
    db=Depends(get_database),
):
    if not session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "UNAUTHORIZED", "message": "Authentication required."},
        )
    user = await get_user_from_token(db, session)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "UNAUTHORIZED", "message": "Invalid or expired session."},
        )
    return user


def require_role(role: str):
    async def _checker(user=Depends(require_user)):
        if user.get("role") != role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "FORBIDDEN", "message": "Insufficient permissions."},
            )
        return user

    return _checker


def get_call_id(x_call_id: str | None = Header(default=None)) -> str:
    return x_call_id or "unknown"
