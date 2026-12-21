"""PyMuPDF extraction with bounded image normalization and conditional OCR."""

from __future__ import annotations

from io import BytesIO
import os
import warnings

import pymupdf
from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.upload_limits import (
    MAX_EXTRACTED_CHARACTERS,
    MAX_IMAGE_PIXELS,
    MAX_PDF_PAGES,
    MIN_NATIVE_TEXT_CHARACTERS,
    OCR_DPI,
    OCR_LANGUAGE,
)
from app.schemas.document import DocumentExtractionResponse
from app.services.documents.errors import DocumentProcessingError
from app.services.documents.validation import DocumentKind


_IMAGE_FORMATS = {"PNG": ".png", "JPEG": ".jpg", "WEBP": ".webp"}


def normalize_image_to_png(content: bytes) -> bytes:
    """Verify, bound and normalize supported images, including WEBP, in memory."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(content)) as image:
                image_format = image.format
                width, height = image.size
                if image_format not in _IMAGE_FORMATS:
                    raise DocumentProcessingError(422, "invalid_document")
                if width < 1 or height < 1 or width * height > MAX_IMAGE_PIXELS:
                    raise DocumentProcessingError(413, "image_dimensions_exceeded")
                image.verify()

            with Image.open(BytesIO(content)) as image:
                normalized = ImageOps.exif_transpose(image).convert("RGB")
                output = BytesIO()
                normalized.save(output, format="PNG", optimize=False)
                return output.getvalue()
    except DocumentProcessingError:
        raise
    except (Image.DecompressionBombError, Image.DecompressionBombWarning, UnidentifiedImageError, OSError, ValueError):
        raise DocumentProcessingError(422, "invalid_document") from None


def _ocr_page(page: pymupdf.Page, *, full: bool) -> str:
    try:
        tessdata = os.environ.get("TESSDATA_PREFIX") or None
        text_page = page.get_textpage_ocr(
            language=OCR_LANGUAGE,
            dpi=OCR_DPI,
            full=full,
            tessdata=tessdata,
        )
        return page.get_text("text", textpage=text_page)
    except Exception:
        raise DocumentProcessingError(503, "ocr_unavailable") from None


def _check_text_size(text: str) -> None:
    if len(text) > MAX_EXTRACTED_CHARACTERS:
        raise DocumentProcessingError(413, "extracted_text_too_large")


def _extract_pdf(content: bytes) -> DocumentExtractionResponse:
    try:
        document = pymupdf.open(stream=content, filetype="pdf")
    except Exception:
        raise DocumentProcessingError(422, "invalid_document") from None

    with document:
        if document.needs_pass:
            raise DocumentProcessingError(422, "encrypted_document")
        page_count = len(document)
        if page_count < 1:
            raise DocumentProcessingError(422, "invalid_document")
        if page_count > MAX_PDF_PAGES:
            raise DocumentProcessingError(413, "page_limit_exceeded")

        page_texts: list[str] = []
        ocr_pages: list[int] = []
        native_text_pages: list[bool] = []
        total_characters = 0
        for page_number, page in enumerate(document, start=1):
            try:
                native_text = page.get_text("text")
            except Exception:
                raise DocumentProcessingError(422, "invalid_document") from None

            page_text = native_text
            native_text_pages.append(len(native_text.strip()) >= MIN_NATIVE_TEXT_CHARACTERS)
            if len(native_text.strip()) < MIN_NATIVE_TEXT_CHARACTERS:
                page_text = _ocr_page(page, full=False)
                ocr_pages.append(page_number)
                if len(page_text.strip()) < len(native_text.strip()):
                    page_text = native_text

            total_characters += len(page_text)
            if total_characters > MAX_EXTRACTED_CHARACTERS:
                raise DocumentProcessingError(413, "extracted_text_too_large")
            page_texts.append(page_text.strip())

    extracted_text = "\n\n".join(text for text in page_texts if text)
    _check_text_size(extracted_text)
    if not ocr_pages:
        method = "native_text"
    elif any(native_text_pages):
        method = "mixed"
    else:
        method = "ocr"
    return DocumentExtractionResponse(
        document_type="pdf",
        extracted_text=extracted_text,
        page_count=page_count,
        character_count=len(extracted_text),
        extraction_method=method,
        ocr_used=bool(ocr_pages),
        ocr_pages=ocr_pages,
    )


def _extract_image(content: bytes) -> DocumentExtractionResponse:
    normalized = normalize_image_to_png(content)
    try:
        with pymupdf.open(stream=normalized, filetype="png") as document:
            if len(document) != 1:
                raise DocumentProcessingError(422, "invalid_document")
            page = document[0]
            extracted_text = _ocr_page(page, full=True).strip()
    except DocumentProcessingError:
        raise
    except Exception:
        raise DocumentProcessingError(422, "invalid_document") from None

    _check_text_size(extracted_text)
    return DocumentExtractionResponse(
        document_type="image",
        extracted_text=extracted_text,
        page_count=1,
        character_count=len(extracted_text),
        extraction_method="ocr",
        ocr_used=True,
        ocr_pages=[1],
    )


def extract_document(content: bytes, kind: DocumentKind) -> DocumentExtractionResponse:
    """Extract native text and OCR only when required."""
    if kind == "pdf":
        return _extract_pdf(content)
    return _extract_image(content)
