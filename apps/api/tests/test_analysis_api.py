"""HTTP contract tests for the multipart analysis endpoint."""

from __future__ import annotations

import asyncio

from fastapi.testclient import TestClient
from starlette.formparsers import SpooledTemporaryFile as _SpooledTemporaryFile

from app.api.routes import analysis
from app.core.upload_limits import MAX_ANALYSIS_REQUEST_BODY_BYTES, MAX_UPLOAD_BYTES
from app.core.request_size_limit import UploadBodyLimitMiddleware
from app.main import app
from app.schemas.analysis import (
    AnalysisEvidence,
    AnalysisFinding,
    AnalysisResponse,
    EvidenceDetector,
    EvidenceSource,
    FindingSeverity,
    IndicatorCategory,
    RiskLabel,
)
from app.services.documents.errors import DocumentProcessingError


client = TestClient(app)


def response_with_evidence() -> AnalysisResponse:
    quote = "Please pay a registration fee"
    return AnalysisResponse(
        risk_label=RiskLabel.LOW_RISK,
        score=0,
        summary="No significant indicators were detected in the submitted material.",
        findings=[
            AnalysisFinding(
                category=IndicatorCategory.ADVANCE_PAYMENT,
                severity=FindingSeverity.LOW,
                explanation="A candidate finding was retained with its source provenance.",
                supporting_evidence=[
                    AnalysisEvidence(
                        source=EvidenceSource.MESSAGE,
                        quotation=quote,
                        category=IndicatorCategory.ADVANCE_PAYMENT,
                        detector=EvidenceDetector.DETERMINISTIC_RULES,
                    )
                ],
            )
        ],
        evidence=[
            AnalysisEvidence(
                source=EvidenceSource.MESSAGE,
                quotation=quote,
                category=IndicatorCategory.ADVANCE_PAYMENT,
                detector=EvidenceDetector.DETERMINISTIC_RULES,
            )
        ],
        recommendations=[],
        limitations=["This assessment is based only on submitted content."],
    )


def test_text_only_multipart_submission_reaches_orchestrator(monkeypatch) -> None:
    calls = []

    async def fake_analyze(message, document_text=None):
        calls.append((message, document_text))
        return response_with_evidence()

    monkeypatch.setattr(analysis, "analyze_recruitment", fake_analyze)
    result = client.post(
        "/analysis",
        files=[
            ("recruitment_message", (None, "A role description with ordinary recruitment details.")),
            ("company_name", (None, "Example Hiring")),
            ("recruiter_information", (None, "Contact through the listed company channel.")),
            ("recruitment_url", (None, "https://example.test/jobs/role")),
        ],
    )

    assert result.status_code == 200
    assert calls == [
        (
            "Recruitment message:\nA role description with ordinary recruitment details.\n\n"
            "Company name:\nExample Hiring\n\n"
            "Recruiter information:\nContact through the listed company channel.\n\n"
            "Recruitment URL:\nhttps://example.test/jobs/role",
            None,
        )
    ]
    assert result.json()["findings"][0]["supporting_evidence"][0]["source"] == "message"
    assert result.json()["findings"][0]["supporting_evidence"][0]["detector"] == "deterministic_rules"


def test_multibyte_message_at_character_limit_reaches_orchestrator(monkeypatch) -> None:
    message = "😀" * 100_000
    calls = []

    async def fake_analyze(submitted_message, document_text=None):
        calls.append((submitted_message, document_text))
        return response_with_evidence()

    monkeypatch.setattr(analysis, "analyze_recruitment", fake_analyze)
    result = client.post(
        "/analysis",
        files=[("recruitment_message", (None, message))],
    )

    assert result.status_code == 200
    assert calls == [(f"Recruitment message:\n{message}", None)]


def test_multibyte_message_over_character_limit_is_rejected_safely() -> None:
    message = "😀" * 100_001
    result = client.post(
        "/analysis",
        files=[("recruitment_message", (None, message))],
    )

    assert result.status_code == 422
    assert message not in result.text


