from datetime import datetime, timezone
import json
import logging
import re
import time
import uuid
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware


class SecretMaskFilter(logging.Filter):
  PATTERN = re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)

  def filter(self, record: logging.LogRecord) -> bool:
    if isinstance(record.msg, str):
      record.msg = self.PATTERN.sub(r"\1[MASKED]", record.msg)
    return True


class JsonFormatter(logging.Formatter):
  def format(self, record: logging.LogRecord) -> str:
    if hasattr(record, "structured") and isinstance(record.structured, dict):
      return json.dumps(record.structured)
    return json.dumps({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "level": record.levelname,
        "message": record.getMessage(),
    })


def setup_logger() -> logging.Logger:
  logger = logging.getLogger("week7_json_logger")
  if not logger.handlers:
    logger.setLevel(logging.INFO)
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logger.addFilter(SecretMaskFilter())
    logger.addHandler(handler)
    logger.propagate = False
  return logger


json_logger = setup_logger()


class StructuredLoggingMiddleware(BaseHTTPMiddleware):
  async def dispatch(self, request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:4]
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000)

    response.headers["X-Request-ID"] = request_id
    user_id = getattr(request.state, "user_id", None)
    tenant_id = getattr(request.state, "tenant_id", None)

    json_logger.info(
        "request_log",
        extra={
            "structured": {
                "request_id": request_id,
                "user_id": user_id,
                "tenant_id": tenant_id,
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": duration_ms,
            }
        },
    )
    return response