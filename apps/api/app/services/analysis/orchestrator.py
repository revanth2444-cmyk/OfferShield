"""Coordinate deterministic rules, optional Gemini candidates, and scoring."""

from __future__ import annotations

from app.schemas.analysis import (
    MAX_EVIDENCE_ITEMS,
    AnalysisEvidence,
    AnalysisFinding,
    AnalysisResponse,
    EvidenceDetector,
)
from app.services.analysis.candidate_validation import validate_ai_candidates
from app.services.analysis.gemini_client import GeminiAnalysisError, GeminiClient
from app.services.analysis.rules import detect_indicators
from app.services.analysis.scoring import score_analysis


def _with_ai_limitation(response: AnalysisResponse, limitation: str) -> AnalysisResponse:
    return response.model_copy(update={"limitations": [limitation, *response.limitations]})


def _with_supplementary_findings(
    response: AnalysisResponse,
    ai_findings: list[AnalysisFinding],
) -> AnalysisResponse:
    """Add validated AI observations without allowing them to affect scoring."""
    if not ai_findings:
        return response

    findings = [*response.findings, *ai_findings]

    evidence: list[AnalysisEvidence] = []
    seen_evidence: set[tuple[object, str, object, EvidenceDetector]] = set()
    for finding in findings:
        for item in finding.supporting_evidence:
            key = (item.source, item.quotation, item.category, item.detector)
            if key not in seen_evidence:
                seen_evidence.add(key)
                evidence.append(item)

    return AnalysisResponse.model_validate(
        {
            **response.model_dump(),
            "findings": findings,
            "evidence": evidence,
            "limitations": [
                *response.limitations,
                "Validated Gemini observations are supplementary and do not affect the deterministic score or risk label.",
            ],
        }
    )


async def analyze_recruitment(
    recruitment_message: str | None,
    document_text: str | None = None,
    *,
    gemini_client: GeminiClient | None = None,
) -> AnalysisResponse:
    """Run local rules, optionally add validated AI candidates, then score.

    Provider failures and over-limit inputs return a deterministic-only report
    with an explicit limitation. The score and label always come from the
    deterministic scoring service.
    """
    deterministic = detect_indicators(recruitment_message, document_text)
    client = gemini_client or GeminiClient()

    if not (recruitment_message or "").strip() and not (document_text or "").strip():
        return score_analysis(recruitment_message, deterministic, document_text)

    try:
        candidates = await client.find_candidates(recruitment_message, document_text)
    except GeminiAnalysisError as error:
        message = str(error)
        if "above the configured limit" in message:
            limitation = "Gemini analysis was skipped because the combined text exceeded its configured input limit; this report uses deterministic rules only."
        elif "timed out" in message:
            limitation = "Gemini analysis timed out; this report uses deterministic rules only."
        else:
            limitation = "Gemini analysis was unavailable or returned invalid output; this report uses deterministic rules only."
        return _with_ai_limitation(score_analysis(recruitment_message, deterministic, document_text), limitation)

    deterministic_response = score_analysis(
        recruitment_message,
        deterministic,
        document_text,
    )

    remaining_evidence_items = max(
        0,
        MAX_EVIDENCE_ITEMS - len(deterministic_response.evidence),
    )

    ai_findings = validate_ai_candidates(
        candidates,
        recruitment_message,
        document_text,
        deterministic,
        max_evidence_items=remaining_evidence_items,
    )

    if candidates.findings and remaining_evidence_items == 0:
        return _with_ai_limitation(
            deterministic_response,
            "Gemini observations were omitted because deterministic evidence filled the report's evidence capacity.",
        )

    return _with_supplementary_findings(deterministic_response, ai_findings)
