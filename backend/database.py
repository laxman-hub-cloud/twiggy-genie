import os
from pathlib import Path
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

MONGO_URI = os.getenv("MONGO_URI")
DB_NAME = os.getenv("DB_NAME", "twiggy_genie")

if not MONGO_URI:
    raise RuntimeError("MONGO_URI is missing")

client = MongoClient(
    MONGO_URI,
    serverSelectionTimeoutMS=5000
)

db = client[DB_NAME]

users = db["users"]
restaurants = db["restaurants"]
dishes = db["dishes"]
carts = db["carts"]
orders = db["orders"]
confirmations = db["confirmations"]

if __name__ == "__main__":
    try:
        client.admin.command("ping")
        print("MongoDB connected successfully!")
        print("Database:", DB_NAME)
    except Exception as e:
        print("Connection failed:", e)