import os
import tempfile
from pathlib import Path
from threading import Lock

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from faster_whisper import WhisperModel


def env_flag(name: str, default: str) -> bool:
    return os.getenv(name, default).strip().lower() in {"1", "true", "yes", "on"}


def env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    value = int(raw)
    return default if value <= 0 else value


CPU_COUNT = os.cpu_count() or 4
DEFAULT_CPU_THREADS = max(1, CPU_COUNT - 1)
DEFAULT_NUM_WORKERS = 2 if CPU_COUNT >= 8 else 1

MODEL_NAME = os.getenv("ASR_MODEL_NAME", "tiny")
ASR_DEVICE = os.getenv("ASR_DEVICE", "cpu")
ASR_COMPUTE_TYPE = os.getenv("ASR_COMPUTE_TYPE", "int8")
ASR_CPU_THREADS = env_int("ASR_CPU_THREADS", DEFAULT_CPU_THREADS)
ASR_NUM_WORKERS = env_int("ASR_NUM_WORKERS", DEFAULT_NUM_WORKERS)
ASR_BEAM_SIZE = env_int("ASR_BEAM_SIZE", 1)
ASR_BEST_OF = env_int("ASR_BEST_OF", 1)
ASR_VAD_FILTER = env_flag("ASR_VAD_FILTER", "false")
PRELOAD_MODEL = env_flag("ASR_PRELOAD_ON_STARTUP", "true")

LANGUAGE_MAP = {
    "en": "en",
    "hi": "hi",
    "es": "es",
    "fr": "fr",
    "de": "de",
    "ta": "ta",
    "bn": "bn",
}

app = FastAPI(title="SpeechToText ML Service")
_model: WhisperModel | None = None
_model_error: str | None = None
_load_lock = Lock()


def load_model() -> WhisperModel:
    global _model, _model_error
    if _model is not None:
        return _model

    with _load_lock:
        if _model is not None:
            return _model
        try:
            _model = WhisperModel(
                MODEL_NAME,
                device=ASR_DEVICE,
                compute_type=ASR_COMPUTE_TYPE,
                cpu_threads=ASR_CPU_THREADS,
                num_workers=ASR_NUM_WORKERS,
            )
            _model_error = None
            return _model
        except Exception as exc:
            _model_error = str(exc)
            raise


@app.on_event("startup")
async def preload_model():
    if PRELOAD_MODEL:
        try:
            load_model()
        except Exception:
            pass


def transcribe_audio(raw_bytes: bytes, suffix: str, language: str, target_language: str | None = None) -> str:
    if language not in LANGUAGE_MAP:
        raise HTTPException(status_code=400, detail=f"Unsupported language '{language}'")
    if target_language and target_language not in LANGUAGE_MAP:
        raise HTTPException(status_code=400, detail=f"Unsupported target language '{target_language}'")
    if target_language and target_language != "en":
        raise HTTPException(status_code=400, detail="Language conversion currently supports English output only")

    with tempfile.TemporaryDirectory() as tmpdir:
        source = Path(tmpdir) / f"input{suffix}"
        source.write_bytes(raw_bytes)
        model = load_model()
        segments, _ = model.transcribe(
            str(source),
            language=LANGUAGE_MAP[language],
            task="translate" if target_language and target_language != language else "transcribe",
            beam_size=ASR_BEAM_SIZE,
            best_of=ASR_BEST_OF,
            temperature=0.0,
            condition_on_previous_text=False,
            vad_filter=ASR_VAD_FILTER,
        )
        text = " ".join(segment.text.strip() for segment in segments if segment.text.strip()).strip()
        if not text:
            return ""
        text = text[0].upper() + text[1:]
        if text[-1] not in ".!?":
            text += "."
        return text


@app.get("/health")
async def health():
    return {
        "status": "ok" if _model is not None or not PRELOAD_MODEL else "degraded",
        "model": MODEL_NAME,
        "device": ASR_DEVICE,
        "compute_type": ASR_COMPUTE_TYPE,
        "preload_on_startup": PRELOAD_MODEL,
        "beam_size": ASR_BEAM_SIZE,
        "best_of": ASR_BEST_OF,
        "vad_filter": ASR_VAD_FILTER,
        "model_loaded": _model is not None,
        "supported_languages": list(LANGUAGE_MAP.keys()),
        "error": _model_error,
    }


@app.post("/transcribe/file")
async def transcribe_file(language: str = Form(...), target_language: str | None = Form(None), file: UploadFile = File(...)):
    try:
        content = await file.read()
        suffix = Path(file.filename).suffix or ".wav"
        text = transcribe_audio(content, suffix, language, target_language)
        return {"text": text}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Transcription failed: {exc}") from exc


@app.post("/transcribe/chunk")
async def transcribe_chunk(
    language: str = Form(...),
    stream_id: str = Form(...),
    target_language: str | None = Form(None),
    file: UploadFile = File(...),
):
    try:
        content = await file.read()
        suffix = Path(file.filename).suffix or ".webm"
        text = transcribe_audio(content, suffix, language, target_language)
        return {"stream_id": stream_id, "text": text}
    except HTTPException:
        raise
    except Exception:
        return {"stream_id": stream_id, "text": ""}
