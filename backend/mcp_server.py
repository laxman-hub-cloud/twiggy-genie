from contextvars import ContextVar

from mcp.server import MCPServer
from fastapi import HTTPException
from starlette.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from auth import get_user_from_token
from models import CartAdd, OrderPlace

import commerce


mcp = MCPServer("Twiggy Genie")

current_user = ContextVar(
    "mcp_current_user",
    default=None
)


def require_user():

    user = current_user.get()

    if user is None:
        raise ValueError("Authentication required")

    return user


class MCPAuthMiddleware:

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope["headers"])

        authorization = headers.get(
            b"authorization", b""
        ).decode("latin-1")

        scheme, _, token = authorization.partition(" ")

        if scheme.lower() != "bearer" or not token:

            response = JSONResponse(
                {"detail": "Bearer token required"},
                status_code=401,
                headers={"WWW-Authenticate": "Bearer"}
            )

            await response(scope, receive, send)
            return

        try:
            user = await run_in_threadpool(
                get_user_from_token, token
            )

            if not user:
                raise HTTPException(401, "Invalid token")

        except HTTPException:

            response = JSONResponse(
                {"detail": "Invalid or expired token"},
                status_code=401,
                headers={"WWW-Authenticate": "Bearer"}
            )

            await response(scope, receive, send)
            return

        context_token = current_user.set(user)

        try:
            await self.app(scope, receive, send)

        finally:
            current_user.reset(context_token)


def execute_tool(function, **kwargs):

    try:
        return function(
            user=require_user(),
            **kwargs
        )

    except HTTPException as error:

        return {
            "success": False,
            "error": str(error.detail),
            "status_code": error.status_code
        }

@mcp.tool()
def search_restaurants(
    cuisine: str | None = None,
    name: str | None = None,
    dish_name: str | None = None,
    max_price: float | None = None,
    min_rating: float = 0,
    max_eta: int | None = None,
    min_spice: int = 0,
    max_spice: int = 5,
    veg_only: bool = False,
    limit: int = 10
) -> dict:
    """Search open restaurants in the user's city.
    Respects dietary preferences and allergens.
    Prices are in INR and ETA is in minutes.
    """

    if max_price is not None and max_price <= 0:
        raise ValueError("Invalid maximum price")

    if not 0 <= min_rating <= 5:
        raise ValueError("Rating must be between 0 and 5")

    if not 0 <= min_spice <= max_spice <= 5:
        raise ValueError("Invalid spice range")

    if max_eta is not None and max_eta <= 0:
        raise ValueError("Invalid ETA")

    if not 1 <= limit <= 120:
        raise ValueError("Invalid limit")

    return execute_tool(
        commerce.search_restaurants,
        cuisine=cuisine,
        name=name,
        dish_name=dish_name,
        max_price=max_price,
        min_rating=min_rating,
        max_eta=max_eta,
        min_spice=min_spice,
        max_spice=max_spice,
        veg_only=veg_only,
        limit=limit
    )

@mcp.tool()
def get_menu(restaurant_id: str) -> dict:
    """Get safe menu items from a restaurant.
    Use the restaurant ID returned by search.
    """

    return execute_tool(
        commerce.get_menu,
        restaurant_id=restaurant_id,
        safe_only=True
    )

@mcp.tool()
def add_to_cart(
    dish_id: str,
    quantity: int = 1
) -> dict:
    """Add a dish to the authenticated user's cart.
    Use a valid dish ID from search or menu results.
    """

    return execute_tool(
        commerce.add_to_cart,
        data=CartAdd(
            dish_id=dish_id,
            quantity=quantity
        )
    )

@mcp.tool()
def view_cart() -> dict:
    """View the user's current cart and total price."""

    return execute_tool(
        commerce.view_cart
    )

@mcp.tool()
def preview_order() -> dict:
    """Preview the cart before placing an order.
    Returns a confirmation ID, total and delivery ETA.
    Always show the preview and wait for user approval.
    """

    return execute_tool(
        commerce.preview_order
    )

@mcp.tool()
def place_order(
    confirmation_id: str,
    confirmed: bool = False,
    extra_confirmed: bool = False
) -> dict:
    """Place an order only after explicit user approval.
    Requires a valid confirmation ID from preview_order.
    Orders above INR 2000 require additional approval.
    Never assume or fabricate user confirmation.
    """

    return execute_tool(
        commerce.place_order,
        data=OrderPlace(
            confirmation_id=confirmation_id,
            confirmed=confirmed,
            extra_confirmed=extra_confirmed
        )
    )

@mcp.tool()
def track_order(order_id: str) -> dict:
    """Track the delivery status of the user's order."""

    return execute_tool(
        commerce.track_order,
        order_id=order_id
    )

@mcp.tool()
def cancel_order(order_id: str) -> dict:
    """Cancel an eligible order belonging to the user."""

    return execute_tool(
        commerce.cancel_order,
        order_id=order_id
    )

mcp_app = mcp.streamable_http_app(
    stateless_http=True,
    json_response=True
)

protected_mcp_app = MCPAuthMiddleware(mcp_app)