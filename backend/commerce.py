import math
import re
from uuid import uuid4
from datetime import timedelta

from database import client
from models import OrderPlace
from simulator import get_order_status
from datetime import datetime, timezone
from pymongo.errors import DuplicateKeyError

from models import CartAdd, CartUpdate
from guardrails import validate_dish
from fastapi import APIRouter, Depends, HTTPException, Query

from database import db
from auth import get_current_user
from guardrails import is_safe_dish

router = APIRouter(prefix="/api", tags=["Commerce"])

restaurants = db.restaurants
dishes = db.dishes

CITY_CENTERS = {
    "Bengaluru": (12.9716, 77.5946),
    "Mumbai": (19.0760, 72.8777),
    "Delhi": (28.6139, 77.2090),
    "Hyderabad": (17.3850, 78.4867),
    "Chennai": (13.0827, 80.2707),
    "Pune": (18.5204, 73.8567)
}


def distance_km(lat1, lng1, lat2, lng2):

    lat1, lng1, lat2, lng2 = map(
        math.radians,
        [lat1, lng1, lat2, lng2]
    )

    dlat = lat2 - lat1
    dlng = lng2 - lng1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlng / 2) ** 2
    )

    return 6371 * 2 * math.asin(
        math.sqrt(min(1, max(0, a)))
    )


def delivery_eta(restaurant, dish, profile):

    lat = profile.get("lat")
    lng = profile.get("lng")

    if lat is None or lng is None:
        lat, lng = CITY_CENTERS[profile["city"]]

    distance = distance_km(
        lat,
        lng,
        restaurant["lat"],
        restaurant["lng"]
    )

    travel_minutes = math.ceil(distance / 25 * 60)

    return dish["prep_minutes"] + travel_minutes


def safe_restaurant(restaurant):

    allowed_fields = [
        "id", "name", "city", "cuisine",
        "rating", "lat", "lng",
        "is_open", "open_hours", "price_band"
    ]

    return {
        key: restaurant[key]
        for key in allowed_fields
        if key in restaurant
    }


@router.get("/restaurants")
def search_restaurants(
    cuisine: str | None = None,
    name: str | None = None,
    dish_name: str | None = None,
    max_price: float | None = Query(None, gt=0),
    min_rating: float = Query(0, ge=0, le=5),
    max_eta: int | None = Query(None, gt=0),
    min_spice: int = Query(0, ge=0, le=5),
    max_spice: int = Query(5, ge=0, le=5),
    veg_only: bool = False,
    limit: int = Query(20, ge=1, le=120),
    user=Depends(get_current_user)
):

    profile = user["profile"]

    query = {
        "city": profile["city"],
        "is_open": True,
        "rating": {"$gte": min_rating}
    }

    if cuisine:
        query["cuisine"] = {
            "$regex": re.escape(cuisine),
            "$options": "i"
        }

    if name:
        query["name"] = {
            "$regex": re.escape(name),
            "$options": "i"
        }

    results = []

    for restaurant in restaurants.find(query, {"_id": 0}):

        dish_query = {
            "restaurant_id": restaurant["id"],
            "spice_level": {
                "$gte": min_spice,
                "$lte": max_spice
            }
        }

        if max_price is not None:
            dish_query["price"] = {"$lte": max_price}

        if veg_only:
            dish_query["veg_type"] = "veg"

        if dish_name:
            dish_query["name"] = {
                "$regex": re.escape(dish_name),
                "$options": "i"
            }

        matching_dishes = []

        for dish in dishes.find(dish_query, {"_id": 0}):

            if not is_safe_dish(dish, profile):
                continue

            eta = delivery_eta(restaurant, dish, profile)

            if max_eta is not None and eta > max_eta:
                continue

            dish["delivery_eta"] = eta

            matching_dishes.append(dish)

        if not matching_dishes:
            continue

        matching_dishes.sort(
            key=lambda d: (-d["rating"], d["price"])
        )

        result = safe_restaurant(restaurant)

        result["matching_dishes"] = matching_dishes[:10]

        result["min_price"] = min(
            d["price"] for d in matching_dishes
        )

        result["min_eta"] = min(
            d["delivery_eta"] for d in matching_dishes
        )

        results.append(result)

    results.sort(
        key=lambda r: (-r["rating"], r["min_eta"])
    )

    return {
        "count": len(results[:limit]),
        "restaurants": results[:limit]
    }


