"""Stateless multipart document extraction endpoint."""

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.core.upload_limits import MAX_UPLOAD_BYTES
from app.schemas.document import DocumentExtractionResponse
from app.services.documents.errors import DocumentProcessingError
from app.services.documents.runner import run_document_worker
from app.services.documents.validation import validate_upload

router = APIRouter(tags=["documents"])


@router.post("/documents/extract", response_model=DocumentExtractionResponse)
async def extract_uploaded_document(file: UploadFile = File(...)) -> DocumentExtractionResponse:
    """Validate and extract a document without retaining its contents."""
    try:
        content = await file.read(MAX_UPLOAD_BYTES + 1)
        validated = validate_upload(content, file.filename, file.content_type)
        return await run_document_worker(content, validated.kind)
    except DocumentProcessingError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.code) from None
    finally:
        await file.close()