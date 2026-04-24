from celery import Celery

from app.config import get_settings

settings = get_settings()

celery_app = Celery("speech_to_text", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.task_routes = {"app.celery_worker.process_transcription": {"queue": "transcription"}}
celery_app.conf.imports = ("app.celery_worker",)
