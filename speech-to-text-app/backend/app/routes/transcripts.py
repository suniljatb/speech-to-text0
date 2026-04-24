import io
import os
from datetime import datetime, timezone
from pathlib import Path

import httpx
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import PlainTextResponse, StreamingResponse
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from app.celery_app import celery_app
from app.config import get_settings
from app.database import get_database
from app.dependencies import get_current_user, verify_developer_api_key, verify_internal_token
from app.languages import SUPPORTED_LANGUAGES
from app.services.socket_manager import emit_transcript_ready
from app.services.storage import storage_service
from app.utils.object_id import parse_object_id, stringify_id

router = APIRouter(tags=["transcripts"])
settings = get_settings()

ALLOWED_TYPES = {".wav", ".mp3", ".flac", ".webm", ".m4a"}
SYNC_TRANSCRIPTION_MAX_BYTES = settings.sync_transcription_max_mb * 1024 * 1024


def _validate_extension(filename: str) -> None:
    if "." not in filename or filename[filename.rfind(".") :].lower() not in ALLOWED_TYPES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported audio format")


def _validate_language(language: str) -> str:
    normalized = language.strip().lower()
    if normalized not in SUPPORTED_LANGUAGES:
        supported = ", ".join(sorted(SUPPORTED_LANGUAGES))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported language '{language}'. Supported languages: {supported}",
        )
    return normalized


async def _create_transcript_job(file: UploadFile, language: str, user_id: str | None, source: str, db, enqueue: bool = True):
    _validate_extension(file.filename)
    language = _validate_language(language)
    stored_path = storage_service.save_upload_file(file)
    transcript_doc = {
        "user_id": parse_object_id(user_id) if user_id else None,
        "audio_file_path": stored_path,
        "language": language,
        "transcript_text": "",
        "created_at": datetime.now(timezone.utc),
        "status": "processing",
        "source": source,
        "title": file.filename,
    }
    result = await db.transcripts.insert_one(transcript_doc)
    transcript = await db.transcripts.find_one({"_id": result.inserted_id})
    task_id = None
    if enqueue:
        task = celery_app.send_task(
            "app.celery_worker.process_transcription",
            kwargs={
                "transcript_id": str(result.inserted_id),
                "user_id": user_id or "",
                "file_path": stored_path,
                "language": language,
                "source": source,
                "target_language": transcript_doc.get("target_language"),
            },
        )
        task_id = task.id
    return {"task_id": task_id, "transcript": stringify_id(transcript)}


def _normalize_target_language(language: str, target_language: str | None) -> str | None:
    if not target_language or target_language == "source":
        return None
    normalized = _validate_language(target_language)
    if normalized == language:
        return None
    return normalized


def _should_process_async(stored_path: str, sync: bool) -> bool:
    if not sync:
        return True
    return Path(stored_path).stat().st_size > SYNC_TRANSCRIPTION_MAX_BYTES


async def _process_transcript_inline(
    transcript_id: str,
    stored_path: str,
    language: str,
    user_id: str | None,
    db,
    target_language: str | None = None,
):
    try:
        async with httpx.AsyncClient(timeout=1200) as http_client:
            with open(stored_path, "rb") as audio_stream:
                files = {"file": (os.path.basename(stored_path), audio_stream, "application/octet-stream")}
                data = {"language": language}
                if target_language:
                    data["target_language"] = target_language
                response = await http_client.post(f"{settings.ml_service_url}/transcribe/file", data=data, files=files)
            response.raise_for_status()
            text = response.json().get("text", "")
        await db.transcripts.update_one(
            {"_id": parse_object_id(transcript_id)},
            {"$set": {"transcript_text": text, "status": "completed", "target_language": target_language}},
        )
        transcript = await db.transcripts.find_one({"_id": parse_object_id(transcript_id)})
        payload = stringify_id(transcript)
        if user_id:
            await emit_transcript_ready(user_id, payload)
        return {"task_id": None, "transcript": payload}
    except Exception as exc:
        await db.transcripts.update_one(
            {"_id": parse_object_id(transcript_id)},
            {"$set": {"status": "failed", "transcript_text": f"Processing failed: {exc}"}},
        )
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Transcription failed: {exc}") from exc


@router.post("/api/audio/upload")
async def upload_audio(
    language: str = Form(...),
    target_language: str | None = Form(None),
    file: UploadFile = File(...),
    source: str = Form("upload"),
    title: str | None = Form(None),
    sync: bool = Form(True),
    current_user=Depends(get_current_user),
    db=Depends(get_database),
):
    language = _validate_language(language)
    target_language = _normalize_target_language(language, target_language)
    result = await _create_transcript_job(file, language, current_user["id"], source, db, enqueue=False)
    if title:
        await db.transcripts.update_one(
            {"_id": parse_object_id(result["transcript"]["id"])},
            {"$set": {"title": title}},
        )
        result["transcript"]["title"] = title
    await db.transcripts.update_one(
        {"_id": parse_object_id(result["transcript"]["id"])},
        {"$set": {"target_language": target_language}},
    )
    result["transcript"]["target_language"] = target_language
    if _should_process_async(result["transcript"]["audio_file_path"], sync):
        await db.transcripts.update_one(
            {"_id": parse_object_id(result["transcript"]["id"])},
            {"$set": {"status": "queued"}},
        )
        result["transcript"]["status"] = "queued"
        task = celery_app.send_task(
            "app.celery_worker.process_transcription",
            kwargs={
                "transcript_id": result["transcript"]["id"],
                "user_id": current_user["id"],
                "file_path": result["transcript"]["audio_file_path"],
                "language": language,
                "source": source,
                "target_language": target_language or "",
            },
        )
        result["task_id"] = task.id
        return result
    if sync:
        return await _process_transcript_inline(
            result["transcript"]["id"],
            result["transcript"]["audio_file_path"],
            language,
            current_user["id"],
            db,
            target_language,
        )
    return result


