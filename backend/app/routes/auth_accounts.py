from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, ConfigDict

from app.config import settings
from app.deps import get_database, require_user
from app.schemas import ok
from app.services.accounts import (
    authenticate,
    create_session,
    hash_ip,
    register_patient,
    revoke_session,
)

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    email: str
    phone: str
    dob: str
    password: str


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str
    password: str


def _set_session_cookie(response: Response, token: str, role: str) -> None:
    max_age = (
        settings.SESSION_HOURS_ADMIN * 3600
        if role == "admin"
        else settings.SESSION_HOURS_PATIENT * 3600
    )
    response.set_cookie(
        key="session",
        value=token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="lax",
        max_age=max_age,
        path="/",
    )


def _public_user(user: dict) -> dict:
    return {
        "id": user["_id"],
        "name": user["name"],
        "email": user["email"],
        "role": user["role"],
        "patient_id": user.get("patient_id"),
    }


@router.post("/register")
async def register(body: RegisterRequest, request: Request, response: Response, db=Depends(get_database)):
    try:
        user = await register_patient(
            db,
            name=body.name,
            email=body.email,
            phone=body.phone,
            dob=body.dob,
            password=body.password,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "REGISTRATION_FAILED", "message": str(exc)},
        )
    ip_h = hash_ip(request.client.host if request.client else "unknown")
    token, _ = await create_session(db, user, ip_hash=ip_h)
    _set_session_cookie(response, token, user["role"])
    return ok({"user": _public_user(user)})


@router.post("/login")
async def login_patient(body: LoginRequest, request: Request, response: Response, db=Depends(get_database)):
    ip_h = hash_ip(request.client.host if request.client else "unknown")
    try:
        user = await authenticate(db, body.email, body.password, expected_role="patient", ip_hash=ip_h)
    except ValueError as exc:
        code = "RATE_LIMITED" if str(exc) == "RATE_LIMITED" else "INVALID_CREDENTIALS"
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS if code == "RATE_LIMITED" else status.HTTP_401_UNAUTHORIZED,
            detail={"code": code, "message": "Invalid email or password."},
        )
    token, _ = await create_session(db, user, ip_hash=ip_h)
    _set_session_cookie(response, token, user["role"])
    return ok({"user": _public_user(user)})


@router.post("/admin/login")
async def login_admin(body: LoginRequest, request: Request, response: Response, db=Depends(get_database)):
    ip_h = hash_ip(request.client.host if request.client else "unknown")
    try:
        user = await authenticate(db, body.email, body.password, expected_role="admin", ip_hash=ip_h)
    except ValueError as exc:
        code = "RATE_LIMITED" if str(exc) == "RATE_LIMITED" else "INVALID_CREDENTIALS"
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS if code == "RATE_LIMITED" else status.HTTP_401_UNAUTHORIZED,
            detail={"code": code, "message": "Invalid email or password."},
        )
    token, _ = await create_session(db, user, ip_hash=ip_h)
    _set_session_cookie(response, token, user["role"])
    return ok({"user": _public_user(user)})


@router.post("/logout")
async def logout(response: Response, user=Depends(require_user), db=Depends(get_database)):
    jti = user.get("_jti")
    if jti:
        await revoke_session(db, jti)
    response.delete_cookie("session", path="/")
    return ok({"logged_out": True})


@router.get("/me")
async def me(user=Depends(require_user)):
    return ok({"user": _public_user(user)})
