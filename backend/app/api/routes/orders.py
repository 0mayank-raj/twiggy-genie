from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, get_current_user
from app.models import Cart, CartItem, Dish, Restaurant, UserProfile, Order, OrderItem, Confirmation
from app.schemas import OrderPreviewRequest, OrderPreviewResponse, PlaceOrderRequest, OrderResponse
from app.services.order_logic import ORDER_STAGES, CITY_CENTRES, haversine_km

router = APIRouter(prefix="/api/orders", tags=["Orders"])
def estimate_delivery(db: Session, items, city: str):
    prep = 0
    restaurant = None
    for item in items:
        dish = db.query(Dish).filter(Dish.id == item.dish_id).first()
        if not dish:
            raise HTTPException(400, f"Dish {item.dish_id} no longer exists")
        prep = max(prep, int(dish.prep_minutes or 0))
        restaurant = db.query(Restaurant).filter(Restaurant.id == dish.restaurant_id).first()
    if not restaurant:
        raise HTTPException(400, "Restaurant not found")
    centre = CITY_CENTRES.get((city or "").strip().lower())
    if not centre:
        raise HTTPException(400, "Delivery city is not supported for ETA calculation")
    distance = haversine_km(restaurant.lat, restaurant.lng, *centre)
    travel = max(10, round(distance / 25 * 60))  # 25 km/h urban average, minimum 10 min
    return prep + travel, round(distance, 2)

def validate_delivery_location(db: Session, items, delivery_address: str):
    address = delivery_address.strip().lower()

    if not address:
        raise HTTPException(400, "Delivery address is required")

    restaurants = set()

    for item in items:
        dish = db.query(Dish).filter(Dish.id == item.dish_id).first()
        if not dish:
            raise HTTPException(400, f"Dish {item.dish_id} no longer exists")

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == dish.restaurant_id
        ).first()

        if not restaurant:
            raise HTTPException(400, "Restaurant not found")

        restaurants.add(restaurant)

    if len(restaurants) != 1:
        raise HTTPException(400, "Cart must contain dishes from one restaurant")

    restaurant = next(iter(restaurants))

    supported_cities = CITY_CENTRES.keys()
    matched_cities = [
        city for city in supported_cities
        if city in address
    ]

    if not matched_cities:
        raise HTTPException(
            400,
            "Please include a supported delivery city in your address"
        )

    if restaurant.city.strip().lower() not in matched_cities:
        raise HTTPException(
            400,
            f"This restaurant is in {restaurant.city}. "
            f"It cannot deliver to the city in your address."
        )

    return restaurant.city


def validate_cart(db: Session, user, items, profile):
    if not profile:
        raise HTTPException(400, "User profile not found")
    allowed = {"veg": ["veg"], "jain": ["veg"], "eggetarian": ["veg", "egg"], "nonveg": ["veg", "egg", "nonveg"]}
    total = 0.0
    restaurant_ids = set()
    for item in items:
        dish = db.query(Dish).filter(Dish.id == item.dish_id).first()
        if not dish:
            raise HTTPException(400, f"Dish {item.dish_id} no longer exists")
        if dish.veg_type not in allowed.get(profile.diet, []):
            raise HTTPException(400, f"Dish {dish.name} violates your diet preference")
        if profile.diet == "jain" and not dish.jain_friendly:
            raise HTTPException(400, f"Dish {dish.name} is not Jain-friendly")
        restricted = {str(x).strip().lower() for x in (profile.allergens or [])}
        dish_allergens = {str(x).strip().lower() for x in (dish.allergens or [])}
        if restricted & dish_allergens:
            raise HTTPException(400, f"Dish {dish.name} contains a restricted allergen")
        restaurant = db.query(Restaurant).filter(Restaurant.id == dish.restaurant_id).first()
        if not restaurant or not restaurant.is_open:
            raise HTTPException(400, f"Restaurant for {dish.name} is closed or unavailable")
        restaurant_ids.add(restaurant.id)
        # Re-read current menu price rather than trusting a stale cart price.
        if abs(float(item.unit_price) - float(dish.price)) > 0.001:
            raise HTTPException(400, f"Price changed for {dish.name}. Please update your cart")
        total += item.quantity * dish.price
    if len(restaurant_ids) > 1:
        raise HTTPException(400, "You can only order from one restaurant per cart")
    if total > float(profile.budget or 0):
        raise HTTPException(400, f"Cart exceeds your budget of ₹{profile.budget}")
    return round(total, 2)


@router.post("/preview", response_model=OrderPreviewResponse)
def preview_order(request: OrderPreviewRequest, db: Session = Depends(get_db), user=Depends(get_current_user)):
    cart = db.query(Cart).filter(Cart.user_id == user.id, Cart.status == "active").first()
    if not cart:
        raise HTTPException(404, "Active cart not found")
    items = db.query(CartItem).filter(CartItem.cart_id == cart.id).all()
    if not items:
        raise HTTPException(400, "Cart is empty")
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    total = validate_cart(db, user, items, profile)
    delivery_city = validate_delivery_location(
        db, items, request.delivery_address
    )
    eta, distance = estimate_delivery(db, items, delivery_city)
    snapshot_items = [{"dish_id": i.dish_id, "quantity": i.quantity, "unit_price": i.unit_price} for i in items]
    snapshot = {"items": snapshot_items, "total_amount": total, "delivery_address": request.delivery_address,
                "eta_minutes": eta, "distance_km": distance}
    confirmation = Confirmation(user_id=user.id, cart_id=cart.id, cart_snapshot=snapshot,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=10))
    db.add(confirmation); db.commit(); db.refresh(confirmation)
    return {"cart_id": cart.id, "items": items, "total_amount": total, "delivery_address": request.delivery_address,
            "confirmation_id": confirmation.id, "expires_in_minutes": 10, "eta_minutes": eta, "distance_km": distance}