@router.get("/restaurants/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str,
    safe_only: bool = True,
    user=Depends(get_current_user)
):

    restaurant = restaurants.find_one(
        {"id": restaurant_id},
        {"_id": 0}
    )

    if not restaurant:
        raise HTTPException(404, "Restaurant not found")

    profile = user["profile"]

    menu = []

    for dish in dishes.find(
        {"restaurant_id": restaurant_id},
        {"_id": 0}
    ):

        safe = is_safe_dish(dish, profile)

        if safe_only and not safe:
            continue

        dish["safe_for_user"] = safe

        dish["delivery_eta"] = (
            delivery_eta(restaurant, dish, profile)
            if restaurant["city"] == profile["city"]
            else None
        )

        menu.append(dish)

    return {
        "restaurant": safe_restaurant(restaurant),
        "count": len(menu),
        "menu": menu
    }

carts = db.carts

carts.create_index("user_id", unique=True)


def get_cart_data(user_id):

    cart = carts.find_one(
        {"user_id": user_id},
        {"_id": 0}
    )

    if not cart:
        return {
            "user_id": user_id,
            "items": [],
            "item_count": 0,
            "total": 0
        }

    items = cart.get("items", [])

    total = sum(
        item["price"] * item["quantity"]
        for item in items
    )

    return {
        "user_id": user_id,
        "items": items,
        "item_count": sum(
            item["quantity"] for item in items
        ),
        "total": round(total, 2)
    }


def save_cart(user_id, items, version):

    result = carts.update_one(
        {
            "user_id": user_id,
            "version": version
        },
        {
            "$set": {
                "items": items,
                "updated_at": datetime.now(timezone.utc)
            },
            "$inc": {"version": 1}
        }
    )

    if result.matched_count == 0:
        raise HTTPException(
            409,
            "Cart changed. Please retry."
        )


def load_cart(user_id):

    try:
        carts.update_one(
            {"user_id": user_id},
            {
                "$setOnInsert": {
                    "items": [],
                    "version": 0
                }
            },
            upsert=True
        )
    except DuplicateKeyError:
        pass

    return carts.find_one({"user_id": user_id})


def check_cart_dish(dish_id, profile):

    dish = dishes.find_one(
        {"id": dish_id},
        {"_id": 0}
    )

    if not dish:
        raise HTTPException(404, "Dish not found")

    restaurant = restaurants.find_one(
        {"id": dish["restaurant_id"]},
        {"_id": 0}
    )

    if not restaurant:
        raise HTTPException(404, "Restaurant not found")

    if not restaurant["is_open"]:
        raise HTTPException(400, "Restaurant is closed")

    if restaurant["city"] != profile["city"]:
        raise HTTPException(
            400,
            "Restaurant is outside your delivery city"
        )

    validate_dish(dish, profile)

    return dish, restaurant


@router.post("/cart/add")
def add_to_cart(
    data: CartAdd,
    user=Depends(get_current_user)
):

    user_id = user["id"]
    profile = user["profile"]

    dish, restaurant = check_cart_dish(
        data.dish_id, profile
    )

    cart = load_cart(user_id)
    items = cart["items"]

    for item in items:

        if item["dish_id"] == data.dish_id:

            quantity = item["quantity"] + data.quantity

            if quantity > 100:
                raise HTTPException(
                    400, "Maximum quantity is 100"
                )

            item["quantity"] = quantity
            item["price"] = dish["price"]
            break

    else:

        items.append({
            "dish_id": dish["id"],
            "name": dish["name"],
            "restaurant_id": restaurant["id"],
            "restaurant_name": restaurant["name"],
            "price": dish["price"],
            "quantity": data.quantity,
            "veg_type": dish["veg_type"],
            "allergens": dish["allergens"]
        })

    save_cart(user_id, items, cart["version"])

    return {
        "message": "Dish added successfully",
        "cart": get_cart_data(user_id)
    }


