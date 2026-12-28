import uuid
import json
import httpx
import os
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agent.graph import build_agent


BACKEND_URL = os.getenv(
    "BACKEND_URL",
    "http://127.0.0.1:8000"
)

FRONTEND_URLS = os.getenv(
    "FRONTEND_URLS",
    "http://localhost:5173"
).split(",")

app = FastAPI(title="Twiggy Genie Web Gateway")

app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_URLS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

sessions = {}


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None


class ConfirmRequest(BaseModel):
    session_id: str


def extract_text(content):
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        return " ".join(
            item.get("text", "")
            for item in content
            if isinstance(item, dict)
        )

    return ""


async def get_cart(token):
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.get(
            f"{BACKEND_URL}/api/cart/",
            headers={"Authorization": f"Bearer {token}"}
        )

        if response.is_success:
            return response.json()

        return {"error": response.text}


@app.get("/health")
async def health():
    return {"status": "healthy"}

# --------------------------------------------------
# AUTHENTICATION
# --------------------------------------------------

@app.post("/auth/register")
async def register(request: dict):
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(
            f"{BACKEND_URL}/api/auth/register",
            json=request
        )

    if not response.is_success:
        raise HTTPException(
            response.status_code,
            response.text
        )

    return response.json()


@app.post("/auth/login")
async def login(request: dict):
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(
            f"{BACKEND_URL}/api/auth/login",
            json=request
        )

    if not response.is_success:
        raise HTTPException(
            response.status_code,
            response.text
        )

    return response.json()


@app.get("/profile")
async def profile(authorization: str = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Bearer token required")

    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.get(
            f"{BACKEND_URL}/api/profile",
            headers={"Authorization": authorization}
        )

    if not response.is_success:
        raise HTTPException(response.status_code, response.text)

    return response.json()


@app.get("/cart")
async def cart(authorization: str = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Bearer token required")

    return await get_cart(authorization.split(" ", 1)[1])


# --------------------------------------------------
# ORDER HISTORY
# --------------------------------------------------

@app.get("/orders/history")
async def get_order_history(authorization: str = Header(None)):

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Bearer token required")

    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.get(
            f"{BACKEND_URL}/api/orders/history",
            headers={"Authorization": authorization}
        )

    if not response.is_success:
        raise HTTPException(
            response.status_code,
            response.text
        )

    return response.json()


# --------------------------------------------------
# CHAT
# --------------------------------------------------

@app.post("/chat")
async def chat(
    request: ChatRequest,
    authorization: str = Header(None)
):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Bearer token required")

    token = authorization.split(" ", 1)[1]
    session_id = request.session_id or str(uuid.uuid4())

    session = sessions.get(session_id)

    if session is None:
        agent = await build_agent(token)

        session = {
            "agent": agent,
            "messages": [],
            "token": token,
            "pending_preview": None
        }

        sessions[session_id] = session

    elif session["token"] != token:
        raise HTTPException(403, "Session does not belong to this user")

    messages = session["messages"]

    messages.append({
        "role": "user",
        "content": request.message
    })

    previous_count = len(messages)

    try:
        result = await session["agent"].ainvoke({
            "messages": messages
        })

    except Exception as exc:
        messages.pop()
        raise HTTPException(
            500,
            f"Agent execution failed: {str(exc)}"
        )

    updated_messages = result["messages"]
    new_messages = updated_messages[previous_count:]

    session["messages"] = updated_messages

    assistant_text = ""
    tool_events = []

    for message in new_messages:

        if message.type == "ai":

            if message.tool_calls:
                for call in message.tool_calls:
                    tool_events.append({
                        "type": "tool_call",
                        "name": call["name"],
                        "arguments": call["args"]
                    })

            if isinstance(message.content, str):
                assistant_text += message.content

            elif isinstance(message.content, list):
                for item in message.content:
                    if (
                        isinstance(item, dict)
                        and item.get("type") == "text"
                    ):
                        assistant_text += item.get("text", "")

        elif message.type == "tool":

            tool_events.append({
                "type": "tool_result",
                "name": message.name,
                "result": message.content
            })

            # Capture the backend-generated checkout preview.
            if message.name == "preview_order":

                try:
                    preview = json.loads(
                        extract_text(message.content)
                    )

                    if (
                        isinstance(preview, dict)
                        and preview.get("confirmation_id")
                        and preview.get("delivery_address")
                    ):
                        session["pending_preview"] = {
                            "confirmation_id": preview["confirmation_id"],
                            "delivery_address": preview["delivery_address"]
                        }

                except (ValueError, TypeError):
                    session["pending_preview"] = None

            # Cart modification invalidates the previous preview.
            if message.name == "add_to_cart":
                session["pending_preview"] = None

    current_cart = await get_cart(token)

    return {
        "session_id": session_id,
        "response": assistant_text,
        "tool_events": tool_events,
        "cart": current_cart,
        "checkout_ready": session["pending_preview"] is not None
    }


# --------------------------------------------------
# CONFIRM ORDER
# --------------------------------------------------

@app.post("/confirm")
async def confirm_order(
    request: ConfirmRequest,
    authorization: str = Header(None)
):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Bearer token required")

    token = authorization.split(" ", 1)[1]

    session = sessions.get(request.session_id)

    if not session:
        raise HTTPException(404, "Chat session not found")

    if session["token"] != token:
        raise HTTPException(403, "Session does not belong to this user")

    preview = session.get("pending_preview")

    if not preview:
        raise HTTPException(
            400,
            "No pending checkout preview. Preview again."
        )

    # Consume the pending preview before making the request.
    session["pending_preview"] = None

    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            f"{BACKEND_URL}/api/orders/place",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "confirmation_id": preview["confirmation_id"],
                "delivery_address": preview["delivery_address"]
            }
        )

    try:
        result = response.json()
    except ValueError:
        result = {"detail": response.text}

    if not response.is_success:
        raise HTTPException(response.status_code, result)

    return {
        "message": "Order placed successfully",
        "order": result,
        "cart": await get_cart(token)
    }


# --------------------------------------------------
# CLEAR CHAT
# --------------------------------------------------

@app.delete("/chat/{session_id}")
async def clear_chat(
    session_id: str,
    authorization: str = Header(None)
):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Bearer token required")

    token = authorization.split(" ", 1)[1]
    session = sessions.get(session_id)

    if session and session["token"] != token:
        raise HTTPException(
            403,
            "Session does not belong to this user"
        )

    sessions.pop(session_id, None)

    return {"message": "Chat session cleared"}