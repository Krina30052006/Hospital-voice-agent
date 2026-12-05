import uuid
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict

from app.config import settings
from app.deps import get_database, require_agent_key, require_role
from app.schemas import ok

router = APIRouter(prefix="/calls", tags=["calls"])


class ValidateCallTokenRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: str


@router.post("/token")
async def create_call_token(user=Depends(require_role("patient")), db=Depends(get_database)):
    call_id = f"call_{uuid.uuid4().hex[:12]}"
    room_name = f"room_{call_id}"
    jti = f"ct_{uuid.uuid4().hex[:12]}"
    exp = datetime.now(timezone.utc) + timedelta(minutes=2)
    token = jwt.encode(
        {
            "sub": user["_id"],
            "patient_id": user.get("patient_id"),
            "call_id": call_id,
            "room_name": room_name,
            "jti": jti,
            "exp": int(exp.timestamp()),
        },
        settings.JWT_SECRET,
        algorithm="HS256",
    )
    await db.call_tokens.insert_one({"jti": jti, "used": False, "expires_at": exp})
    return ok({"call_token": token, "call_id": call_id, "room_name": room_name})


@router.post("/validate-token", dependencies=[Depends(require_agent_key)])
async def validate_call_token(body: ValidateCallTokenRequest, db=Depends(get_database)):
    try:
        payload = jwt.decode(body.token, settings.JWT_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail={"code": "INVALID_TOKEN", "message": "Invalid or expired call token."})

    jti = payload.get("jti")
    rec = await db.call_tokens.find_one({"jti": jti, "used": False})
    if not rec:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail={"code": "TOKEN_USED", "message": "Call token already used or invalid."})

    await db.call_tokens.update_one({"jti": jti}, {"$set": {"used": True}})
    await db.call_logs.update_one(
        {"call_id": payload["call_id"]},
        {
            "$setOnInsert": {
                "call_id": payload["call_id"],
                "user_id": payload["sub"],
                "patient_id": payload.get("patient_id"),
                "started_at": datetime.now(timezone.utc).isoformat(),
                "turns": [],
            }
        },
        upsert=True,
    )
    return ok(
        {
            "user_id": payload["sub"],
            "patient_id": payload.get("patient_id"),
            "call_id": payload["call_id"],
        }
    )
