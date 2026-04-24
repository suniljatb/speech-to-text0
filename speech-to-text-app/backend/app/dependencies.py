from fastapi import Depends, Header, HTTPException, status

from app.config import get_settings
from app.database import get_database
from app.services.security import decode_token
from app.utils.object_id import parse_object_id, stringify_id

settings = get_settings()


async def get_current_user(authorization: str = Header(...), db=Depends(get_database)):
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authorization header")
    token = authorization.split(" ", 1)[1]
    try:
        user_id = decode_token(token)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token") from exc
    user = await db.users.find_one({"_id": parse_object_id(user_id)})
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return stringify_id(user)


async def verify_developer_api_key(x_api_key: str = Header(...)):
    if x_api_key != settings.developer_api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")
    return True


async def verify_internal_token(x_internal_token: str = Header(...)):
    if x_internal_token != settings.internal_service_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid internal token")
    return True
