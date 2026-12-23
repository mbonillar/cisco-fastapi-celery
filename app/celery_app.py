from celery import Celery

from app.config import get_settings

settings = get_settings()
celery_app = Celery(
    "network_lab",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.tasks"],
)
celery_app.conf.update(
    task_default_queue="network_collection",
    task_track_started=True,
    worker_prefetch_multiplier=1,
    result_expires=86400,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
)
