import asyncio
import hashlib
import time

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field

from auth import get_current_user
from agent import GenieAgent

router = APIRouter(prefix="/api", tags=["AI Chat"])

security = HTTPBearer()

sessions = {}
sessions_lock = asyncio.Lock()

SESSION_TIMEOUT = 1800
MAX_SESSIONS = 100


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


def session_key(token):
    return hashlib.sha256(token.encode()).hexdigest()


async def get_session(token):

    key = session_key(token)

    async with sessions_lock:

        now = time.monotonic()

        expired = [
            k for k, s in sessions.items()
            if now - s["last_active"] > SESSION_TIMEOUT
            and not s["lock"].locked()
        ]

        for k in expired:
            old = sessions.pop(k)
            await old["agent"].close()

        if key not in sessions:

            if len(sessions) >= MAX_SESSIONS:
                raise HTTPException(
                    status_code=503,
                    detail="Too many active sessions"
                )

            agent = GenieAgent(token)

            try:
                await agent.initialize()
            except Exception:
                await agent.close()
                raise

            sessions[key] = {
                "agent": agent,
                "lock": asyncio.Lock(),
                "last_active": now
            }

        session = sessions[key]

        session["last_active"] = now

        return session


@router.post("/chat")
async def chat(
    data: ChatRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    user: dict = Depends(get_current_user)
):

    message = data.message.strip()

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )

    try:

        session = await get_session(
            credentials.credentials
        )

        async with session["lock"]:

            result = await session["agent"].chat(
                message
            )

            session["last_active"] = time.monotonic()

        return {
            "success": True,
            **result
        }

    except HTTPException:
        raise

    except Exception as error:

        print("Chat error type:", type(error).__name__)

        raise HTTPException(
            status_code=502,
            detail="Agent request failed. Please try again."
        )


@router.post("/chat/reset")
async def reset_chat(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    user: dict = Depends(get_current_user)
):

    key = session_key(credentials.credentials)

    async with sessions_lock:

        session = sessions.get(key)

        if session:

            async with session["lock"]:

                await session["agent"].close()

                sessions.pop(key, None)

    return {
        "success": True,
        "message": "Conversation reset successfully"
    }