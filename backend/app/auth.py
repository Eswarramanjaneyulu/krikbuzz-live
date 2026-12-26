
import os
from datetime import datetime, timedelta, timezone

from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from .database import get_db
from .models import User


# JWT Configuration
SECRET = os.getenv("JWT_SECRET", "dev-only-change-me")
ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "10080"))

pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer = HTTPBearer(auto_error=False)


# Password Hashing
def hash_password(password: str) -> str:
    return pwd.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return pwd.verify(password, hashed)


# Create JWT Token
def create_token(user: User) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user.id),
        "role": user.role,
        "exp": expire
    }

    return jwt.encode(
        payload,
        SECRET,
        algorithm=ALGORITHM
    )


# Authenticate User
def current_user(
    creds: HTTPAuthorizationCredentials = Depends(bearer),
    db: Session = Depends(get_db)
):
    if creds is None:
        raise HTTPException(
            status_code=401,
            detail="Bearer token required"
        )

    try:
        payload = jwt.decode(
            creds.credentials,
            SECRET,
            algorithms=[ALGORITHM]
        )

        user_id = int(payload["sub"])
        user = db.get(User, user_id)

    except (JWTError, ValueError, KeyError, TypeError):
        user = None

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    return user


# Admin Authentication
def admin_user(user: User = Depends(current_user)):
    if user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin role required"
        )

    return user
