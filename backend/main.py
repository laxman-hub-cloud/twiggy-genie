from contextlib import asynccontextmanager
from chat import router as chat_router

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import client
from auth import router as auth_router
from commerce import router as commerce_router

from mcp_server import mcp, protected_mcp_app


@asynccontextmanager
async def lifespan(app: FastAPI):

    async with mcp.session_manager.run():
        yield


app = FastAPI(
    title="Twiggy Genie API",
    version="1.0.0",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Mcp-Session-Id"]
)


app.include_router(auth_router)
app.include_router(commerce_router)
app.include_router(chat_router)


@app.get("/")
def home():

    return {
        "message": "Welcome to Twiggy Genie",
        "status": "running",
        "mcp_endpoint": "/mcp"
    }


@app.get("/health")
def health():

    client.admin.command("ping")

    return {
        "status": "healthy",
        "database": "connected"
    }


app.mount("/", protected_mcp_app)