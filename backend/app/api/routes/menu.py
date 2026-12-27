from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Restaurant, Dish
from app.schemas import DishResponse
from app.core.dependencies import get_current_user

router = APIRouter(
    prefix="/api/restaurants",
    tags=["Menu"]
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/{restaurant_id}/menu", response_model=list[DishResponse])
def get_menu(
    restaurant_id: str,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id
    ).first()

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    dishes = db.query(Dish).filter(
        Dish.restaurant_id == restaurant_id
    ).all()

    return dishes