@router.get("/cart")
def view_cart(user=Depends(get_current_user)):

    return get_cart_data(user["id"])


@router.put("/cart/update")
def update_cart(
    data: CartUpdate,
    user=Depends(get_current_user)
):

    user_id = user["id"]

    cart = load_cart(user_id)
    items = cart["items"]

    for item in items:

        if item["dish_id"] == data.dish_id:

            if data.quantity == 0:
                items.remove(item)

            else:
                dish, restaurant = check_cart_dish(
                    data.dish_id,
                    user["profile"]
                )

                item["quantity"] = data.quantity
                item["price"] = dish["price"]

            save_cart(
                user_id, items, cart["version"]
            )

            return {
                "message": "Cart updated successfully",
                "cart": get_cart_data(user_id)
            }

    raise HTTPException(404, "Dish not found in cart")


@router.delete("/cart/{dish_id}")
def remove_from_cart(
    dish_id: str,
    user=Depends(get_current_user)
):

    user_id = user["id"]

    cart = load_cart(user_id)
    items = cart["items"]

    new_items = [
        item for item in items
        if item["dish_id"] != dish_id
    ]

    if len(new_items) == len(items):
        raise HTTPException(404, "Dish not found in cart")

    save_cart(
        user_id, new_items, cart["version"]
    )

    return {
        "message": "Dish removed successfully",
        "cart": get_cart_data(user_id)
    }

orders = db.orders
confirmations = db.confirmations

orders.create_index("id", unique=True)
orders.create_index("user_id")

confirmations.create_index("id", unique=True)

confirmations.create_index(
    "expires_at",
    expireAfterSeconds=0
)


def utc_now():
    return datetime.now(timezone.utc)


def validate_cart_items(items, profile):

    if not items:
        raise HTTPException(400, "Cart is empty")

    validated = []

    for item in items:

        dish, restaurant = check_cart_dish(
            item["dish_id"], profile
        )

        validated.append({
            "dish_id": dish["id"],
            "name": dish["name"],
            "restaurant_id": restaurant["id"],
            "restaurant_name": restaurant["name"],
            "quantity": item["quantity"],
            "price": dish["price"],
            "allergens": dish["allergens"],
            "veg_type": dish["veg_type"],
            "delivery_eta": delivery_eta(
                restaurant, dish, profile
            )
        })

    return validated


def calculate_total(items):

    return round(sum(
        item["price"] * item["quantity"]
        for item in items
    ), 2)


@router.post("/orders/preview")
def preview_order(user=Depends(get_current_user)):

    user_id = user["id"]
    profile = user["profile"]

    cart = load_cart(user_id)

    items = validate_cart_items(
        cart["items"], profile
    )

    total = calculate_total(items)

    confirmation_id = str(uuid4())

    expires_at = utc_now() + timedelta(minutes=5)

    confirmations.insert_one({
        "id": confirmation_id,
        "user_id": user_id,
        "cart_version": cart["version"],
        "items": items,
        "profile": profile,
        "total": total,
        "used": False,
        "expires_at": expires_at
    })

    return {
        "confirmation_id": confirmation_id,
        "items": items,
        "total": total,
        "budget": profile["budget"],
        "over_budget": total > profile["budget"],
        "delivery_eta": max(
            item["delivery_eta"] for item in items
        ),
        "address": profile["address"],
        "expires_at": expires_at,
        "requires_confirmation": True,
        "requires_extra_confirmation": total > 2000
    }

