import json
import logging
import uuid

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.languages import SUPPORTED_LANGUAGES
from app.services.ml_client import transcribe_chunk_bytes
from app.services.security import decode_token

router = APIRouter()
logger = logging.getLogger(__name__)


@router.websocket("/ws/transcribe")
async def realtime_transcribe(websocket: WebSocket):
    await websocket.accept()
    token = websocket.query_params.get("token", "")
    language = websocket.query_params.get("language", "en").strip().lower()
    try:
        user_id = decode_token(token)
    except ValueError:
        await websocket.send_json({"type": "error", "message": "Unauthorized"})
        await websocket.close()
        return
    if language not in SUPPORTED_LANGUAGES:
        await websocket.send_json({"type": "error", "message": f"Unsupported language '{language}'."})
        await websocket.close()
        return

    stream_id = str(uuid.uuid4())
    parts: list[str] = []
    try:
        while True:
            message = await websocket.receive()
            if message.get("text"):
                payload = json.loads(message["text"])
                if payload.get("event") == "stop":
                    full_text = " ".join(parts).strip()
                    await websocket.send_json({"type": "final", "text": full_text})
                    await websocket.close()
                    break
            if message.get("bytes"):
                try:
                    partial = await transcribe_chunk_bytes("chunk.webm", message["bytes"], language, stream_id)
                    if partial:
                        parts.append(partial)
                        await websocket.send_json({"type": "partial", "text": " ".join(parts).strip()})
                except Exception:
                    logger.exception("Failed to process realtime chunk")
                    await websocket.send_json(
                        {"type": "error", "message": "Failed to transcribe chunk. Check ML service health and model setup."}
                    )
    except WebSocketDisconnect:
        logger.info("Realtime client disconnected")