def test_document_is_validated_extracted_and_sent_to_orchestrator(monkeypatch) -> None:
    worker_calls = []
    analysis_calls = []

    async def fake_worker(content, kind):
        worker_calls.append((content, kind))
        return type("Extraction", (), {"extracted_text": "The offer document text."})()

    async def fake_analyze(message, document_text=None):
        analysis_calls.append((message, document_text))
        return response_with_evidence()

    monkeypatch.setattr(analysis, "run_document_worker", fake_worker)
    monkeypatch.setattr(analysis, "analyze_recruitment", fake_analyze)
    result = client.post(
        "/analysis",
        files=[
            ("recruitment_message", (None, "Please review the attached offer.")),
            ("offer_document", ("offer.pdf", b"%PDF-1.7 sample", "application/pdf")),
        ],
    )

    assert result.status_code == 200
    assert worker_calls == [(b"%PDF-1.7 sample", "pdf")]
    assert analysis_calls == [("Recruitment message:\nPlease review the attached offer.", "The offer document text.")]


def test_document_only_submission_is_supported(monkeypatch) -> None:
    calls = []

    async def fake_worker(_content, _kind):
        return type("Extraction", (), {"extracted_text": "Extracted offer content."})()

    async def fake_analyze(message, document_text=None):
        calls.append((message, document_text))
        return response_with_evidence()

    monkeypatch.setattr(analysis, "run_document_worker", fake_worker)
    monkeypatch.setattr(analysis, "analyze_recruitment", fake_analyze)
    result = client.post(
        "/analysis",
        files=[("offer_document", ("offer.pdf", b"%PDF-1.7 sample", "application/pdf"))],
    )

    assert result.status_code == 200
    assert calls == [("", "Extracted offer content.")]


def test_document_evidence_provenance_is_returned_unchanged(monkeypatch) -> None:
    document_quote = "The offer document text."
    response = AnalysisResponse(
        risk_label=RiskLabel.INSUFFICIENT_EVIDENCE,
        score=0,
        summary="There is not enough submitted information for a meaningful assessment.",
        findings=[],
        evidence=[
            AnalysisEvidence(
                source=EvidenceSource.DOCUMENT,
                quotation=document_quote,
                category=IndicatorCategory.RECRUITMENT_INCONSISTENCY,
                detector=EvidenceDetector.GEMINI_CANDIDATE,
            )
        ],
        recommendations=[],
        limitations=["Document evidence is limited to extracted text."],
    )

    async def fake_worker(_content, _kind):
        return type("Extraction", (), {"extracted_text": document_quote})()

    async def fake_analyze(_message, _document_text=None):
        return response

    monkeypatch.setattr(analysis, "run_document_worker", fake_worker)
    monkeypatch.setattr(analysis, "analyze_recruitment", fake_analyze)
    result = client.post(
        "/analysis",
        files=[("offer_document", ("offer.pdf", b"%PDF-1.7 sample", "application/pdf"))],
    )

    assert result.status_code == 200
    assert result.json()["evidence"] == [
        {
            "source": "document",
            "quotation": document_quote,
            "category": "recruitment_inconsistency",
            "detector": "gemini_candidate",
        }
    ]


def test_missing_or_whitespace_message_without_document_is_rejected_safely() -> None:
    secret = "private message text must not echo"
    result = client.post("/analysis", files=[("recruitment_message", (None, "   ")), ("company_name", (None, secret))])

    assert result.status_code == 422
    assert secret not in result.text
    assert "recruitment_message" not in result.text


def test_non_multipart_request_is_rejected_safely() -> None:
    result = client.post("/analysis", json={"recruitment_message": "private text"})
    assert result.status_code == 415
    assert "private text" not in result.text


def test_duplicate_and_unexpected_fields_are_rejected_without_echo() -> None:
    private = "private submitted content"
    duplicate = client.post(
        "/analysis",
        files=[("recruitment_message", (None, "A role message.")), ("recruitment_message", (None, private))],
    )
    unexpected = client.post(
        "/analysis",
        files=[("recruitment_message", (None, "A role message.")), ("unknown_field", (None, private))],
    )

    assert duplicate.status_code == unexpected.status_code == 422
    assert private not in duplicate.text + unexpected.text


