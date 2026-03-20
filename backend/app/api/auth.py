from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_db
from app.models.user import User, UserProfile
from app.schemas.core import AuthResponse, LoginRequest, SignupRequest


router = APIRouter()


@router.post("/signup", response_model=AuthResponse)
async def signup(payload: SignupRequest, db: AsyncSession = Depends(get_db)):
    existing = (await db.execute(select(User).where(User.email == payload.email))).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already exists")

    role = "admin" if payload.role == "admin" else "user"
    user = User(email=payload.email, password_hash=hash_password(payload.password), role=role)
    db.add(user)
    await db.flush()

    db.add(UserProfile(user_id=user.id, display_name=payload.email.split("@")[0]))
    await db.commit()

    token = create_access_token(user.id, user.role)
    return AuthResponse(access_token=token, user_id=user.id, role=user.role)


@router.post("/login", response_model=AuthResponse)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)):
    user = (await db.execute(select(User).where(User.email == payload.email))).scalar_one_or_none()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    user.last_active_at = datetime.utcnow()
    await db.commit()

    token = create_access_token(user.id, user.role)
    return AuthResponse(access_token=token, user_id=user.id, role=user.role)
