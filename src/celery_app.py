import os

from celery import Celery

redis_host = os.getenv("REDIS_HOST", "localhost")
redis_url = f"redis://{redis_host}:6379/0"

app = Celery(
    "book_scraper",
    broker=redis_url,
    backend=redis_url,
)

app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,
    task_soft_time_limit=240,
    worker_max_tasks_per_child=50,
    worker_prefetch_multiplier=4,
    result_expires=3600,
)

app.autodiscover_tasks(["tasks"])
