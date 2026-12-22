"""Validation tests for the Phase 11.1 analysis contracts."""

import pytest
from pydantic import ValidationError

from app.schemas.analysis import (
    MAX_COMPANY_NAME_LENGTH,
    MAX_EVIDENCE_QUOTATION_LENGTH,
    MAX_EXPLANATION_LENGTH,
    MAX_RECRUITMENT_MESSAGE_LENGTH,
    MAX_RECRUITMENT_URL_LENGTH,
    AnalysisEvidence,
    AnalysisFinding,
    AnalysisRequest,
    AnalysisResponse,
    EvidenceDetector,
    EvidenceSource,
    FindingSeverity,
    IndicatorCategory,
    RiskLabel,
)


def test_risk_labels_have_exact_supported_values() -> None:
    assert {label.value for label in RiskLabel} == {
        "low_risk",
        "medium_risk",
        "high_risk",
        "insufficient_evidence",
    }


def test_indicator_categories_cover_approved_signals() -> None:
    assert {category.value for category in IndicatorCategory} == {
        "advance_payment",
        "unrealistic_compensation",
        "urgency_and_pressure",
        "sensitive_information",
        "suspicious_communication_channel",
        "recruitment_inconsistency",
        "possible_impersonation",
        "suspicious_url",
    }


def test_request_accepts_message_and_optional_fields() -> None:
    request = AnalysisRequest(
        recruitment_message="Please review this employment opportunity.",
        company_name="Example Company",
        recruitment_url="https://jobs.example.test/role",
    )
    assert request.recruitment_message.startswith("Please review")
    assert request.company_name == "Example Company"
    assert request.recruitment_url == "https://jobs.example.test/role"


@pytest.mark.parametrize("message", [None, "", " \t\r\n"])
def test_request_rejects_missing_or_blank_message_without_document(message: str | None) -> None:
    with pytest.raises(ValidationError):
        AnalysisRequest(recruitment_message=message)


def test_request_accepts_blank_message_when_route_confirms_document_context() -> None:
    request = AnalysisRequest.model_validate(
        {"recruitment_message": "  ", "company_name": None, "recruitment_url": None},
        context={"document_supplied": True},
    )
    assert request.recruitment_message == "  "


@pytest.mark.parametrize(
    ("field", "maximum"),
    [
        ("recruitment_message", MAX_RECRUITMENT_MESSAGE_LENGTH),
        ("company_name", MAX_COMPANY_NAME_LENGTH),
        ("recruitment_url", MAX_RECRUITMENT_URL_LENGTH),
    ],
)
def test_request_rejects_overlong_fields(field: str, maximum: int) -> None:
    values = {"recruitment_message": "A sufficiently long message."}
    values[field] = "x" * (maximum + 1)
    with pytest.raises(ValidationError):
        AnalysisRequest.model_validate(values)


def test_request_rejects_arbitrary_fields_and_non_string_coercion() -> None:
    with pytest.raises(ValidationError):
        AnalysisRequest(recruitment_message="Valid message", unexpected="value")
    with pytest.raises(ValidationError):
        AnalysisRequest.model_validate({"recruitment_message": 123})


def test_evidence_model_validates_source_category_and_quote() -> None:
    evidence = AnalysisEvidence(
        source=EvidenceSource.DOCUMENT,
        quotation="Pay a registration fee before the interview.",
        category=IndicatorCategory.ADVANCE_PAYMENT,
    )
    assert evidence.source is EvidenceSource.DOCUMENT
    assert evidence.category is IndicatorCategory.ADVANCE_PAYMENT


@pytest.mark.parametrize(
    "payload",
    [
        {"source": "email", "quotation": "quoted text", "category": "advance_payment"},
        {"source": "message", "quotation": "quoted text", "category": "unknown"},
        {"source": "message", "quotation": "   ", "category": "advance_payment"},
        {"source": "message", "quotation": "x" * (MAX_EVIDENCE_QUOTATION_LENGTH + 1), "category": "advance_payment"},
        {"source": "message", "quotation": "quoted text", "category": "advance_payment", "extra": True},
    ],
)
def test_evidence_rejects_invalid_or_overlong_values(payload: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        AnalysisEvidence.model_validate(payload)


def test_finding_validates_severity_explanation_and_defaults_evidence() -> None:
    finding = AnalysisFinding(
        category=IndicatorCategory.URGENCY_AND_PRESSURE,
        severity=FindingSeverity.MEDIUM,
        explanation="The message applies pressure to act quickly.",
    )
    assert finding.supporting_evidence == []


@pytest.mark.parametrize(
    "payload",
    [
        {"category": "advance_payment", "severity": "critical", "explanation": "Explanation."},
        {"category": "advance_payment", "severity": "high", "explanation": "  "},
        {"category": "advance_payment", "severity": "high", "explanation": "x" * (MAX_EXPLANATION_LENGTH + 1)},
        {"category": "advance_payment", "severity": "high", "explanation": "Valid", "extra": "no"},
    ],
)
def test_finding_rejects_invalid_severity_or_explanation(payload: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        AnalysisFinding.model_validate(payload)


def valid_response_payload() -> dict[str, object]:
    return {
        "risk_label": "medium_risk",
        "score": 42,
        "summary": "The submitted material contains a payment request.",
        "findings": [
            {
                "category": "advance_payment",
                "severity": "medium",
                "explanation": "A fee is requested before recruitment proceeds.",
                "supporting_evidence": [
                    {
                        "source": "message",
                        "quotation": "Pay a registration fee first.",
                        "category": "advance_payment",
                    }
                ],
            }
        ],
        "evidence": [
            {
                "source": "message",
                "quotation": "Pay a registration fee first.",
                "category": "advance_payment",
            }
        ],
        "recommendations": ["Confirm the request through an independently obtained company contact."],
        "limitations": ["This analysis is based only on the material provided."],
    }


def test_response_accepts_full_contract_and_safe_collection_defaults() -> None:
    response = AnalysisResponse.model_validate(valid_response_payload())
    assert response.risk_label is RiskLabel.MEDIUM_RISK
    assert response.score == 42
    assert response.findings[0].supporting_evidence[0].source is EvidenceSource.MESSAGE

    minimal = AnalysisResponse(
        risk_label=RiskLabel.INSUFFICIENT_EVIDENCE,
        score=0,
        summary="There is not enough information to assess the opportunity.",
        limitations=["Only limited information was supplied."],
    )
    assert minimal.findings == []
    assert minimal.evidence == []
    assert minimal.recommendations == []


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("risk_label", "safe"),
        ("score", -1),
        ("score", 101),
        ("score", "42"),
        ("summary", "  "),
        ("limitations", []),
        ("unexpected", "value"),
    ],
)
def test_response_rejects_invalid_label_score_or_fields(field: str, value: object) -> None:
    payload = valid_response_payload()
    payload[field] = value
    with pytest.raises(ValidationError):
        AnalysisResponse.model_validate(payload)


