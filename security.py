"""Simple per-IP rate limit for the public API."""

import os
import time
from collections import defaultdict, deque

from fastapi import Request
from fastapi.responses import JSONResponse

RATE_LIMIT = int(os.getenv("RATE_LIMIT", "10"))
WINDOW_SECONDS = 60
hits: dict[str, deque] = defaultdict(deque)


async def rate_limit(request: Request, call_next):
    if request.method == "POST" and request.url.path.startswith("/api/"):
        ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        queue = hits[ip]
        while queue and now - queue[0] > WINDOW_SECONDS:
            queue.popleft()
        if len(queue) >= RATE_LIMIT:
            return JSONResponse({"detail": "Too many requests. Please wait a minute."}, 429)
        queue.append(now)
    return await call_next(request)