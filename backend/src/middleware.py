"""FastAPI middleware for request/response logging with timing."""

from __future__ import annotations

import logging
import time

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from src.logging_config import log_context

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log every HTTP request: method, path, status, duration, thread_id."""

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(self, request: Request, call_next) -> Response:
        start = time.perf_counter()

        # Extract thread_id from query params or JSON body for context correlation.
        # The AG-UI agent endpoint (POST /) carries thread_id inside the JSON body —
        # we skip parsing it to avoid consuming the stream; it's logged by the node.
        thread_id = request.query_params.get("thread_id", "")
        if thread_id:
            log_context.set(thread_id)

        try:
            response = await call_next(request)
        except Exception as exc:
            elapsed = (time.perf_counter() - start) * 1000
            logger.exception(
                "request failed",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "ms": round(elapsed, 1),
                },
            )
            raise

        elapsed = (time.perf_counter() - start) * 1000
        level = logging.WARNING if response.status_code >= 400 else logging.INFO
        logger.log(
            level,
            "request",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "ms": round(elapsed, 1),
            },
        )
        return response
