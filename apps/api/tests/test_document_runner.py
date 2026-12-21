"""Bounded document-worker queue tests without spawning parser processes."""

import asyncio

import pytest

from app.schemas.document import DocumentExtractionResponse
from app.services.documents import runner
from app.services.documents.errors import DocumentProcessingError


def extraction_result() -> DocumentExtractionResponse:
    return DocumentExtractionResponse(
        document_type="pdf",
        extracted_text="Worker test output",
        page_count=1,
        character_count=18,
        extraction_method="native_text",
        ocr_used=False,
    )


def test_document_queue_timeout_is_safe_and_preserves_occupied_permit(monkeypatch) -> None:
    async def scenario() -> None:
        semaphore = asyncio.Semaphore(1)
        await semaphore.acquire()
        monkeypatch.setattr(runner, "_PROCESSING_SEMAPHORE", semaphore)
        monkeypatch.setattr(runner, "MAX_DOCUMENT_QUEUE_WAIT_SECONDS", 0.01)

        with pytest.raises(DocumentProcessingError) as error:
            await runner.run_document_worker(b"document", "pdf")
        assert (error.value.status_code, error.value.code) == (503, "processing_queue_timeout")
        assert semaphore.locked()
        semaphore.release()

    asyncio.run(scenario())


@pytest.mark.parametrize("worker_fails", [False, True])
def test_document_permit_is_released_after_worker_success_and_failure(monkeypatch, worker_fails) -> None:
    async def scenario() -> None:
        semaphore = asyncio.Semaphore(1)
        monkeypatch.setattr(runner, "_PROCESSING_SEMAPHORE", semaphore)

        def fake_worker(_content, _kind):
            if worker_fails:
                raise DocumentProcessingError(422, "invalid_document")
            return extraction_result()

        monkeypatch.setattr(runner, "_run_worker", fake_worker)
        if worker_fails:
            with pytest.raises(DocumentProcessingError, match="invalid_document"):
                await runner.run_document_worker(b"document", "pdf")
        else:
            assert await runner.run_document_worker(b"document", "pdf") == extraction_result()

        await asyncio.wait_for(semaphore.acquire(), timeout=0.1)
        semaphore.release()

    asyncio.run(scenario())
