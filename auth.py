from datetime import datetime, timedelta, timezone
from typing import Optional, List, cast
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from conf.config import settings
from database import get_db
from models import User, Role
from schemas import UserResponse
from services.cache import redis_client
import json


SECRET_KEY = settings.secret_key
ALGORITHM = settings.algorithm
RESET_PASSWORD_EXPIRATION_MINUTES = 30
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/login")


def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password):
    return pwd_context.hash(password)


SECRET_KEY = settings.secret_key
ALGORITHM = settings.algorithm


def create_access_token(data: dict, expires_delta: Optional[float] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + timedelta(seconds=expires_delta)
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update(
        {"iat": datetime.now(timezone.utc), "exp": expire, "scope": "access_token"}
    )
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


async def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(
            token, settings.secret_key, algorithms=[settings.algorithm]
        )

        user_id_raw = payload.get("id")

        if user_id_raw is None:
            raise credentials_exception

        user_id: int = cast(int, user_id_raw)

    except JWTError:
        raise credentials_exception

    if redis_client:
        cached_user_json_raw = redis_client.get(f"user:{user_id}")

        if cached_user_json_raw:
            cached_user_json: str = cast(str, cached_user_json_raw)
            user_data = json.loads(cached_user_json)
            user = User(**user_data)

            if not user.confirmed:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Email not confirmed",
                )
            return user

    user = db.query(User).filter(User.id == user_id).first()

    if user is None:
        raise credentials_exception

    confirmed_status = cast(bool, user.confirmed)

    if not confirmed_status:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Email not confirmed"
        )

    if redis_client:
        try:
            user_data_json = UserResponse.from_orm(user).json()
            redis_client.set(f"user:{user.id}", user_data_json, ex=3600)
        except Exception as e:
            print(f"Error refreshing cache for user {user.id}: {e}")

    return user


def create_email_token(data: dict) -> str:
    to_encode = data.copy()

    expire = datetime.now(timezone.utc) + timedelta(days=1)

    to_encode.update(
        {"iat": datetime.now(timezone.utc), "exp": expire, "scope": "email_token"}
    )
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def decode_email_token(token: str) -> Optional[str]:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])

        if payload.get("scope") == "email_token":
            email = payload.get("sub")
            return cast(str, email) if email else None

        return None

    except JWTError:
        return None


def allowed_roles(roles: List[Role]):
    async def wrapper(current_user: User = Depends(get_current_user)):
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Operation forbidden: insufficient privileges",
            )
        return current_user

    return wrapper


def create_reset_password_token(data: dict) -> str:
    """Генерує JWT-токен для скидання пароля (TTL: 30 хвилин)."""
    to_encode = data.copy()

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=RESET_PASSWORD_EXPIRATION_MINUTES
    )

    to_encode.update(
        {
            "iat": datetime.now(timezone.utc),
            "exp": expire,
            "scope": "reset_password",
        }
    )

    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def verify_reset_password_token(token: str) -> Optional[str]:
    """
    Перевіряє JWT-токен скидання пароля та повертає email.
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        scope = payload.get("scope")

        if scope != "reset_password":
            raise JWTError("Invalid token scope")

        email_raw = payload.get("sub")

        if email_raw is None:
            raise JWTError("Invalid token payload: Missing subject")

        return cast(str, email_raw)

    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired reset token",
        )
