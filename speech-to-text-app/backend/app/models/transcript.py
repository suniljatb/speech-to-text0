from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel


class TranscriptOut(BaseModel):
    id: str
    user_id: str
    audio_file_path: Optional[str] = None
    language: str
    transcript_text: str
    created_at: datetime
    status: Literal["processing", "completed", "failed"]
    source: Literal["upload", "microphone", "developer_api"] = "upload"
    title: Optional[str] = None
