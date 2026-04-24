import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from socketio import ASGIApp

from app.config import get_settings
from app.logging_config import configure_logging
from app.routes.auth import router as auth_router
from app.routes.realtime import router as realtime_router
from app.routes.transcripts import router as transcript_router
from app.services.socket_manager import sio

configure_logging()
settings = get_settings()
logger = logging.getLogger(__name__)

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(transcript_router)
app.include_router(realtime_router)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request, exc: Exception):
    logger.exception("Unhandled error", exc_info=exc)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/health")
async def health():
    return {"status": "ok"}


@sio.event
async def connect(sid, environ, auth):
    return True


@sio.event
async def register(sid, data):
    user_id = data.get("userId")
    if user_id:
        await sio.save_session(sid, {"user_id": user_id})
        await sio.enter_room(sid, user_id)


socket_app = ASGIApp(sio, other_asgi_app=app, socketio_path="socket.io")