def test_field_length_limits_are_enforced_safely() -> None:
    private = "R" * 10_001
    result = client.post(
        "/analysis",
        files=[("recruiter_information", (None, private)), ("offer_document", ("offer.pdf", b"%PDF-1.7", "application/pdf"))],
    )
    assert result.status_code == 422
    assert private not in result.text


def test_upload_signature_and_type_errors_are_safe() -> None:
    bad_signature = client.post(
        "/analysis",
        files=[("recruitment_message", (None, "Review this offer.")), ("offer_document", ("private.pdf", b"not a pdf", "application/pdf"))],
    )
    unsupported = client.post(
        "/analysis",
        files=[("recruitment_message", (None, "Review this offer.")), ("offer_document", ("private.exe", b"data", "application/octet-stream"))],
    )
    empty = client.post(
        "/analysis",
        files=[("recruitment_message", (None, "Review this offer.")), ("offer_document", ("empty.pdf", b"", "application/pdf"))],
    )

    assert bad_signature.status_code == 422
    assert unsupported.status_code == 415
    assert empty.status_code == 400
    assert "private.pdf" not in bad_signature.text
    assert "not a pdf" not in bad_signature.text


def test_oversized_file_and_request_are_rejected() -> None:
    oversized_file = client.post(
        "/analysis",
        files=[("recruitment_message", (None, "Review this offer.")), ("offer_document", ("large.pdf", b"%PDF-" + b"x" * MAX_UPLOAD_BYTES, "application/pdf"))],
    )
    assert oversized_file.status_code == 413
    oversized_body = client.post(
        "/analysis",
        content=b"x" * (MAX_ANALYSIS_REQUEST_BODY_BYTES + 1),
        headers={"content-type": "multipart/form-data; boundary=untrusted"},
    )
    assert oversized_body.status_code == 413
    assert "x" not in oversized_body.text


def test_streamed_body_overflow_without_content_length_is_rejected() -> None:
    async def scenario() -> None:
        messages = [
            {"type": "http.request", "body": b"123456", "more_body": True},
            {"type": "http.request", "body": b"789012", "more_body": True},
        ]
        sent = []

        async def receive():
            return messages.pop(0) if messages else {"type": "http.disconnect"}

        async def inner(scope, limited_receive, send):
            while True:
                message = await limited_receive()
                if message["type"] == "http.disconnect" or not message.get("more_body", False):
                    break

        async def send(message):
            sent.append(message)

        middleware = UploadBodyLimitMiddleware(inner, path="/analysis", max_bytes=10)
        await middleware(
            {"type": "http", "method": "POST", "path": "/analysis", "headers": []},
            receive,
            send,
        )
        assert sent[0]["status"] == 413
        assert b"too large" in sent[-1]["body"].lower()

    asyncio.run(scenario())


def test_multiple_uploaded_files_are_rejected_and_parser_closes_spooled_files(monkeypatch) -> None:
    opened = []

    def track_spooled_file(*args, **kwargs):
        file_obj = _SpooledTemporaryFile(*args, **kwargs)
        opened.append(file_obj)
        return file_obj

    import starlette.formparsers

    monkeypatch.setattr(starlette.formparsers, "SpooledTemporaryFile", track_spooled_file)
    result = client.post(
        "/analysis",
        files=[
            ("offer_document", ("one.pdf", b"%PDF-1.7", "application/pdf")),
            ("offer_document", ("two.pdf", b"%PDF-1.7", "application/pdf")),
        ],
    )
    assert result.status_code == 400
    assert opened
    assert all(file_obj.closed for file_obj in opened)


def test_extraction_errors_and_timeouts_use_safe_codes(monkeypatch) -> None:
    async def failed_worker(_content, _kind):
        raise DocumentProcessingError(503, "ocr_unavailable")

    monkeypatch.setattr(analysis, "run_document_worker", failed_worker)
    response = client.post(
        "/analysis",
        files=[("offer_document", ("offer.pdf", b"%PDF-1.7", "application/pdf"))],
    )
    assert response.status_code == 503
    assert response.json() == {"detail": "ocr_unavailable"}

    async def timeout_worker(_content, _kind):
        raise DocumentProcessingError(504, "processing_timeout")

    monkeypatch.setattr(analysis, "run_document_worker", timeout_worker)
    timeout_response = client.post(
        "/analysis",
        files=[("offer_document", ("offer.pdf", b"%PDF-1.7", "application/pdf"))],
    )
    assert timeout_response.status_code == 504
    assert timeout_response.json() == {"detail": "processing_timeout"}


