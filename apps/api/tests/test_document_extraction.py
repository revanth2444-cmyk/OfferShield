"""Generated in-memory PDF/image extraction tests."""

from io import BytesIO
import shutil
import subprocess

import pymupdf
from PIL import Image, ImageDraw, ImageFont
import pytest

from app.services.documents import extraction
from app.services.documents.errors import DocumentProcessingError
from app.services.documents.extraction import extract_document, normalize_image_to_png


def make_text_pdf(text: str = "OfferShield employment offer document with native searchable text.") -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), text, fontsize=12)
    return document.tobytes()


def make_text_image(*, image_format: str = "PNG") -> bytes:
    image = Image.new("RGB", (1000, 260), "white")
    draw = ImageDraw.Draw(image)
    draw.text((40, 80), "OfferShield OCR Sample 4827", fill="black", font=ImageFont.load_default(size=48))
    output = BytesIO()
    image.save(output, format=image_format)
    return output.getvalue()


def has_english_tesseract() -> bool:
    executable = shutil.which("tesseract")
    if not executable:
        return False
    try:
        result = subprocess.run([executable, "--list-langs"], capture_output=True, timeout=5, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0 and b"eng" in result.stdout


def test_extracts_native_pdf_text_page_by_page() -> None:
    result = extract_document(make_text_pdf(), "pdf")

    assert result.document_type == "pdf"
    assert result.page_count == 1
    assert "OfferShield employment offer" in result.extracted_text
    assert result.extraction_method == "native_text"
    assert result.ocr_used is False
    assert result.character_count == len(result.extracted_text)


def test_scanned_pdf_uses_ocr_path(monkeypatch: pytest.MonkeyPatch) -> None:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_image(page.rect, stream=make_text_image())
    scanned_pdf = document.tobytes()
    document.close()
    calls: list[tuple[int, bool]] = []

    def fake_ocr_page(page, *, full: bool) -> str:
        calls.append((page.number, full))
        return "Recognized OfferShield scanned offer text"

    monkeypatch.setattr(extraction, "_ocr_page", fake_ocr_page)
    result = extract_document(scanned_pdf, "pdf")

    assert calls == [(0, False)]
    assert result.extraction_method == "ocr"
    assert result.ocr_pages == [1]
    assert "scanned offer text" in result.extracted_text


@pytest.mark.skipif(not has_english_tesseract(), reason="Tesseract with English language data is unavailable")
def test_scanned_pdf_ocr_with_installed_tesseract() -> None:
    document = pymupdf.open()
    page = document.new_page(width=1000, height=300)
    page.insert_image(page.rect, stream=make_text_image())
    scanned_pdf = document.tobytes()
    document.close()

    result = extract_document(scanned_pdf, "pdf")

    assert result.ocr_used is True
    assert result.ocr_pages == [1]
    assert "OfferShield" in result.extracted_text


def test_normalizes_webp_to_png_in_memory() -> None:
    normalized = normalize_image_to_png(make_text_image(image_format="WEBP"))
    with Image.open(BytesIO(normalized)) as image:
        assert image.format == "PNG"
        assert image.size == (1000, 260)


def test_extracts_text_from_image_via_ocr_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(extraction, "_ocr_page", lambda page, *, full: "Recognized image offer text")

    result = extract_document(make_text_image(), "image")

    assert result.document_type == "image"
    assert result.extraction_method == "ocr"
    assert result.ocr_used is True
    assert result.ocr_pages == [1]
    assert result.extracted_text == "Recognized image offer text"


def test_image_ocr_with_installed_tesseract() -> None:
    if not has_english_tesseract():
        pytest.skip("Tesseract with English language data is unavailable")

    result = extract_document(make_text_image(), "image")

    assert result.ocr_used is True
    assert "OfferShield" in result.extracted_text


def test_rejects_images_over_twenty_five_megapixels(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(extraction, "MAX_IMAGE_PIXELS", 100)
    with pytest.raises(DocumentProcessingError) as error:
        normalize_image_to_png(make_text_image())
    assert (error.value.status_code, error.value.code) == (413, "image_dimensions_exceeded")


def test_rejects_malformed_pdf_without_parser_details() -> None:
    with pytest.raises(DocumentProcessingError) as error:
        extract_document(b"%PDF-not-a-valid-document", "pdf")
    assert error.value.code == "invalid_document"
    assert "PDF" not in str(error.value)


def test_rejects_encrypted_pdf() -> None:
    document = pymupdf.open()
    document.new_page().insert_text((72, 72), "Private offer")
    encrypted = document.tobytes(
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        owner_pw="owner-test-only",
        user_pw="user-test-only",
    )
    document.close()

    with pytest.raises(DocumentProcessingError) as error:
        extract_document(encrypted, "pdf")
    assert (error.value.status_code, error.value.code) == (422, "encrypted_document")


def test_rejects_pdf_over_twenty_pages() -> None:
    document = pymupdf.open()
    for _ in range(21):
        document.new_page().insert_text((72, 72), "Text page")
    content = document.tobytes()
    document.close()

    with pytest.raises(DocumentProcessingError) as error:
        extract_document(content, "pdf")
    assert (error.value.status_code, error.value.code) == (413, "page_limit_exceeded")


def test_rejects_extracted_text_over_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakePage:
        def get_text(self, kind: str) -> str:
            return "x" * 10_001

    class FakeDocument:
        needs_pass = False

        def __enter__(self):
            return self

        def __exit__(self, *_args) -> None:
            return None

        def __len__(self) -> int:
            return 20

        def __iter__(self):
            return iter(FakePage() for _ in range(20))

    monkeypatch.setattr(extraction.pymupdf, "open", lambda **_kwargs: FakeDocument())
    with pytest.raises(DocumentProcessingError) as error:
        extract_document(b"%PDF-1.7", "pdf")
    assert (error.value.status_code, error.value.code) == (413, "extracted_text_too_large")