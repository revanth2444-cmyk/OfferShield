"""Bounded, time-limited subprocess execution for untrusted document parsing."""

import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any

from app.core.upload_limits import MAX_DOCUMENT_QUEUE_WAIT_SECONDS, MAX_PROCESSING_SECONDS
from app.schemas.document import DocumentExtractionResponse
from app.services.documents.errors import DocumentProcessingError
from app.services.documents.validation import DocumentKind

_API_ROOT = Path(__file__).resolve().parents[3]
_PROCESSING_SEMAPHORE = asyncio.Semaphore(2)


def _worker_environment() -> dict[str, str]:
    """Pass only runtime paths and OCR configuration, never application secrets."""
    allowed_names = ("PATH", "SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "TEMP", "TMP", "TESSDATA_PREFIX")
    return {name: os.environ[name] for name in allowed_names if os.environ.get(name)}


def _run_worker(content: bytes, kind: DocumentKind) -> DocumentExtractionResponse:
    command = [sys.executable, "-m", "app.services.documents.worker", kind]
    try:
        completed = subprocess.run(
            command,
            input=content,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            cwd=_API_ROOT,
            env=_worker_environment(),
            timeout=MAX_PROCESSING_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired:
        raise DocumentProcessingError(504, "processing_timeout") from None
    except OSError:
        raise DocumentProcessingError(503, "processing_unavailable") from None

    if completed.returncode != 0:
        raise DocumentProcessingError(503, "processing_unavailable")
    try:
        payload: dict[str, Any] = json.loads(completed.stdout)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise DocumentProcessingError(503, "processing_unavailable") from None

    if payload.get("ok") is True:
        try:
            return DocumentExtractionResponse.model_validate(payload["result"])
        except Exception:
            raise DocumentProcessingError(503, "processing_unavailable") from None

    status_code = payload.get("status_code")
    code = payload.get("code")
    if isinstance(status_code, int) and isinstance(code, str) and code.isascii() and code.replace("_", "").isalnum():
        raise DocumentProcessingError(status_code, code)
    raise DocumentProcessingError(503, "processing_unavailable")


async def run_document_worker(content: bytes, kind: DocumentKind) -> DocumentExtractionResponse:
    """Run at most two isolated parsers concurrently and retain the slot until exit."""
    try:
        async with asyncio.timeout(MAX_DOCUMENT_QUEUE_WAIT_SECONDS):
            await _PROCESSING_SEMAPHORE.acquire()
    except TimeoutError:
        raise DocumentProcessingError(503, "processing_queue_timeout") from None

    try:
        task = asyncio.create_task(asyncio.to_thread(_run_worker, content, kind))
        try:
            return await asyncio.shield(task)
        except asyncio.CancelledError:
            while not task.done():
                try:
                    await asyncio.shield(task)
                except asyncio.CancelledError:
                    continue
                except Exception:
                    break
            raise
    finally:
        _PROCESSING_SEMAPHORE.release()
