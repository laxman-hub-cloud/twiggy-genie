import os
import jwt
import bcrypt

from uuid import uuid4
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pymongo.errors import DuplicateKeyError

from database import users
from models import Signup, Login, Profile

router = APIRouter(prefix="/api", tags=["Authentication"])

SECRET = os.getenv("JWT_SECRET")
ALGORITHM = "HS256"
EXPIRY = int(os.getenv("JWT_EXPIRY_HOURS", "24"))

if not SECRET:
    raise RuntimeError("JWT_SECRET is missing")

security = HTTPBearer()

users.create_index("email", unique=True)
users.create_index("id", unique=True)


def hash_password(password):
    if len(password.encode("utf-8")) > 72:
        raise HTTPException(400, "Password is too long")

    return bcrypt.hashpw(
        password.encode(),
        bcrypt.gensalt()
    ).decode()


def verify_password(password, hashed):
    try:
        return bcrypt.checkpw(
            password.encode(),
            hashed.encode()
        )
    except ValueError:
        return False


def create_token(user_id):
    now = datetime.now(timezone.utc)

    payload = {
        "sub": user_id,
        "iat": now,
        "exp": now + timedelta(hours=EXPIRY)
    }

    return jwt.encode(
        payload,
        SECRET,
        algorithm=ALGORITHM
    )


def get_user_from_token(token):
    try:
        payload = jwt.decode(
            token,
            SECRET,
            algorithms=[ALGORITHM],
            options={"require": ["sub", "exp"]}
        )

        user = users.find_one(
            {"id": payload["sub"]},
            {"_id": 0, "password": 0}
        )

        if not user:
            raise HTTPException(401, "User not found")

        return user

    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "Token expired")

    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid token")


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    return get_user_from_token(credentials.credentials)


@router.post("/signup", status_code=201)
def signup(data: Signup):
    email = data.email.strip().lower()

    if "@" not in email:
        raise HTTPException(400, "Invalid email")

    user_id = str(uuid4())

    user = {
        "id": user_id,
        "name": data.name,
        "email": email,
        "password": hash_password(data.password),
        "profile": data.profile.model_dump(),
        "created_at": datetime.now(timezone.utc)
    }

    try:
        users.insert_one(user)
    except DuplicateKeyError:
        raise HTTPException(409, "Email already registered")

    return {
        "message": "Registration successful",
        "token": create_token(user_id),
        "token_type": "bearer"
    }


@router.post("/login")
def login(data: Login):
    user = users.find_one({
        "email": data.email.strip().lower()
    })

    if not user or not user.get("password"):
        raise HTTPException(401, "Invalid credentials")

    if not verify_password(data.password, user["password"]):
        raise HTTPException(401, "Invalid credentials")

    return {
        "message": "Login successful",
        "token": create_token(user["id"]),
        "token_type": "bearer"
    }


@router.get("/profile")
def get_profile(user=Depends(get_current_user)):
    return user


@router.put("/profile")
def update_profile(
    profile: Profile,
    user=Depends(get_current_user)
):
    users.update_one(
        {"id": user["id"]},
        {"$set": {"profile": profile.model_dump()}}
    )

    return {
        "message": "Profile updated successfully",
        "profile": profile.model_dump()
    }


@router.post("/eval/token")
def evaluation_token(profile: Profile):
    user_id = str(uuid4())

    user = {
        "id": user_id,
        "name": "Evaluation User",
        "email": f"{user_id}@eval.invalid",
        "profile": profile.model_dump(),
        "is_eval": True,
        "created_at": datetime.now(timezone.utc)
    }

    users.insert_one(user)

    return {
        "token": create_token(user_id),
        "token_type": "bearer"
    }