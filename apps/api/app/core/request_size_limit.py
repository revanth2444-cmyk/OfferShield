"""ASGI request-body limit for the document-upload route."""

from collections.abc import Awaitable, Callable
from typing import Any

from starlette.responses import JSONResponse

ASGIMessage = dict[str, Any]
Receive = Callable[[], Awaitable[ASGIMessage]]
Send = Callable[[ASGIMessage], Awaitable[None]]


class _BodyLimitExceeded(Exception):
    pass


class UploadBodyLimitMiddleware:
    """Reject oversized upload requests before multipart parsing begins."""

    def __init__(self, app: Callable[..., Awaitable[None]], *, path: str, max_bytes: int) -> None:
        self.app = app
        self.path = path
        self.max_bytes = max_bytes

    async def __call__(self, scope: dict[str, Any], receive: Receive, send: Send) -> None:
        if scope.get("type") != "http" or scope.get("path") != self.path:
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))
        content_length = headers.get(b"content-length")
        if content_length is not None:
            try:
                declared_size = int(content_length)
            except ValueError:
                await JSONResponse({"detail": "Invalid upload request"}, status_code=400)(scope, receive, send)
                return
            if declared_size < 0:
                await JSONResponse({"detail": "Invalid upload request"}, status_code=400)(scope, receive, send)
                return
            if declared_size > self.max_bytes:
                await JSONResponse({"detail": "Upload request too large"}, status_code=413)(scope, receive, send)
                return

        received_size = 0
        response_started = False

        async def limited_receive() -> ASGIMessage:
            nonlocal received_size
            message = await receive()
            if message.get("type") == "http.request":
                received_size += len(message.get("body", b""))
                if received_size > self.max_bytes:
                    raise _BodyLimitExceeded
            return message

        async def tracked_send(message: ASGIMessage) -> None:
            nonlocal response_started
            if message.get("type") == "http.response.start":
                response_started = True
            await send(message)

        try:
            await self.app(scope, limited_receive, tracked_send)
        except _BodyLimitExceeded:
            if not response_started:
                await JSONResponse({"detail": "Upload request too large"}, status_code=413)(scope, receive, send)