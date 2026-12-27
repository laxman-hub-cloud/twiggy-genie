import json
from pathlib import Path
from pymongo import ReplaceOne
from database import db, client

DATASET_DIR = Path(__file__).resolve().parent.parent / "dataset"


def load_json(filename):
    path = DATASET_DIR / filename

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def seed_collection(collection, records):
    collection.create_index("id", unique=True)

    operations = [
        ReplaceOne(
            {"id": record["id"]},
            record,
            upsert=True
        )
        for record in records
    ]

    if operations:
        collection.bulk_write(operations)


def seed_database():
    client.admin.command("ping")

    restaurants = load_json("restaurants.json")
    dishes = load_json("dishes.json")

    if len(restaurants) != 120 or len(dishes) != 3000:
        raise ValueError("Unexpected dataset size")

    seed_collection(db.restaurants, restaurants)
    seed_collection(db.dishes, dishes)

    # Indexes for faster restaurant searches
    db.restaurants.create_index("city")
    db.restaurants.create_index("cuisine")
    db.restaurants.create_index("is_open")

    # Indexes for faster dish searches
    db.dishes.create_index("restaurant_id")
    db.dishes.create_index("veg_type")
    db.dishes.create_index("price")
    db.dishes.create_index("allergens")
    db.dishes.create_index("jain_friendly")

    print("Dataset seeded successfully!")
    print("Database:", db.name)
    print("Restaurants:", db.restaurants.count_documents({}))
    print("Dishes:", db.dishes.count_documents({}))


if __name__ == "__main__":
    seed_database()