def test_response_rejects_overlong_recommendations_and_limitations() -> None:
    payload = valid_response_payload()
    payload["recommendations"] = ["x" * 501]
    with pytest.raises(ValidationError):
        AnalysisResponse.model_validate(payload)

    payload = valid_response_payload()
    payload["limitations"] = ["x" * 501]
    with pytest.raises(ValidationError):
        AnalysisResponse.model_validate(payload)

def test_finding_rejects_evidence_from_a_different_category() -> None:
    with pytest.raises(ValidationError, match="supporting evidence category"):
        AnalysisFinding(
            category=IndicatorCategory.ADVANCE_PAYMENT,
            severity=FindingSeverity.HIGH,
            explanation="A payment request was detected.",
            supporting_evidence=[
                AnalysisEvidence(
                    source=EvidenceSource.MESSAGE,
                    quotation="Send your UPI PIN.",
                    category=IndicatorCategory.SENSITIVE_INFORMATION,
                )
            ],
        )


def test_response_rejects_report_evidence_that_differs_from_finding_evidence() -> None:
    payload = valid_response_payload()
    payload["evidence"] = [
        {
            "source": "document",
            "quotation": "Send your UPI PIN.",
            "category": "sensitive_information",
        }
    ]
    with pytest.raises(ValidationError, match="report evidence must include"):
        AnalysisResponse.model_validate(payload)


def test_response_allows_additional_report_evidence_without_a_finding() -> None:
    payload = valid_response_payload()
    payload["evidence"].append(
        {
            "source": "document",
            "quotation": "The offer document contains another relevant detail.",
            "category": "recruitment_inconsistency",
            "detector": "gemini_candidate",
        }
    )

    response = AnalysisResponse.model_validate(payload)

    assert len(response.findings) == 1
    assert len(response.evidence) == 2
    assert response.evidence[1].source is EvidenceSource.DOCUMENT
    assert response.evidence[1].detector is EvidenceDetector.GEMINI_CANDIDATE


def test_response_rejects_duplicate_report_evidence() -> None:
    payload = valid_response_payload()
    payload["evidence"] = [
        {
            "source": "message",
            "quotation": "Pay a registration fee first.",
            "category": "advance_payment",
        },
        {
            "source": "message",
            "quotation": "Pay a registration fee first.",
            "category": "advance_payment",
        },
    ]
    with pytest.raises(ValidationError, match="must not contain duplicate"):
        AnalysisResponse.model_validate(payload)


def test_response_rejects_duplicate_category_with_same_provenance() -> None:
    payload = valid_response_payload()
    second = {
        "category": "advance_payment",
        "severity": "high",
        "explanation": "A second deterministic payment observation.",
        "supporting_evidence": [
            {
                "source": "document",
                "quotation": "Pay another registration fee.",
                "category": "advance_payment",
            }
        ],
    }
    payload["findings"] = [payload["findings"][0], second]
    payload["evidence"] = [
        *payload["evidence"],
        *second["supporting_evidence"],
    ]
    with pytest.raises(ValidationError, match="duplicate finding category"):
        AnalysisResponse.model_validate(payload)


def test_response_allows_same_category_with_distinct_detector_provenance() -> None:
    payload = valid_response_payload()
    supplementary = {
        "category": "advance_payment",
        "severity": "low",
        "explanation": "A supplementary AI observation warrants review.",
        "supporting_evidence": [
            {
                "source": "document",
                "quotation": "Pay a processing fee.",
                "category": "advance_payment",
                "detector": "gemini_candidate",
            }
        ],
    }
    payload["findings"] = [*payload["findings"], supplementary]
    payload["evidence"] = [
        *payload["evidence"],
        *supplementary["supporting_evidence"],
    ]

    response = AnalysisResponse.model_validate(payload)

    assert len(response.findings) == 2
    assert response.findings[0].category is response.findings[1].category
    assert response.findings[0].supporting_evidence[0].detector is EvidenceDetector.DETERMINISTIC_RULES
    assert response.findings[1].supporting_evidence[0].detector is EvidenceDetector.GEMINI_CANDIDATE


def test_response_accepts_empty_findings_and_empty_evidence() -> None:
    response = AnalysisResponse(
        risk_label=RiskLabel.INSUFFICIENT_EVIDENCE,
        score=0,
        summary="There is not enough information to assess the opportunity.",
        findings=[],
        evidence=[],
        limitations=["Only limited information was supplied."],
    )
    assert response.findings == []
    assert response.evidence == []
