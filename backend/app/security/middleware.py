"""Production security middleware: HTTP security headers, rate limiting, and log redaction."""

from __future__ import annotations

import os
import re
import time
from collections import defaultdict, deque
from typing import Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

_SECRET_REDACTION_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(Bearer\s+)[A-Za-z0-9\-_\.]{10,}", re.IGNORECASE), r"\1[REDACTED]"),
    (re.compile(r"(X-Admin-Key['\"]?\s*[:=]\s*['\"]?)[^\s,'\"]+", re.IGNORECASE), r"\1[REDACTED]"),
    (re.compile(r"sk-[A-Za-z0-9]{16,}"), "[REDACTED_API_KEY]"),
    (re.compile(r"(postgresql(?:\+psycopg2)?://[^:\s]+:)[^@\s]+(@)", re.IGNORECASE), r"\1[REDACTED]\2"),
    (re.compile(r"\b\d{14}\b"), "[REDACTED_NATIONAL_ID]"),
)


def redact_sensitive_text(message: str) -> str:
    """Redact credentials, API keys, DB passwords, and Egyptian National IDs from logs."""
    cleaned = message or ""
    for pattern, replacement in _SECRET_REDACTION_PATTERNS:
        cleaned = pattern.sub(replacement, cleaned)
    return cleaned


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach baseline OWASP HTTP security headers to every API response."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy", "geolocation=(), microphone=(), camera=()"
        )
        if os.getenv("ENVIRONMENT", "development").strip().lower() in {"production", "prod"}:
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response


class SlidingWindowRateLimitMiddleware(BaseHTTPMiddleware):
    """Per-IP sliding-window rate limiter for public citizen endpoints.

    Automatically bypassed when `RATE_LIMIT_ENABLED=false` or `ENVIRONMENT=test`
    unless explicitly enabled via `RATE_LIMIT_ENABLED=true`.
    """

    def __init__(self, app, *, max_requests: int = 60, window_seconds: int = 60) -> None:
        super().__init__(app)
        self._max_requests = max(1, max_requests)
        self._window_seconds = max(1, window_seconds)
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def _is_enabled(self) -> bool:
        explicit = os.getenv("RATE_LIMIT_ENABLED")
        if explicit is not None:
            return explicit.strip().lower() in {"1", "true", "yes"}
        return os.getenv("ENVIRONMENT", "development").strip().lower() != "test"

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if not self._is_enabled() or request.url.path not in {"/api/v1/chat", "/api/v1/feedback"}:
            return await call_next(request)

        client_ip = (
            request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
            or (request.client.host if request.client else "unknown")
        )
        limit = int(os.getenv("RATE_LIMIT_REQUESTS_PER_MINUTE", str(self._max_requests)))
        now = time.monotonic()
        bucket = self._buckets[client_ip]
        cutoff = now - self._window_seconds
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= limit:
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Please try again shortly."},
            )
        bucket.append(now)
        return await call_next(request)
