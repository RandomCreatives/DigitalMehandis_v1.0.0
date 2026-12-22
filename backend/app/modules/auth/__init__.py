from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from loguru import logger
from app.db.session import get_db
from app.db.models import User
from app.dependencies import get_current_user
from app.schemas.user import UserRegister, UserLogin, UserOut, TokenResponse
from app.core.security import hash_password, verify_password, create_access_token, create_refresh_token, decode_token

router = APIRouter(prefix="/auth", tags=["auth"])

SERVICE_UNAVAILABLE = "The service is temporarily unavailable. Please try again"


def _tokens_for(user: User) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(str(user.id)),
        refresh_token=create_refresh_token(str(user.id)),
    )


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(payload: UserRegister, db: AsyncSession = Depends(get_db)):
    try:
        existing = await db.execute(select(User).where(User.email == payload.email))
    except SQLAlchemyError:
        logger.exception("Database error while checking for an existing user")
        raise HTTPException(status_code=503, detail=SERVICE_UNAVAILABLE)

    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists. Please sign in instead",
        )

    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        organization=payload.organization,
        role=payload.role,
        email_verified=True,  # Phase 1: skip email verification flow
    )
    db.add(user)
    try:
        await db.commit()
        await db.refresh(user)
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists. Please sign in instead",
        )
    except SQLAlchemyError:
        await db.rollback()
        logger.exception("Database error while creating a user")
        raise HTTPException(status_code=503, detail=SERVICE_UNAVAILABLE)
    return user


@router.post("/login", response_model=TokenResponse)
async def login(payload: UserLogin, db: AsyncSession = Depends(get_db)):
    try:
        result = await db.execute(select(User).where(User.email == payload.email))
    except SQLAlchemyError:
        logger.exception("Database error while signing a user in")
        raise HTTPException(status_code=503, detail=SERVICE_UNAVAILABLE)

    user = result.scalar_one_or_none()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    return _tokens_for(user)


@router.get("/me", response_model=UserOut)
async def me(user: User = Depends(get_current_user)):
    return user


@router.post("/refresh-token", response_model=TokenResponse)
async def refresh_token(body: dict, db: AsyncSession = Depends(get_db)):
    token = body.get("refresh_token", "")
    payload = decode_token(token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Your session has expired. Please sign in again")

    try:
        user_id = payload["sub"]
        result = await db.execute(select(User).where(User.id == user_id))
    except SQLAlchemyError:
        logger.exception("Database error while refreshing a session")
        raise HTTPException(status_code=503, detail=SERVICE_UNAVAILABLE)

    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=401, detail="Your session has expired. Please sign in again")

    return _tokens_for(user)
