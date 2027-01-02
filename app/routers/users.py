from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import CurrentUser, DbSession
from app.database import get_db
from app.models import User
from app.schemas import Token, UserCreate, UserPrivate
from app.security import create_access_token, hash_password, verify_password

router = APIRouter()


DUMMY_PASSWORD_HASH = hash_password("timing-attack-protection")


@router.post("", response_model=UserPrivate, status_code=status.HTTP_201_CREATED)
async def register_user(user_in: UserCreate, db: DbSession) -> User:
    result = await db.execute(
        select(User).where(or_(User.username == user_in.username, User.email == user_in.email)),
    )
    if result.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email is already registered",
        )

    user = User(
        username=user_in.username,
        email=user_in.email,
        password_hash=hash_password(user_in.password),
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email is already registered",
        ) from None
    await db.refresh(user)
    return user


@router.post("/token", response_model=Token)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: DbSession,                                                  
) -> Token:
    email = form_data.username.strip().lower()
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalars().first()

    stored_hash = user.password_hash if user else DUMMY_PASSWORD_HASH
    password_is_valid = verify_password(form_data.password, stored_hash)

    if user is None or not password_is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return Token(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserPrivate)
async def read_current_user(current_user: CurrentUser) -> User:
    return current_user