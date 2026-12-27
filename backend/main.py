
import os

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


origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173"
]

frontend_url = os.getenv("FRONTEND_URL", "")

if frontend_url:
    origins.extend([
        url.strip().rstrip("/")
        for url in frontend_url.split(",")
        if url.strip()
    ])


app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=[
        "Mcp-Session-Id",
        "MCP-Protocol-Version"
    ]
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
