from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.routes.auth import router as auth_router
from app.api.routes.restaurants import router as restaurant_router
from app.api.routes.menu import router as menu_router
from app.api.routes.cart import router as cart_router
from app.api.routes.orders import router as orders_router

from app.core.dependencies import get_current_user, get_db
from app.models import User, UserProfile


app = FastAPI(
    title="Twiggy Genie API",
    description="Food ordering API powered by AI and MCP",
    version="1.0.0"
)

# Register routers
app.include_router(auth_router)
app.include_router(restaurant_router)
app.include_router(menu_router)
app.include_router(cart_router)
app.include_router(orders_router)


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/api/me")
def get_my_profile(user: User = Depends(get_current_user)):
    return {"user_id": user.id}


@app.get("/api/profile")
def get_user_profile(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = db.query(UserProfile).filter(
        UserProfile.user_id == user.id
    ).first()

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="User profile not found"
        )

    return {
        "user_id": user.id,
        "diet": profile.diet,
        "allergens": profile.allergens or [],
        "city": profile.city,
        "budget": profile.budget
    }