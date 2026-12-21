"""API contract, request limit, generic error and resource cleanup tests."""

import asyncio
from io import BytesIO

from fastapi.testclient import TestClient
from starlette.datastructures import Headers, UploadFile

from app.api.routes import documents
from app.core.upload_limits import MAX_REQUEST_BODY_BYTES, MAX_UPLOAD_BYTES
from app.main import app
from app.schemas.document import DocumentExtractionResponse
from app.services.documents.errors import DocumentProcessingError


def successful_result() -> DocumentExtractionResponse:
    return DocumentExtractionResponse(
        document_type="pdf",
        extracted_text="A valid offer document.",
        page_count=1,
        character_count=23,
        extraction_method="native_text",
        ocr_used=False,
        ocr_pages=[],
    )


def test_api_returns_extraction_text_and_metadata(monkeypatch) -> None:
    async def fake_worker(content: bytes, kind: str) -> DocumentExtractionResponse:
        assert content.startswith(b"%PDF-")
        assert kind == "pdf"
        return successful_result()

    monkeypatch.setattr(documents, "run_document_worker", fake_worker)
    with TestClient(app) as client:
        response = client.post(
            "/documents/extract",
            files={"file": ("offer.pdf", b"%PDF-1.7", "application/pdf")},
        )

    assert response.status_code == 200
    assert response.json() == {
        "document_type": "pdf",
        "extracted_text": "A valid offer document.",
        "page_count": 1,
        "character_count": 23,
        "extraction_method": "native_text",
        "ocr_used": False,
        "ocr_pages": [],
    }


def test_api_rejects_invalid_signature(monkeypatch) -> None:
    with TestClient(app) as client:
        response = client.post(
            "/documents/extract",
            files={"file": ("offer.pdf", b"not a PDF", "application/pdf")},
        )
    assert response.status_code == 422
    assert response.json() == {"detail": "invalid_document"}


def test_api_rejects_unsupported_file_type() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/documents/extract",
            files={"file": ("offer.docx", b"PK\x03\x04", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        )
    assert response.status_code == 415
    assert response.json() == {"detail": "unsupported_file_type"}


def test_api_rejects_empty_file() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/documents/extract",
            files={"file": ("offer.pdf", b"", "application/pdf")},
        )
    assert response.status_code == 400
    assert response.json() == {"detail": "empty_file"}


def test_api_rejects_file_over_ten_mib() -> None:
    content = b"%PDF-" + b"x" * MAX_UPLOAD_BYTES
    with TestClient(app) as client:
        response = client.post(
            "/documents/extract",
            files={"file": ("offer.pdf", content, "application/pdf")},
        )
    assert response.status_code == 413
    assert response.json() == {"detail": "file_too_large"}


def test_api_rejects_request_body_over_limit() -> None:
    body = b"x" * (MAX_REQUEST_BODY_BYTES + 1)
    with TestClient(app) as client:
        response = client.post(
            "/documents/extract",
            content=body,
            headers={"content-type": "multipart/form-data; boundary=unused"},
        )
    assert response.status_code == 413
    assert response.json() == {"detail": "Upload request too large"}


def test_api_returns_generic_processing_failure(monkeypatch) -> None:
    async def failing_worker(_content: bytes, _kind: str) -> DocumentExtractionResponse:
        raise DocumentProcessingError(503, "processing_unavailable")

    monkeypatch.setattr(documents, "run_document_worker", failing_worker)
    with TestClient(app) as client:
        response = client.post(
            "/documents/extract",
            files={"file": ("offer.pdf", b"%PDF-1.7", "application/pdf")},
        )
    assert response.status_code == 503
    assert response.json() == {"detail": "processing_unavailable"}
    assert "filesystem" not in response.text.lower()


def test_api_closes_upload_file_on_success(monkeypatch) -> None:
    async def fake_worker(_content: bytes, _kind: str) -> DocumentExtractionResponse:
        return successful_result()

    monkeypatch.setattr(documents, "run_document_worker", fake_worker)
    upload = UploadFile(
        filename="offer.pdf",
        file=BytesIO(b"%PDF-1.7"),
        headers=Headers({"content-type": "application/pdf"}),
    )

    response = asyncio.run(documents.extract_uploaded_document(upload))

    assert response.extracted_text == "A valid offer document."
    assert upload.file.closed


def test_api_closes_upload_file_on_validation_failure() -> None:
    upload = UploadFile(
        filename="offer.pdf",
        file=BytesIO(b"invalid"),
        headers=Headers({"content-type": "application/pdf"}),
    )

    try:
        asyncio.run(documents.extract_uploaded_document(upload))
    except Exception:
        pass

    assert upload.file.closed