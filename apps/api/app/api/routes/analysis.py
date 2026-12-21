"""Multipart API endpoint for stateless recruitment analysis."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import ValidationError
from starlette.datastructures import UploadFile as StarletteUploadFile

from app.core.upload_limits import MAX_ANALYSIS_TEXT_FIELD_BYTES, MAX_UPLOAD_BYTES
from app.schemas.analysis import AnalysisRequest, AnalysisResponse
from app.services.analysis.orchestrator import analyze_recruitment
from app.services.documents.errors import DocumentProcessingError
from app.services.documents.runner import run_document_worker
from app.services.documents.validation import validate_upload


router = APIRouter(tags=["analysis"])

_FORM_FIELDS = {
    "recruitment_message",
    "company_name",
    "recruiter_information",
    "recruitment_url",
    "offer_document",
}


def _message_context(request_data: AnalysisRequest) -> str:
    """Combine submitted text fields while keeping their exact contents intact."""
    sections: list[tuple[str, str | None]] = [
        ("Recruitment message", request_data.recruitment_message),
        ("Company name", request_data.company_name),
        ("Recruiter information", request_data.recruiter_information),
        ("Recruitment URL", request_data.recruitment_url),
    ]
    present = [f"{label}:\n{value}" for label, value in sections if value is not None and value != ""]
    return "\n\n".join(present)


@router.post(
    "/analysis",
    response_model=AnalysisResponse,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "multipart/form-data": {
                    "schema": {
                        "type": "object",
                        "properties": {
                            "recruitment_message": {"type": "string", "maxLength": 100_000},
                            "company_name": {"type": "string", "maxLength": 200},
                            "recruiter_information": {"type": "string", "maxLength": 10_000},
                            "recruitment_url": {"type": "string", "maxLength": 2_048},
                            "offer_document": {"type": "string", "format": "binary"},
                        },
                        "additionalProperties": False,
                    },
                    "encoding": {"offer_document": {"contentType": "application/pdf, image/png, image/jpeg, image/webp"}},
                }
            },
        }
    },
)
async def create_analysis(request: Request) -> AnalysisResponse:
    """Analyze user-provided form text and an optional unretained document."""
    if not request.headers.get("content-type", "").lower().startswith("multipart/form-data"):
        raise HTTPException(status_code=415, detail="multipart_form_required")

    upload: StarletteUploadFile | None = None
    try:
        async with request.form(
            max_files=1,
            max_fields=4,
            # Multipart limits count raw bytes; Pydantic below enforces the
            # per-field character limits after UTF-8 decoding.
            max_part_size=MAX_ANALYSIS_TEXT_FIELD_BYTES,
        ) as form:
            pairs = list(form.multi_items())
            if any(name not in _FORM_FIELDS for name, _value in pairs):
                raise HTTPException(status_code=422, detail="invalid_analysis_request")
            names = [name for name, _value in pairs]
            if len(names) != len(set(names)):
                raise HTTPException(status_code=422, detail="invalid_analysis_request")

            values = {name: value for name, value in pairs}
            upload_value = values.pop("offer_document", None)
            if upload_value is not None and not isinstance(upload_value, StarletteUploadFile):
                raise HTTPException(status_code=422, detail="invalid_analysis_request")
            upload = upload_value

            if any(not isinstance(value, str) for value in values.values()):
                raise HTTPException(status_code=422, detail="invalid_analysis_request")

            try:
                request_data = AnalysisRequest.model_validate(
                    values,
                    context={"document_supplied": upload is not None},
                )
            except ValidationError:
                raise HTTPException(status_code=422, detail="invalid_analysis_request") from None

            document_text: str | None = None
            if upload is not None:
                content = await upload.read(MAX_UPLOAD_BYTES + 1)
                validated_upload = validate_upload(content, upload.filename, upload.content_type)
                extracted = await run_document_worker(content, validated_upload.kind)
                document_text = extracted.extracted_text

            message_text = _message_context(request_data)
            try:
                return await analyze_recruitment(message_text, document_text)
            except Exception:
                raise HTTPException(status_code=503, detail="analysis_unavailable") from None
    except HTTPException:
        raise
    except DocumentProcessingError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.code) from None
    except Exception:
        # Multipart parser errors and unexpected failures must not echo body data.
        raise HTTPException(status_code=400, detail="invalid_analysis_request") from None
    finally:
        if upload is not None:
            try:
                await upload.close()
            except Exception:
                pass
