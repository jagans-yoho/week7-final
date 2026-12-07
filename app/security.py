from datetime import datetime, timedelta, timezone
from fastapi import Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.database import get_raw_db

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")


def hash_password(password: str) -> str:
  return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
  return pwd_context.verify(plain, hashed)


def create_access_token(
    sub: str,
    user_id: int,
    tenant_id: int,
    role: str = "member",
    expires_minutes: int = 60,
) -> str:
  expire = datetime.now(timezone.utc) + timedelta(minutes=expires_minutes)
  payload = {
      "sub": sub,
      "user_id": user_id,
      "tenant_id": tenant_id,
      "role": role,
      "exp": expire,
  }
  return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def get_current_user(request: Request, token: str = Depends(oauth2_scheme)) -> dict:
  try:
    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    sub = payload.get("sub")
    tenant_id = payload.get("tenant_id")
    user_id = payload.get("user_id")
    role = payload.get("role", "member")
    if sub is None or tenant_id is None or user_id is None:
      raise HTTPException(status_code=401, detail="Invalid token claims")

    user_ctx = {
        "sub": sub,
        "user_id": int(user_id),
        "tenant_id": int(tenant_id),
        "role": role,
    }
    request.state.user_id = user_ctx["user_id"]
    request.state.tenant_id = user_ctx["tenant_id"]
    return user_ctx
  except JWTError:
    raise HTTPException(status_code=401, detail="Missing, expired, or tampered token")


def require_admin(current_user: dict = Depends(get_current_user)) -> dict:
  if current_user.get("role") != "admin":
    raise HTTPException(status_code=403, detail="Forbidden: admin role required")
  return current_user


async def get_tenant_db(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_raw_db),
):
  await db.execute(text(f"SET LOCAL app.tenant_id = '{current_user['tenant_id']}'"))
  yield db