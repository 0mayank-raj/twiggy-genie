from pydantic import BaseModel, Field
from typing import Literal


class UserProfileCreate(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = Field(default_factory=list)
    city: str
    budget: float = Field(gt=0)

class RegisterRequest(UserProfileCreate):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=72)


class LoginRequest(BaseModel):
    email: str
    password: str


class AuthResponse(BaseModel):
    token: str
    token_type: str = "bearer"    

class RestaurantResponse(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    rating: float
    is_open: bool
    price_band: int

    class Config:
        from_attributes = True    

class DishResponse(BaseModel):
    id: str
    restaurant_id: str
    name: str
    veg_type: str
    jain_friendly: bool
    allergens: list[str]
    price: float
    prep_minutes: int
    rating: float

    class Config:
        from_attributes = True

class CartItemResponse(BaseModel):
    id: int
    dish_id: str
    quantity: int
    unit_price: float

    class Config:
        from_attributes = True


class CartResponse(BaseModel):
    id: int
    status: str
    items: list[CartItemResponse] = Field(default_factory=list)

    class Config:
        from_attributes = True     

class AddToCartRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1)

class OrderPreviewRequest(BaseModel):
    delivery_address: str = Field(min_length=5, max_length=255)


class OrderPreviewResponse(BaseModel):
    cart_id: int
    items: list[CartItemResponse]
    total_amount: float
    delivery_address: str
    confirmation_id: str
    expires_in_minutes: int
    eta_minutes: int
    distance_km: float


class PlaceOrderRequest(BaseModel):
    confirmation_id: str
    delivery_address: str


class OrderResponse(BaseModel):
    id: int
    status: str
    total_amount: float
    delivery_address: str
    eta_minutes: int
    distance_km: float

    class Config:
        from_attributes = True   