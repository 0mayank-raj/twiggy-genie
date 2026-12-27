from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import User, UserProfile
from app.schemas import UserProfileCreate
from app.core.security import create_access_token

router = APIRouter(prefix="/api/eval", tags=["Authentication"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/token")
def create_user_token(
    profile: UserProfileCreate,
    db: Session = Depends(get_db)
):
    try:
        # Create a new user
        user = User()
        db.add(user)
        db.flush()

        # Save user profile
        user_profile = UserProfile(
            user_id=user.id,
            diet=profile.diet,
            allergens=profile.allergens,
            city=profile.city,
            budget=profile.budget
        )

        db.add(user_profile)
        db.commit()

        # Generate authentication token
        token = create_access_token(user.id)

        return {"token": token}

    except Exception:
        db.rollback()
        raise

