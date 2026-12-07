import time
from celery import Celery
from app.config import settings
from app.logger import json_logger

celery_app = Celery("week7_worker", broker=settings.REDIS_URL, backend=settings.REDIS_URL)


@celery_app.task(name="app.worker.reindex_tenant_docs")
def reindex_tenant_docs(tenant_id: int) -> dict:
  json_logger.info(f"[celery] reindex tenant={tenant_id} started")
  time.sleep(2)
  json_logger.info(f"[celery] reindex tenant={tenant_id} finished")
  return {"tenant_id": tenant_id, "status": "reindexed"}