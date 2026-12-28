from contextvars import ContextVar
import uvicorn
import os

from starlette.types import ASGIApp, Scope, Receive, Send
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from mcp_server.api_client import api_request, current_token


mcp = FastMCP(
    "Twiggy Genie",
    stateless_http=True,
    transport_security=TransportSecuritySettings(
        allowed_hosts=[
            "twiggy-genie-mcp-bo29.onrender.com",
            "twiggy-genie-mcp-bo29.onrender.com:*"
        ]
    )
)


@mcp.tool()
async def search_restaurants(
    city: str,
    cuisine: str = "",
    min_rating: float = 0
) -> dict:
    params = {"city": city, "min_rating": min_rating}

    if cuisine:
        params["cuisine"] = cuisine

    return await api_request("GET", "/api/restaurants/", params=params)


@mcp.tool()
async def get_user_profile() -> dict:
    return await api_request("GET", "/api/profile")


@mcp.tool()
async def get_menu(restaurant_id: str) -> dict:
    profile = await api_request("GET", "/api/profile")

    if profile.get("error"):
        return profile

    menu = await api_request(
        "GET",
        f"/api/restaurants/{restaurant_id}/menu"
    )

    if isinstance(menu, dict) and menu.get("error"):
        return menu

    if not isinstance(menu, list):
        return {"error": "Unexpected menu response"}

    diet = (profile.get("diet") or "").lower()
    allergens = {
        x.lower() for x in (profile.get("allergens") or [])
    }

    safe_dishes = []

    for dish in menu:
        if diet in ["veg", "vegetarian"]:
            if dish.get("veg_type") != "veg":
                continue

        if diet == "jain" and not dish.get("jain_friendly"):
            continue

        dish_allergens = {
            x.lower() for x in (dish.get("allergens") or [])
        }

        if allergens.intersection(dish_allergens):
            continue

        safe_dishes.append(dish)

    return safe_dishes


@mcp.tool()
async def add_to_cart(dish_id: str, quantity: int = 1) -> dict:
    return await api_request(
        "POST",
        "/api/cart/items",
        json={"dish_id": dish_id, "quantity": quantity}
    )


@mcp.tool()
async def view_cart() -> dict:
    return await api_request("GET", "/api/cart/")


@mcp.tool()
async def preview_order(delivery_address: str) -> dict:
    return await api_request(
        "POST",
        "/api/orders/preview",
        json={"delivery_address": delivery_address}
    )


@mcp.tool()
async def place_order(
    confirmation_id: str,
    delivery_address: str
) -> dict:
    return await api_request(
        "POST",
        "/api/orders/place",
        json={
            "confirmation_id": confirmation_id,
            "delivery_address": delivery_address
        }
    )


@mcp.tool()
async def track_order(order_id: int) -> dict:
    return await api_request("GET", f"/api/orders/{order_id}")


@mcp.tool()
async def cancel_order(order_id: int) -> dict:
    return await api_request(
        "POST",
        f"/api/orders/{order_id}/cancel"
    )


class BearerAuthMiddleware:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send
    ):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))
        authorization = headers.get(
            b"authorization", b""
        ).decode()

        token = None

        if authorization.startswith("Bearer "):
            token = authorization[7:].strip()

        token_context = current_token.set(token)

        try:
            await self.app(scope, receive, send)
        finally:
            current_token.reset(token_context)


mcp_app = mcp.streamable_http_app()
app = BearerAuthMiddleware(mcp_app)


if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8001"))
    )