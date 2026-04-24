import httpx
from fastapi import HTTPException, status

from app.config import get_settings

settings = get_settings()


async def transcribe_chunk_bytes(filename: str, content: bytes, language: str, stream_id: str) -> str:
    try:
        async with httpx.AsyncClient(timeout=120) as client:
            files = {"file": (filename, content)}
            data = {"language": language, "stream_id": stream_id}
            response = await client.post(f"{settings.ml_service_url}/transcribe/chunk", data=data, files=files)
            response.raise_for_status()
            return response.json()["text"]
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"ML service unavailable at {settings.ml_service_url}: {exc}",
        ) from exc
