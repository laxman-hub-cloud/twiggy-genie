from pydantic import BaseModel, Field
from typing import Literal

Diet = Literal["veg", "jain", "eggetarian", "nonveg"]

City = Literal[
    "Bengaluru", "Mumbai", "Delhi",
    "Hyderabad", "Chennai", "Pune"
]


class Profile(BaseModel):
    diet: Diet = "veg"
    allergens: list[str] = Field(default_factory=list)
    city: City = "Hyderabad"
    budget: float = Field(default=500, gt=0)
    address: str = ""
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)


class Signup(BaseModel):
    name: str = Field(min_length=1)
    email: str
    password: str = Field(min_length=8)
    profile: Profile = Field(default_factory=Profile)


class Login(BaseModel):
    email: str
    password: str


class CartAdd(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=100)


class CartUpdate(BaseModel):
    dish_id: str
    quantity: int = Field(ge=0, le=100)


class OrderPlace(BaseModel):
    confirmation_id: str
    confirmed: bool = False
    extra_confirmed: bool = False