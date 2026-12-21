"""Response schema for stateless document extraction."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.core.upload_limits import MAX_EXTRACTED_CHARACTERS, MAX_PDF_PAGES


class DocumentExtractionResponse(BaseModel):
    """Extracted text and non-sensitive processing metadata."""

    model_config = ConfigDict(extra="forbid")

    document_type: Literal["pdf", "image"]
    extracted_text: str = Field(max_length=MAX_EXTRACTED_CHARACTERS)
    page_count: int = Field(ge=1, le=MAX_PDF_PAGES)
    character_count: int = Field(ge=0, le=MAX_EXTRACTED_CHARACTERS)
    extraction_method: Literal["native_text", "ocr", "mixed"]
    ocr_used: bool
    ocr_pages: list[int] = Field(default_factory=list, max_length=MAX_PDF_PAGES)