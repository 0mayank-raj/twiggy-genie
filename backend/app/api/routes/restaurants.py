from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Restaurant
from app.schemas import RestaurantResponse
from app.core.dependencies import get_current_user

router = APIRouter(
    prefix="/api/restaurants",
    tags=["Restaurants"]
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/", response_model=list[RestaurantResponse])
def search_restaurants(
    city: str,
    cuisine: str = None,
    min_rating: float = 0,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    query = db.query(Restaurant).filter(
        Restaurant.city.ilike(city),
        Restaurant.is_open == True
    )

    if cuisine:
        query = query.filter(Restaurant.cuisine.ilike(cuisine))

    if min_rating > 0:
        query = query.filter(Restaurant.rating >= min_rating)

    return query.all()