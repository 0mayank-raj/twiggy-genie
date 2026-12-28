from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from passlib.context import CryptContext

from app.database import SessionLocal
from app.models import User, UserProfile
from app.schemas import (
    UserProfileCreate,
    RegisterRequest,
    LoginRequest,
    AuthResponse
)
from app.core.security import create_access_token

router = APIRouter(prefix="/api", tags=["Authentication"])

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# REGISTER
@router.post("/auth/register", response_model=AuthResponse)
def register(
    data: RegisterRequest,
    db: Session = Depends(get_db)
):
    email = data.email.strip().lower()

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists"
        )

    # Ensure bcrypt's 72-byte limit is respected.
    if len(data.password.encode("utf-8")) > 72:
        raise HTTPException(
            status_code=400,
            detail="Password must not exceed 72 bytes"
        )

    try:
        user = User(
            email=email,
            hashed_password=pwd_context.hash(data.password)
        )

        db.add(user)
        db.flush()

        profile = UserProfile(
            user_id=user.id,
            diet=data.diet,
            allergens=data.allergens,
            city=data.city,
            budget=data.budget
        )

        db.add(profile)
        db.commit()
        db.refresh(user)

        token = create_access_token(user.id)

        return {"token": token}

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists"
        )

    except Exception:
        db.rollback()
        raise


# LOGIN
@router.post("/auth/login", response_model=AuthResponse)
def login(
    data: LoginRequest,
    db: Session = Depends(get_db)
):
    email = data.email.strip().lower()

    user = db.query(User).filter(
        User.email == email
    ).first()

    if (
        not user
        or not user.hashed_password
        or not pwd_context.verify(
            data.password,
            user.hashed_password
        )
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    token = create_access_token(user.id)

    return {"token": token}


# EXISTING ANONYMOUS TEST AUTHENTICATION
@router.post("/eval/token")
def create_user_token(
    profile: UserProfileCreate,
    db: Session = Depends(get_db)
):
    try:
        user = User()
        db.add(user)
        db.flush()

        user_profile = UserProfile(
            user_id=user.id,
            diet=profile.diet,
            allergens=profile.allergens,
            city=profile.city,
            budget=profile.budget
        )

        db.add(user_profile)
        db.commit()

        token = create_access_token(user.id)

        return {"token": token}

    except Exception:
        db.rollback()
        raise