import socketio

from app.config import get_settings

settings = get_settings()
redis_manager = socketio.AsyncRedisManager(settings.redis_url)
sio = socketio.AsyncServer(async_mode="asgi", cors_allowed_origins="*", client_manager=redis_manager)


async def emit_transcript_ready(user_id: str, transcript: dict) -> None:
    await sio.emit("transcript:completed", transcript, room=user_id)
