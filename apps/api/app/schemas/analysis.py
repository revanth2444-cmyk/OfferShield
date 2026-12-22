"""Validated request and response contracts for recruitment fraud analysis."""

from enum import StrEnum
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, model_validator

from app.core.upload_limits import (
    MAX_ANALYSIS_COMPANY_NAME_CHARACTERS,
    MAX_ANALYSIS_MESSAGE_CHARACTERS,
    MAX_ANALYSIS_RECRUITER_INFORMATION_CHARACTERS,
    MAX_ANALYSIS_URL_CHARACTERS,
)


MAX_RECRUITMENT_MESSAGE_LENGTH = MAX_ANALYSIS_MESSAGE_CHARACTERS
MAX_COMPANY_NAME_LENGTH = MAX_ANALYSIS_COMPANY_NAME_CHARACTERS
MAX_RECRUITER_INFORMATION_LENGTH = MAX_ANALYSIS_RECRUITER_INFORMATION_CHARACTERS
MAX_RECRUITMENT_URL_LENGTH = MAX_ANALYSIS_URL_CHARACTERS
MAX_EVIDENCE_QUOTATION_LENGTH = 2_000
MAX_EXPLANATION_LENGTH = 2_000
MAX_SUMMARY_LENGTH = 4_000
MAX_RECOMMENDATION_LENGTH = 500
MAX_LIMITATION_LENGTH = 500
MAX_FINDINGS = 50
MAX_EVIDENCE_ITEMS = 100
MAX_RECOMMENDATIONS = 20
MAX_LIMITATIONS = 20


class RiskLabel(StrEnum):
    LOW_RISK = "low_risk"
    MEDIUM_RISK = "medium_risk"
    HIGH_RISK = "high_risk"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


class IndicatorCategory(StrEnum):
    ADVANCE_PAYMENT = "advance_payment"
    UNREALISTIC_COMPENSATION = "unrealistic_compensation"
    URGENCY_AND_PRESSURE = "urgency_and_pressure"
    SENSITIVE_INFORMATION = "sensitive_information"
    SUSPICIOUS_COMMUNICATION_CHANNEL = "suspicious_communication_channel"
    RECRUITMENT_INCONSISTENCY = "recruitment_inconsistency"
    POSSIBLE_IMPERSONATION = "possible_impersonation"
    SUSPICIOUS_URL = "suspicious_url"


class EvidenceSource(StrEnum):
    MESSAGE = "message"
    DOCUMENT = "document"


class EvidenceDetector(StrEnum):
    DETERMINISTIC_RULES = "deterministic_rules"
    GEMINI_CANDIDATE = "gemini_candidate"


class FindingSeverity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class StrictSchema(BaseModel):
    """Shared settings that reject undeclared input fields."""

    model_config = ConfigDict(extra="forbid")


class AnalysisRequest(StrictSchema):
    """Analysis inputs; uploaded document bytes belong to the future API route."""

    recruitment_message: str | None = Field(default=None, max_length=MAX_RECRUITMENT_MESSAGE_LENGTH)
    company_name: str | None = Field(default=None, max_length=MAX_COMPANY_NAME_LENGTH)
    recruiter_information: str | None = Field(default=None, max_length=MAX_RECRUITER_INFORMATION_LENGTH)
    recruitment_url: str | None = Field(default=None, max_length=MAX_RECRUITMENT_URL_LENGTH)

    @model_validator(mode="after")
    def require_message_or_document(self, info: ValidationInfo) -> Self:
        has_message = self.recruitment_message is not None and bool(self.recruitment_message.strip())
        document_supplied = bool((info.context or {}).get("document_supplied", False))
        if not has_message and not document_supplied:
            raise ValueError("recruitment_message must contain text when no document is supplied")
        return self


class AnalysisEvidence(StrictSchema):
    """A short exact quotation tied to one source and one indicator category."""

    source: EvidenceSource
    quotation: str = Field(strict=True, min_length=1, max_length=MAX_EVIDENCE_QUOTATION_LENGTH)
    category: IndicatorCategory
    detector: EvidenceDetector = EvidenceDetector.DETERMINISTIC_RULES

    @model_validator(mode="after")
    def quotation_must_not_be_blank(self) -> Self:
        if not self.quotation.strip():
            raise ValueError("quotation must contain non-whitespace text")
        return self


class AnalysisFinding(StrictSchema):
    category: IndicatorCategory
    severity: FindingSeverity
    explanation: str = Field(strict=True, min_length=1, max_length=MAX_EXPLANATION_LENGTH)
    supporting_evidence: list[AnalysisEvidence] = Field(default_factory=list, max_length=MAX_EVIDENCE_ITEMS)

    @model_validator(mode="after")
    def validate_explanation_and_evidence_category(self) -> Self:
        if not self.explanation.strip():
            raise ValueError("explanation must contain non-whitespace text")
        if any(item.category is not self.category for item in self.supporting_evidence):
            raise ValueError("supporting evidence category must match its finding category")
        return self


class AnalysisCandidateFindings(StrictSchema):
    """Gemini-only candidate envelope; intentionally has no score or label."""

    findings: list[AnalysisFinding] = Field(default_factory=list, max_length=len(IndicatorCategory))


class AnalysisResponse(StrictSchema):
    risk_label: RiskLabel
    score: int = Field(strict=True, ge=0, le=100)
    summary: str = Field(strict=True, min_length=1, max_length=MAX_SUMMARY_LENGTH)
    findings: list[AnalysisFinding] = Field(default_factory=list, max_length=MAX_FINDINGS)
    evidence: list[AnalysisEvidence] = Field(default_factory=list, max_length=MAX_EVIDENCE_ITEMS)
    recommendations: list[str] = Field(default_factory=list, max_length=MAX_RECOMMENDATIONS)
    limitations: list[str] = Field(min_length=1, max_length=MAX_LIMITATIONS)

    @model_validator(mode="after")
    def validate_report_consistency(self) -> Self:
        if not self.summary.strip():
            raise ValueError("summary must contain non-whitespace text")
        if any(not item.strip() or len(item) > MAX_RECOMMENDATION_LENGTH for item in self.recommendations):
            raise ValueError("recommendations must be nonblank and within the length limit")
        if any(not item.strip() or len(item) > MAX_LIMITATION_LENGTH for item in self.limitations):
            raise ValueError("limitations must be nonblank and within the length limit")

        finding_keys: set[tuple[IndicatorCategory, tuple[str, ...]]] = set()
        expected_evidence: list[tuple[str, str, str, str]] = []
        seen_evidence: set[tuple[str, str, str, str]] = set()

        for finding in self.findings:
            provenance = tuple(sorted({item.detector.value for item in finding.supporting_evidence}))
            finding_key = (finding.category, provenance)
            if finding_key in finding_keys:
                raise ValueError(
                    "duplicate finding category with the same evidence provenance"
                )
            finding_keys.add(finding_key)

            for item in finding.supporting_evidence:
                evidence_key = (
                    item.source.value,
                    item.quotation,
                    item.category.value,
                    item.detector.value,
                )
                if evidence_key not in seen_evidence:
                    seen_evidence.add(evidence_key)
                    expected_evidence.append(evidence_key)

        actual_evidence = [
            (
                item.source.value,
                item.quotation,
                item.category.value,
                item.detector.value,
            )
            for item in self.evidence
        ]

        if len(actual_evidence) != len(set(actual_evidence)):
            raise ValueError("report evidence must not contain duplicate entries")
        if not set(expected_evidence).issubset(set(actual_evidence)):
            raise ValueError(
                "report evidence must include all finding evidence"
            )

        return self
