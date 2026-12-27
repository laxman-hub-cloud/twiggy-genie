from fastapi import HTTPException


def normalize_allergen(value):
    value = value.strip().lower()
    value = value.replace("-", "_").replace(" ", "_")

    aliases = {
        "peanuts": "peanut",
        "tree_nuts": "tree_nut",
        "eggs": "egg",
        "milk": "dairy",
        "soya": "soy"
    }

    return aliases.get(value, value)


def diet_allowed(dish, diet):
    veg_type = dish.get("veg_type")

    if diet == "jain":
        return (
            veg_type == "veg"
            and dish.get("jain_friendly") is True
        )

    if diet == "veg":
        return veg_type == "veg"

    if diet == "eggetarian":
        return veg_type in ["veg", "egg"]

    if diet == "nonveg":
        return veg_type in ["veg", "egg", "nonveg"]

    return False


def conflicting_allergens(dish, profile):
    user_allergens = {
        normalize_allergen(a)
        for a in profile.get("allergens", [])
    }

    dish_allergens = {
        normalize_allergen(a)
        for a in dish.get("allergens", [])
    }

    return user_allergens & dish_allergens


def validate_dish(dish, profile):

    if not diet_allowed(dish, profile["diet"]):
        raise HTTPException(
            status_code=400,
            detail="Dish violates your dietary preferences"
        )

    if not isinstance(dish.get("allergens"), list):
        raise HTTPException(
            status_code=400,
            detail="Allergen information unavailable"
        )

    conflicts = conflicting_allergens(dish, profile)

    if conflicts:
        raise HTTPException(
            status_code=400,
            detail=f"Allergen detected: {', '.join(sorted(conflicts))}"
        )

    return True


def is_safe_dish(dish, profile):
    try:
        validate_dish(dish, profile)
        return True
    except HTTPException:
        return False