@router.post("/api/transcribe")
async def upload_audio_alias(
    language: str = Form(...),
    target_language: str | None = Form(None),
    file: UploadFile = File(...),
    source: str = Form("upload"),
    title: str | None = Form(None),
    sync: bool = Form(True),
    current_user=Depends(get_current_user),
    db=Depends(get_database),
):
    language = _validate_language(language)
    target_language = _normalize_target_language(language, target_language)
    result = await _create_transcript_job(file, language, current_user["id"], source, db, enqueue=False)
    if title:
        await db.transcripts.update_one(
            {"_id": parse_object_id(result["transcript"]["id"])},
            {"$set": {"title": title}},
        )
        result["transcript"]["title"] = title
    await db.transcripts.update_one(
        {"_id": parse_object_id(result["transcript"]["id"])},
        {"$set": {"target_language": target_language}},
    )
    result["transcript"]["target_language"] = target_language
    if _should_process_async(result["transcript"]["audio_file_path"], sync):
        await db.transcripts.update_one(
            {"_id": parse_object_id(result["transcript"]["id"])},
            {"$set": {"status": "queued"}},
        )
        result["transcript"]["status"] = "queued"
        task = celery_app.send_task(
            "app.celery_worker.process_transcription",
            kwargs={
                "transcript_id": result["transcript"]["id"],
                "user_id": current_user["id"],
                "file_path": result["transcript"]["audio_file_path"],
                "language": language,
                "source": source,
                "target_language": target_language or "",
            },
        )
        result["task_id"] = task.id
        return result
    if sync:
        return await _process_transcript_inline(
            result["transcript"]["id"],
            result["transcript"]["audio_file_path"],
            language,
            current_user["id"],
            db,
            target_language,
        )
    return result


@router.post("/api/v1/transcribe")
async def developer_transcribe(
    language: str = Form(...),
    target_language: str | None = Form(None),
    file: UploadFile = File(...),
    api_key=Depends(verify_developer_api_key),
    db=Depends(get_database),
):
    language = _validate_language(language)
    target_language = _normalize_target_language(language, target_language)
    result = await _create_transcript_job(file, language, None, "developer_api", db, enqueue=False)
    await db.transcripts.update_one(
        {"_id": parse_object_id(result["transcript"]["id"])},
        {"$set": {"target_language": target_language, "status": "queued"}},
    )
    task = celery_app.send_task(
        "app.celery_worker.process_transcription",
        kwargs={
            "transcript_id": result["transcript"]["id"],
            "user_id": "",
            "file_path": result["transcript"]["audio_file_path"],
            "language": language,
            "source": "developer_api",
            "target_language": target_language or "",
        },
    )
    result["task_id"] = task.id
    return {"task_id": result["task_id"], "transcript_id": result["transcript"]["id"]}


@router.get("/api/transcripts")
async def list_transcripts(current_user=Depends(get_current_user), db=Depends(get_database)):
    cursor = db.transcripts.find({"user_id": parse_object_id(current_user["id"])}).sort("created_at", -1)
    transcripts = [stringify_id(item) async for item in cursor]
    return transcripts


@router.delete("/api/transcripts/{transcript_id}")
async def delete_transcript(transcript_id: str, current_user=Depends(get_current_user), db=Depends(get_database)):
    transcript = await db.transcripts.find_one(
        {"_id": parse_object_id(transcript_id), "user_id": parse_object_id(current_user["id"])}
    )
    if not transcript:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transcript not found")
    if transcript.get("audio_file_path"):
        storage_service.delete(transcript["audio_file_path"])
    await db.transcripts.delete_one({"_id": transcript["_id"]})
    return {"success": True}


@router.get("/api/transcripts/{transcript_id}/download/txt")
async def download_txt(transcript_id: str, current_user=Depends(get_current_user), db=Depends(get_database)):
    transcript = await db.transcripts.find_one(
        {"_id": parse_object_id(transcript_id), "user_id": parse_object_id(current_user["id"])}
    )
    if not transcript:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transcript not found")
    return PlainTextResponse(
        transcript["transcript_text"],
        media_type="text/plain",
        headers={"Content-Disposition": f'attachment; filename="{transcript_id}.txt"'},
    )


@router.get("/api/transcripts/{transcript_id}/download/pdf")
async def download_pdf(transcript_id: str, current_user=Depends(get_current_user), db=Depends(get_database)):
    transcript = await db.transcripts.find_one(
        {"_id": parse_object_id(transcript_id), "user_id": parse_object_id(current_user["id"])}
    )
    if not transcript:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transcript not found")
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    pdf.setTitle("Transcript")
    text_object = pdf.beginText(40, 800)
    for line in transcript["transcript_text"].splitlines() or [""]:
        text_object.textLine(line[:110])
    pdf.drawText(text_object)
    pdf.showPage()
    pdf.save()
    buffer.seek(0)
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{transcript_id}.pdf"'},
    )


@router.post("/api/internal/transcripts/{transcript_id}/notify")
async def internal_notify(
    transcript_id: str,
    internal=Depends(verify_internal_token),
    db=Depends(get_database),
):
    from app.services.socket_manager import emit_transcript_ready

    transcript = await db.transcripts.find_one({"_id": parse_object_id(transcript_id)})
    if not transcript:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transcript not found")
    payload = stringify_id(transcript)
    if payload.get("user_id"):
        await emit_transcript_ready(payload["user_id"], payload)
    return {"success": True}
