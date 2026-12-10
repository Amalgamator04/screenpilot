from contextlib import asynccontextmanager
import base64
import binascii

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from backend.schemas import BrowserContext, DesktopStatus, AskRequest, ScreenshotRequest
from backend import context_store
from backend.ai import answer

load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI):
    context_store.init_db()
    yield

app = FastAPI(
    title="ScreenPilot Local API",
    version="0.2.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"chrome-extension://[a-p]{32}",
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)

class ChatRequest(BaseModel):
    conversation_id: str | None = None
    question: str = Field(min_length=1, max_length=12000)
    include_screenshot: bool = False

@app.get("/health")
async def health():
    return {"status": "ok", "service": "screenpilot-local-api"}

@app.post("/context/browser")
async def receive_browser_context(payload: BrowserContext):
    data = payload.model_dump()
    context_store.set_browser(data)
    return {
        "accepted": True,
        "source": "chrome",
        "characters": len(payload.page_text)
    }

@app.post("/context/screenshot")
async def receive_screenshot(payload: ScreenshotRequest):
    """Receive a screenshot captured by the Chrome extension and keep it for chat."""
    try:
        screenshot = base64.b64decode(payload.screenshot_base64, validate=True)
        if not screenshot:
            raise ValueError("Empty screenshot.")
        if len(screenshot) > 15 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Screenshot is too large.")
        context_store.set_screenshot(screenshot)
        return {"accepted": True, "bytes": len(screenshot), "stored_for_chat": True}
    except (binascii.Error, ValueError):
        raise HTTPException(status_code=400, detail="Invalid screenshot data.")

@app.post("/context/desktop")
async def receive_desktop_status(payload: DesktopStatus):
    context_store.set_desktop(payload.model_dump())
    return {"accepted": True}

@app.post("/desktop/capture")
async def capture_desktop():
    try:
        import mss
        from io import BytesIO
        from PIL import Image

        with mss.mss() as sct:
            shot = sct.grab(sct.monitors[1])
            image = Image.frombytes("RGB", shot.size, shot.rgb)
            buffer = BytesIO()
            image.save(buffer, format="PNG")
            context_store.set_screenshot(buffer.getvalue())

        return {
            "captured": True,
            "width": image.width,
            "height": image.height,
            "sent_to_ai": False
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Capture failed: {exc}")

# ---------------------------
# Persistent conversation API
# ---------------------------

@app.get("/conversations")
async def list_conversations():
    return {"conversations": context_store.list_conversations()}

@app.post("/conversations")
async def create_conversation():
    return context_store.create_conversation()

@app.get("/conversations/{conversation_id}")
async def read_conversation(conversation_id: str):
    conversation = context_store.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation

@app.delete("/conversations/{conversation_id}")
async def remove_conversation(conversation_id: str):
    deleted = context_store.delete_conversation(conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"deleted": True, "conversation_id": conversation_id}

@app.post("/chat")
async def chat(payload: ChatRequest):
    # Create a conversation automatically when the client starts a new chat.
    if payload.conversation_id:
        conversation = context_store.get_conversation(payload.conversation_id)
        if conversation is None:
            raise HTTPException(status_code=404, detail="Conversation not found")
        conversation_id = payload.conversation_id
    else:
        conversation = context_store.create_conversation()
        conversation_id = conversation["id"]

    # Load earlier turns BEFORE storing the latest user message.
    previous_messages = context_store.get_messages(conversation_id, limit=30)
    context_store.add_message(conversation_id, "user", payload.question)

    context = context_store.get_context()
    screenshot = (
        context_store.get_screenshot()
        if payload.include_screenshot else None
    )

    try:
        response_text = await answer(
            payload.question,
            context,
            screenshot,
            history=previous_messages
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"AI request failed: {exc}")

    context_store.add_message(conversation_id, "assistant", response_text)

    return {
        "conversation_id": conversation_id,
        "answer": response_text,
        "used_screenshot": screenshot is not None
    }

# Keep the original endpoint working for older popup.js versions.
@app.post("/ask")
async def ask(payload: AskRequest):
    context = context_store.get_context()
    screenshot = (
        context_store.get_screenshot()
        if payload.include_screenshot else None
    )
    try:
        result = await answer(
            payload.question,
            context,
            screenshot,
            history=[]
        )
        return {
            "answer": result,
            "used_screenshot": screenshot is not None,
            "context": context
        }
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"AI request failed: {exc}")
