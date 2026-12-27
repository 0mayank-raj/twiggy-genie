from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, get_current_user
from app.models import Cart, CartItem, Dish, UserProfile, Confirmation
from app.schemas import AddToCartRequest, CartResponse

router = APIRouter(prefix="/api/cart", tags=["Cart"])


def invalidate_confirmations(db: Session, cart_id: int):
    """Expire every unused preview as soon as its cart is modified."""
    from datetime import datetime, timezone
    db.query(Confirmation).filter(
        Confirmation.cart_id == cart_id,
        Confirmation.used_at.is_(None)
    ).update({Confirmation.expires_at: datetime.now(timezone.utc)}, synchronize_session=False)



@router.post("/items", response_model=CartResponse)
def add_to_cart(
    request: AddToCartRequest,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    # Get user's profile
    profile = db.query(UserProfile).filter(
        UserProfile.user_id == user.id
    ).first()

    if not profile:
        raise HTTPException(status_code=404, detail="User profile not found")

    # Find requested dish
    dish = db.query(Dish).filter(Dish.id == request.dish_id).first()

    if not dish:
        raise HTTPException(status_code=404, detail="Dish not found")

    # Dietary restrictions
    allowed_types = {
        "veg": ["veg"],
        "jain": ["veg"],
        "eggetarian": ["veg", "egg"],
        "nonveg": ["veg", "egg", "nonveg"]
    }

    if dish.veg_type not in allowed_types[profile.diet]:
        raise HTTPException(status_code=400, detail="Dish does not match your diet")

    if profile.diet == "jain" and not dish.jain_friendly:
        raise HTTPException(status_code=400, detail="Dish is not Jain-friendly")

    # Allergen restrictions
    if set(dish.allergens or []) & set(profile.allergens or []):
        raise HTTPException(status_code=400, detail="Dish contains restricted allergens")

    # Find or create active cart
    cart = db.query(Cart).filter(
        Cart.user_id == user.id,
        Cart.status == "active"
    ).first()

    if not cart:
        cart = Cart(user_id=user.id, status="active")
        db.add(cart)
        db.flush()

    # Prevent mixing dishes from different restaurants
    for item in cart.items:
        existing_dish = db.query(Dish).filter(
            Dish.id == item.dish_id
        ).first()

        if existing_dish.restaurant_id != dish.restaurant_id:
            raise HTTPException(
                status_code=400,
                detail="You can only order from one restaurant per cart"
            )

    # Calculate updated cart total
    current_total = sum(
        item.quantity * item.unit_price for item in cart.items
    )

    existing_item = next(
        (item for item in cart.items if item.dish_id == dish.id),
        None
    )

    if existing_item:
        new_total = current_total + (request.quantity * dish.price)
    else:
        new_total = current_total + (request.quantity * dish.price)

    if new_total > profile.budget:
        raise HTTPException(
            status_code=400,
            detail=f"Cart exceeds your budget of ₹{profile.budget}"
        )

    # Add item or update quantity
    if existing_item:
        existing_item.quantity += request.quantity
    else:
        cart.items.append(
            CartItem(
                dish_id=dish.id,
                quantity=request.quantity,
                unit_price=dish.price
            )
        )

    invalidate_confirmations(db, cart.id)
    db.commit()
    db.refresh(cart)

    return cart

@router.get("/", response_model=CartResponse)
def view_cart(
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    cart = db.query(Cart).filter(
        Cart.user_id == user.id,
        Cart.status == "active"
    ).first()

    if not cart:
        raise HTTPException(
            status_code=404,
            detail="No active cart found"
        )

    return cart

@router.patch("/items/{item_id}")
def update_cart_item(
    item_id: int,
    quantity: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    if quantity < 1:
        raise HTTPException(status_code=400, detail="Quantity must be at least 1")

    cart = db.query(Cart).filter(
        Cart.user_id == user.id,
        Cart.status == "active"
    ).first()

    if not cart:
        raise HTTPException(status_code=404, detail="Cart not found")

    item = db.query(CartItem).filter(
        CartItem.id == item_id,
        CartItem.cart_id == cart.id
    ).first()

    if not item:
        raise HTTPException(status_code=404, detail="Cart item not found")

    profile = db.query(UserProfile).filter(
        UserProfile.user_id == user.id
    ).first()

    total = sum(
        i.quantity * i.unit_price for i in cart.items
    )

    new_total = total - (item.quantity * item.unit_price) + (quantity * item.unit_price)

    if new_total > profile.budget:
        raise HTTPException(status_code=400, detail="Cart exceeds your budget")

    item.quantity = quantity
    invalidate_confirmations(db, cart.id)
    db.commit()

    return {"message": "Cart item updated", "quantity": quantity}

@router.delete("/items/{item_id}")
def remove_cart_item(
    item_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    cart = db.query(Cart).filter(
        Cart.user_id == user.id,
        Cart.status == "active"
    ).first()

    if not cart:
        raise HTTPException(status_code=404, detail="Cart not found")

    item = db.query(CartItem).filter(
        CartItem.id == item_id,
        CartItem.cart_id == cart.id
    ).first()

    if not item:
        raise HTTPException(status_code=404, detail="Cart item not found")

    db.delete(item)
    invalidate_confirmations(db, cart.id)
    db.commit()

    return {"message": "Item removed successfully"}