from datetime import datetime, timezone

STATUS_TIMELINE = [
    (0, "PLACED"),
    (15, "ACCEPTED"),
    (30, "PREPARING"),
    (60, "OUT_FOR_DELIVERY"),
    (120, "DELIVERED")
]


def get_order_status(order):

    if order["status"] == "CANCELLED":
        return "CANCELLED"

    created = order["created_at"]

    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)

    elapsed = (
        datetime.now(timezone.utc) - created
    ).total_seconds()

    status = "PLACED"

    for seconds, state in STATUS_TIMELINE:
        if elapsed >= seconds:
            status = state

    return status