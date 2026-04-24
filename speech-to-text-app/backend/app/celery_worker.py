from __future__ import annotations

import asyncio
import os

import httpx
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorClient

from app.celery_app import celery_app
from app.config import get_settings
from app.services.storage import storage_service

settings = get_settings()


async def _process_transcription(
    transcript_id: str,
    user_id: str,
    file_path: str,
    language: str,
    source: str,
    target_language: str = "",
) -> dict:
    client = AsyncIOMotorClient(settings.mongodb_url)
    db = client[settings.mongodb_db]
    try:
        await db.transcripts.update_one(
            {"_id": ObjectId(transcript_id)},
            {"$set": {"status": "processing"}},
        )
        async with httpx.AsyncClient(timeout=1200) as http_client:
            with open(file_path, "rb") as audio_stream:
                files = {"file": (os.path.basename(file_path), audio_stream, "application/octet-stream")}
                data = {"language": language}
                if target_language:
                    data["target_language"] = target_language
                response = await http_client.post(f"{settings.ml_service_url}/transcribe/file", data=data, files=files)
            response.raise_for_status()
            text = response.json().get("text", "")

            await db.transcripts.update_one(
                {"_id": ObjectId(transcript_id)},
                {"$set": {"transcript_text": text, "status": "completed", "target_language": target_language or None}},
            )

            await http_client.post(
                f"http://backend:8000/api/internal/transcripts/{transcript_id}/notify",
                headers={"X-Internal-Token": settings.internal_service_token},
            )
        return {"transcript_id": transcript_id, "status": "completed", "text": text}
    except Exception as exc:
        await db.transcripts.update_one(
            {"_id": ObjectId(transcript_id)},
            {"$set": {"status": "failed", "transcript_text": f"Processing failed: {exc}"}},
        )
        return {"transcript_id": transcript_id, "status": "failed"}
    finally:
        client.close()


@celery_app.task(name="app.celery_worker.process_transcription")
def process_transcription(
    transcript_id: str,
    user_id: str,
    file_path: str,
    language: str,
    source: str,
    target_language: str = "",
):
    return asyncio.run(_process_transcription(transcript_id, user_id, file_path, language, source, target_language))
