from redis import Redis
from rq import Queue

from config import REDIS_URL, RQ_QUEUE_NAME, PROCESSING_TIMEOUT_SECONDS
from observability import get_logger
from processor import process_upload

logger = get_logger("queue")


def get_queue() -> Queue:
    connection = Redis.from_url(REDIS_URL)
    logger.info("queue.connect", extra={"event": "queue.connect", "redis_url": REDIS_URL, "queue": RQ_QUEUE_NAME})
    return Queue(RQ_QUEUE_NAME, connection=connection)


def enqueue_process_upload(job_id: str, filepath: str, description: str) -> str:
    queue = get_queue()
    job = queue.enqueue(
        process_upload,
        job_id,
        filepath,
        description,
        job_timeout=f"{PROCESSING_TIMEOUT_SECONDS}s",
    )
    logger.info(
        "queue.enqueued",
        extra={"event": "queue.enqueued", "job_id": job_id, "rq_job_id": job.id, "queue": RQ_QUEUE_NAME},
    )
    return job.id