@router.post("/orders/place")
def place_order(
    data: OrderPlace,
    user=Depends(get_current_user)
):

    user_id = user["id"]

    if not data.confirmed:
        raise HTTPException(
            400, "User confirmation required"
        )

    confirmation = confirmations.find_one({
        "id": data.confirmation_id,
        "user_id": user_id,
        "used": False,
        "expires_at": {"$gt": utc_now()}
    })

    if not confirmation:
        raise HTTPException(
            400,
            "Invalid, expired or used confirmation ID"
        )

    if confirmation["profile"] != user["profile"]:
        raise HTTPException(
            409, "Profile changed. Preview again."
        )

    cart = load_cart(user_id)

    if cart["version"] != confirmation["cart_version"]:
        raise HTTPException(
            409, "Cart changed. Preview again."
        )

    items = validate_cart_items(
        cart["items"], user["profile"]
    )

    total = calculate_total(items)

    if total != confirmation["total"]:
        raise HTTPException(
            409, "Price changed. Preview again."
        )

    if total > 2000 and not data.extra_confirmed:
        raise HTTPException(
            400,
            "Additional confirmation required above Rs. 2000"
        )

    order = {
        "id": str(uuid4()),
        "user_id": user_id,
        "items": items,
        "total": total,
        "status": "PLACED",
        "address": user["profile"]["address"],
        "city": user["profile"]["city"],
        "delivery_eta": max(
            item["delivery_eta"] for item in items
        ),
        "created_at": utc_now()
    }

    with client.start_session() as session:

        with session.start_transaction():

            current_user = db.users.find_one(
                {"id": user_id},
                session=session
            )

            if (
                not current_user
                or current_user["profile"] != confirmation["profile"]
            ):
                raise HTTPException(
                    409, "Profile changed. Preview again."
                )

            result = confirmations.update_one(
                {
                    "id": data.confirmation_id,
                    "user_id": user_id,
                    "used": False,
                    "expires_at": {"$gt": utc_now()}
                },
                {"$set": {"used": True}},
                session=session
            )

            if result.modified_count != 1:
                raise HTTPException(
                    409, "Confirmation already used or expired"
                )

            result = carts.update_one(
                {
                    "user_id": user_id,
                    "version": confirmation["cart_version"]
                },
                {
                    "$set": {"items": []},
                    "$inc": {"version": 1}
                },
                session=session
            )

            if result.modified_count != 1:
                raise HTTPException(
                    409, "Cart changed. Preview again."
                )

            orders.insert_one(
                order.copy(),
                session=session
            )

    return {
        "message": "Order placed successfully",
        "order": order
    }

@router.get("/orders/{order_id}")
def track_order(
    order_id: str,
    user=Depends(get_current_user)
):

    order = orders.find_one(
        {
            "id": order_id,
            "user_id": user["id"]
        },
        {"_id": 0}
    )

    if not order:
        raise HTTPException(404, "Order not found")

    order["status"] = get_order_status(order)

    return order

@router.post("/orders/{order_id}/cancel")
def cancel_order(
    order_id: str,
    user=Depends(get_current_user)
):

    order = orders.find_one({
        "id": order_id,
        "user_id": user["id"]
    })

    if not order:
        raise HTTPException(404, "Order not found")

    status = get_order_status(order)

    if status == "CANCELLED":
        raise HTTPException(
            400, "Order already cancelled"
        )

    if status not in ["PLACED", "ACCEPTED"]:
        raise HTTPException(
            400, f"Cannot cancel order in {status} status"
        )

    result = orders.update_one(
        {
            "id": order_id,
            "user_id": user["id"],
            "status": {"$ne": "CANCELLED"},
            "created_at": {
                "$gt": utc_now() - timedelta(seconds=30)
            }
        },
        {"$set": {
            "status": "CANCELLED",
            "cancelled_at": utc_now()
        }}
    )

    if result.modified_count != 1:
        raise HTTPException(
            409, "Order can no longer be cancelled"
        )

    return {
        "message": "Order cancelled successfully",
        "order_id": order_id,
        "status": "CANCELLED"
    }

@router.get("/orders")
def order_history(user=Depends(get_current_user)):

    result = list(
        orders.find(
            {"user_id": user["id"]},
            {"_id": 0}
        ).sort("created_at", -1).limit(100)
    )

    for order in result:
        order["status"] = get_order_status(order)

    return {
        "count": len(result),
        "orders": result
    }