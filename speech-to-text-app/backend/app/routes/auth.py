import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status

from app.config import get_settings
from app.database import get_database
from app.models.user import UserCreate, UserLogin, UserRegisterVerify
from app.services.email import send_login_otp_email
from app.services.security import create_access_token, hash_password, verify_password
from app.utils.object_id import stringify_id

router = APIRouter(prefix="/api/auth", tags=["auth"])
settings = get_settings()


def _build_auth_response(user_out: dict) -> dict:
    return {
        "access_token": create_access_token(user_out["id"]),
        "token_type": "bearer",
        "user": {
            "id": user_out["id"],
            "name": user_out["name"],
            "email": user_out["email"],
            "created_at": user_out["created_at"],
        },
    }


def _as_utc(dt: datetime | str) -> datetime:
    if isinstance(dt, str):
        normalized = dt.replace("Z", "+00:00")
        parsed = datetime.fromisoformat(normalized)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _generate_otp() -> str:
    return "".join(secrets.choice("0123456789") for _ in range(settings.login_otp_length))


@router.post("/register/request-otp")
async def request_register_otp(payload: UserCreate, db=Depends(get_database)):
    if payload.password != payload.password_confirmation:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Passwords do not match")
    existing = await db.users.find_one({"email": payload.email.lower()})
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
    otp_code = _generate_otp()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.login_otp_expire_minutes)
    await db.registration_otps.update_one(
        {"email": payload.email.lower()},
        {
            "$set": {
                "name": payload.name,
                "email": payload.email.lower(),
                "password_hash": hash_password(payload.password),
                "otp_code": otp_code,
                "expires_at": expires_at,
                "created_at": datetime.now(timezone.utc),
            }
        },
        upsert=True,
    )
    send_login_otp_email(payload.email.lower(), otp_code, settings.login_otp_expire_minutes)
    return {"message": f"OTP sent to {payload.email.lower()}", "expires_in_minutes": settings.login_otp_expire_minutes}


@router.post("/register/verify")
async def verify_register_otp(payload: UserRegisterVerify, db=Depends(get_database)):
    record = await db.registration_otps.find_one({"email": payload.email.lower()})
    if not record:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="OTP not requested")
    if "expires_at" not in record:
        await db.registration_otps.delete_one({"_id": record["_id"]})
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="OTP expired")
    expires_at = _as_utc(record["expires_at"])
    if expires_at < datetime.now(timezone.utc):
        await db.registration_otps.delete_one({"_id": record["_id"]})
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="OTP expired")
    if record["otp_code"] != payload.otp.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid OTP")

    existing = await db.users.find_one({"email": payload.email.lower()})
    if existing:
        await db.registration_otps.delete_one({"_id": record["_id"]})
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

    document = {
        "name": record["name"],
        "email": record["email"],
        "password_hash": record["password_hash"],
        "created_at": datetime.now(timezone.utc),
    }
    result = await db.users.insert_one(document)
    await db.registration_otps.delete_one({"_id": record["_id"]})
    user = await db.users.find_one({"_id": result.inserted_id})
    user_out = stringify_id(user)
    return _build_auth_response(user_out)


@router.post("/login")
async def login(payload: UserLogin, db=Depends(get_database)):
    user = await db.users.find_one({"email": payload.email.lower()})
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    if not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    user_out = stringify_id(user)
    return _build_auth_response(user_out)