def test_gemini_deterministic_fallback_response_passes_through(monkeypatch) -> None:
    fallback = response_with_evidence().model_copy(
        update={"limitations": ["Gemini was unavailable; deterministic analysis only was returned."]}
    )

    async def fake_analyze(_message, _document_text=None):
        return fallback

    monkeypatch.setattr(analysis, "analyze_recruitment", fake_analyze)
    result = client.post("/analysis", files=[("recruitment_message", (None, "A role description with sufficient details."))])
    assert result.status_code == 200
    assert result.json()["limitations"] == fallback.limitations
    assert result.json()["score"] == fallback.score


def test_generic_analysis_failure_is_sanitized(monkeypatch, caplog) -> None:
    secret = "private-recruitment-content"

    async def failed_analyze(_message, _document_text=None):
        raise RuntimeError(secret)

    monkeypatch.setattr(analysis, "analyze_recruitment", failed_analyze)
    result = client.post("/analysis", files=[("recruitment_message", (None, secret))])

    assert result.status_code == 503
    assert secret not in result.text
    assert secret not in caplog.text


def test_upload_is_closed_when_worker_fails(monkeypatch):
    closed = []
    original_close = analysis.StarletteUploadFile.close

    async def tracking_close(upload):
        closed.append(True)
        await original_close(upload)

    async def failed_worker(_content, _kind):
        raise DocumentProcessingError(422, "invalid_document")

    monkeypatch.setattr(analysis.StarletteUploadFile, "close", tracking_close)
    monkeypatch.setattr(analysis, "run_document_worker", failed_worker)
    result = client.post(
        "/analysis",
        files=[("offer_document", ("offer.pdf", b"%PDF-1.7", "application/pdf"))],
    )

    assert result.status_code == 422
    assert closed


def test_upload_is_closed_after_success_and_validation_failure(monkeypatch):
    closed = []
    original_close = analysis.StarletteUploadFile.close

    async def tracking_close(upload):
        closed.append(upload.filename)
        await original_close(upload)

    async def fake_worker(_content, _kind):
        return type("Extraction", (), {"extracted_text": "Extracted offer."})()

    async def fake_analyze(_message, _document_text=None):
        return response_with_evidence()

    monkeypatch.setattr(analysis.StarletteUploadFile, "close", tracking_close)
    monkeypatch.setattr(analysis, "run_document_worker", fake_worker)
    monkeypatch.setattr(analysis, "analyze_recruitment", fake_analyze)
    success = client.post(
        "/analysis",
        files=[("offer_document", ("success.pdf", b"%PDF-1.7", "application/pdf"))],
    )
    assert success.status_code == 200
    assert "success.pdf" in closed

    closed.clear()
    invalid = client.post(
        "/analysis",
        files=[("offer_document", ("invalid.pdf", b"wrong signature", "application/pdf"))],
    )
    assert invalid.status_code == 422
    assert "invalid.pdf" in closed


def test_existing_health_and_document_endpoints_remain_registered(monkeypatch) -> None:
    assert client.get("/health").status_code == 200

    async def fake_worker(_content, _kind):
        from app.schemas.document import DocumentExtractionResponse

        return DocumentExtractionResponse(
            document_type="pdf",
            extracted_text="Document endpoint remains available.",
            page_count=1,
            character_count=37,
            extraction_method="native_text",
            ocr_used=False,
        )

    from app.api.routes import documents

    monkeypatch.setattr(documents, "run_document_worker", fake_worker)
    document_response = client.post("/documents/extract", files={"file": ("offer.pdf", b"%PDF-1.7", "application/pdf")})
    assert document_response.status_code == 200
    assert document_response.json()["extracted_text"] == "Document endpoint remains available."
