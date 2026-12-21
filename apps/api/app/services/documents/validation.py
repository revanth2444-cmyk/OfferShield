"""Upload allowlist, media-type and signature validation."""

from dataclasses import dataclass
from typing import Literal

from app.core.upload_limits import MAX_UPLOAD_BYTES
from app.services.documents.errors import DocumentProcessingError

DocumentKind = Literal["pdf", "image"]

_ALLOWED_EXTENSIONS = {
    ".pdf": ("application/pdf", "pdf"),
    ".png": ("image/png", "image"),
    ".jpg": ("image/jpeg", "image"),
    ".jpeg": ("image/jpeg", "image"),
    ".webp": ("image/webp", "image"),
}
_GENERIC_MEDIA_TYPES = {"", "application/octet-stream"}


@dataclass(frozen=True)
class ValidatedUpload:
    kind: DocumentKind
    expected_media_type: str


def _safe_suffix(filename: str | None) -> str:
    if not filename or "\x00" in filename:
        raise DocumentProcessingError(400, "invalid_filename")
    if "/" in filename or "\\" in filename or ":" in filename or "." not in filename:
        raise DocumentProcessingError(415, "unsupported_file_type")
    return "." + filename.rsplit(".", 1)[-1].lower()


def _has_expected_signature(content: bytes, suffix: str) -> bool:
    if suffix == ".pdf":
        return b"%PDF-" in content[:1024]
    if suffix == ".png":
        return content.startswith(b"\x89PNG\r\n\x1a\n")
    if suffix in {".jpg", ".jpeg"}:
        return content.startswith(b"\xff\xd8\xff")
    if suffix == ".webp":
        return len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP"
    return False


def validate_upload(content: bytes, filename: str | None, declared_media_type: str | None) -> ValidatedUpload:
    """Validate a bounded upload without trusting its filename or MIME header."""
    if not content:
        raise DocumentProcessingError(400, "empty_file")
    if len(content) > MAX_UPLOAD_BYTES:
        raise DocumentProcessingError(413, "file_too_large")

    suffix = _safe_suffix(filename)
    allowed = _ALLOWED_EXTENSIONS.get(suffix)
    if allowed is None:
        raise DocumentProcessingError(415, "unsupported_file_type")

    expected_media_type, kind = allowed
    declared = (declared_media_type or "").split(";", 1)[0].strip().lower()
    if declared not in _GENERIC_MEDIA_TYPES and declared != expected_media_type:
        raise DocumentProcessingError(415, "media_type_mismatch")
    if not _has_expected_signature(content, suffix):
        raise DocumentProcessingError(422, "invalid_document")

    return ValidatedUpload(kind=kind, expected_media_type=expected_media_type)  # type: ignore[arg-type]
