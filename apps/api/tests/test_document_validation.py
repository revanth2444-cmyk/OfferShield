"""Upload allowlist and signature validation tests."""

import pytest

from app.core.upload_limits import MAX_UPLOAD_BYTES
from app.services.documents.errors import DocumentProcessingError
from app.services.documents.validation import validate_upload


@pytest.mark.parametrize(
    ("filename", "media_type", "content", "kind"),
    [
        ("offer.pdf", "application/pdf", b"%PDF-1.7\n", "pdf"),
        ("offer.png", "image/png", b"\x89PNG\r\n\x1a\n", "image"),
        ("offer.jpg", "image/jpeg", b"\xff\xd8\xff\xe0", "image"),
        ("offer.jpeg", "image/jpeg", b"\xff\xd8\xff\xe0", "image"),
        ("offer.webp", "image/webp", b"RIFF\x04\x00\x00\x00WEBP", "image"),
    ],
)
def test_accepts_allowlisted_types(filename, media_type, content, kind) -> None:
    assert validate_upload(content, filename, media_type).kind == kind


def test_accepts_missing_or_generic_mime_when_signature_matches() -> None:
    assert validate_upload(b"%PDF-1.7", "offer.pdf", "application/octet-stream").kind == "pdf"
    assert validate_upload(b"%PDF-1.7", "offer.pdf", None).kind == "pdf"


def test_rejects_invalid_signature() -> None:
    with pytest.raises(DocumentProcessingError) as error:
        validate_upload(b"not a pdf", "offer.pdf", "application/pdf")
    assert (error.value.status_code, error.value.code) == (422, "invalid_document")


def test_rejects_mismatched_declared_media_type() -> None:
    with pytest.raises(DocumentProcessingError) as error:
        validate_upload(b"%PDF-1.7", "offer.pdf", "image/png")
    assert error.value.code == "media_type_mismatch"


def test_rejects_unsupported_extension() -> None:
    with pytest.raises(DocumentProcessingError) as error:
        validate_upload(b"%PDF-1.7", "offer.exe", "application/pdf")
    assert (error.value.status_code, error.value.code) == (415, "unsupported_file_type")


def test_rejects_empty_upload() -> None:
    with pytest.raises(DocumentProcessingError) as error:
        validate_upload(b"", "offer.pdf", "application/pdf")
    assert error.value.code == "empty_file"


def test_rejects_file_over_ten_mib() -> None:
    with pytest.raises(DocumentProcessingError) as error:
        validate_upload(b"%PDF-" + b"x" * MAX_UPLOAD_BYTES, "offer.pdf", "application/pdf")
    assert (error.value.status_code, error.value.code) == (413, "file_too_large")


def test_rejects_unsafe_or_missing_filename() -> None:
    for filename in (None, "", "C:offer.pdf", "folder\\offer.pdf"):
        with pytest.raises(DocumentProcessingError):
            validate_upload(b"%PDF-1.7", filename, "application/pdf")