@router.post("/place", response_model=OrderResponse)
def place_order(request: PlaceOrderRequest, db: Session = Depends(get_db), user=Depends(get_current_user)):
    confirmation = db.query(Confirmation).filter(Confirmation.id == request.confirmation_id,
        Confirmation.user_id == user.id).with_for_update().first()
    if not confirmation:
        raise HTTPException(404, "Invalid confirmation ID")
    now = datetime.now(timezone.utc)
    expires = confirmation.expires_at if confirmation.expires_at.tzinfo else confirmation.expires_at.replace(tzinfo=timezone.utc)
    if confirmation.used_at:
        raise HTTPException(400, "Confirmation already used")
    if expires <= now:
        raise HTTPException(400, "Confirmation expired or invalidated. Preview again")
    cart = db.query(Cart).filter(Cart.id == confirmation.cart_id, Cart.user_id == user.id, Cart.status == "active").first()
    if not cart:
        raise HTTPException(400, "Cart is no longer active")
    items = db.query(CartItem).filter(CartItem.cart_id == cart.id).all()
    snapshot = confirmation.cart_snapshot
    current = [{"dish_id": i.dish_id, "quantity": i.quantity, "unit_price": i.unit_price} for i in items]
    if current != snapshot["items"]:
        raise HTTPException(400, "Cart changed. Please preview again")
    if request.delivery_address.strip() != snapshot["delivery_address"]:
        raise HTTPException(400, "Delivery address changed. Preview again")
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    total = validate_cart(db, user, items, profile)
    delivery_city = validate_delivery_location(
        db, items, request.delivery_address
    )
    eta, distance = estimate_delivery(db, items, delivery_city)
    if abs(total - float(snapshot["total_amount"])) > 0.001:
        raise HTTPException(400, "Order total changed. Please preview again")
    order = Order(user_id=user.id, status="PLACED", total_amount=total,
        delivery_address=request.delivery_address.strip(), eta_minutes=eta, distance_km=distance)
    db.add(order); db.flush()
    for item in items:
        db.add(OrderItem(order_id=order.id, dish_id=item.dish_id, quantity=item.quantity, unit_price=item.unit_price))
    confirmation.used_at = now
    cart.status = "ordered"
    db.commit(); db.refresh(order)
    return order

@router.get("/history")
def order_history(
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    orders = (
        db.query(Order)
        .filter(Order.user_id == user.id)
        .order_by(Order.created_at.desc())
        .all()
    )

    result = []

    for order in orders:
        items = (
            db.query(OrderItem, Dish)
            .join(Dish, OrderItem.dish_id == Dish.id)
            .filter(OrderItem.order_id == order.id)
            .all()
        )

        result.append({
            "id": order.id,
            "status": order.status,
            "total_amount": float(order.total_amount),
            "delivery_address": order.delivery_address,
            "created_at": order.created_at.isoformat(),
            "eta_minutes": order.eta_minutes,
            "distance_km": order.distance_km,
            "items": [
                {
                    "dish_id": item.dish_id,
                    "dish_name": dish.name,
                    "quantity": item.quantity,
                    "unit_price": float(item.unit_price)
                }
                for item, dish in items
            ]
        })

    return result

@router.get("/{order_id}", response_model=OrderResponse)
def track_order(order_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    order = db.query(Order).filter(Order.id == order_id, Order.user_id == user.id).first()
    if not order:
        raise HTTPException(404, "Order not found")
    return order


@router.post("/{order_id}/advance", response_model=OrderResponse)
def advance_order(order_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    """Development lifecycle simulator: advances exactly one valid stage per call."""
    order = db.query(Order).filter(Order.id == order_id, Order.user_id == user.id).with_for_update().first()
    if not order:
        raise HTTPException(404, "Order not found")
    if order.status in ("CANCELLED", "DELIVERED"):
        raise HTTPException(400, f"Cannot advance an order in {order.status} state")
    index = ORDER_STAGES.index(order.status) if order.status in ORDER_STAGES else -1
    if index < 0 or index >= len(ORDER_STAGES)-1:
        raise HTTPException(400, "Invalid order lifecycle state")
    order.status = ORDER_STAGES[index+1]
    db.commit(); db.refresh(order)
    return order


@router.post("/{order_id}/cancel")
def cancel_order(order_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    order = db.query(Order).filter(Order.id == order_id, Order.user_id == user.id).with_for_update().first()
    if not order:
        raise HTTPException(404, "Order not found")
    if order.status not in ("PLACED", "ACCEPTED"):
        raise HTTPException(400, "Order can only be cancelled while PLACED or ACCEPTED")
    order.status = "CANCELLED"
    db.commit()
    return {"message": "Order cancelled successfully", "order_id": order.id, "status": order.status}
