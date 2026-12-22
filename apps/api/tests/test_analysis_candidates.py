"""Exact-source and provenance validation for Gemini candidate findings."""

from app.schemas.analysis import (
    AnalysisCandidateFindings,
    AnalysisEvidence,
    AnalysisFinding,
    EvidenceDetector,
    EvidenceSource,
    FindingSeverity,
    IndicatorCategory,
)
from app.services.analysis.candidate_validation import validate_ai_candidates
from app.services.analysis.rules import detect_indicators


def candidate(category, source, quote, *, severity=FindingSeverity.HIGH, explanation="Model supplied factual claim."):
    return AnalysisFinding(
        category=category,
        severity=severity,
        explanation=explanation,
        supporting_evidence=[AnalysisEvidence(source=source, quotation=quote, category=category)],
    )


def test_valid_candidate_is_downgraded_and_gets_local_cautious_explanation() -> None:
    text = "Message says to send an OTP before interview."
    candidates = AnalysisCandidateFindings(
        findings=[candidate(IndicatorCategory.SENSITIVE_INFORMATION, EvidenceSource.MESSAGE, "send an OTP")]
    )

    result = validate_ai_candidates(candidates, text, None)

    assert len(result) == 1
    assert result[0].severity is FindingSeverity.LOW
    assert "Model supplied factual claim" not in result[0].explanation
    assert "candidate signal" in result[0].explanation
    assert result[0].supporting_evidence[0].detector is EvidenceDetector.GEMINI_CANDIDATE
    assert result[0].supporting_evidence[0].quotation == "send an OTP"


def test_fabricated_quote_is_rejected() -> None:
    candidates = AnalysisCandidateFindings(
        findings=[candidate(IndicatorCategory.ADVANCE_PAYMENT, EvidenceSource.MESSAGE, "Pay a registration fee")]
    )
    assert validate_ai_candidates(candidates, "No payment request appears here.", None) == []


def test_quote_from_wrong_source_is_rejected() -> None:
    candidates = AnalysisCandidateFindings(
        findings=[candidate(IndicatorCategory.SUSPICIOUS_URL, EvidenceSource.DOCUMENT, "https://bit.ly/role")]
    )
    assert validate_ai_candidates(candidates, "https://bit.ly/role", "No link in document.") == []


def test_evidence_category_mismatch_rejects_candidate() -> None:
    item = AnalysisEvidence(
        source=EvidenceSource.MESSAGE,
        quotation="Pay a fee",
        category=IndicatorCategory.ADVANCE_PAYMENT,
    )
    candidate_finding = AnalysisFinding.model_construct(
        category=IndicatorCategory.SUSPICIOUS_URL,
        severity=FindingSeverity.HIGH,
        explanation="Unsupported claim.",
        supporting_evidence=[item],
    )
    malformed_candidates = AnalysisCandidateFindings.model_construct(
        findings=[candidate_finding]
    )
    assert validate_ai_candidates(malformed_candidates, "Pay a fee", None) == []


def test_candidate_without_evidence_is_rejected() -> None:
    unsupported = AnalysisFinding(
        category=IndicatorCategory.POSSIBLE_IMPERSONATION,
        severity=FindingSeverity.HIGH,
        explanation="The company identity is fake.",
    )
    assert validate_ai_candidates(AnalysisCandidateFindings(findings=[unsupported]), "A recruiter wrote.", None) == []


def test_duplicate_candidate_categories_and_quotes_are_suppressed() -> None:
    text = "An upfront fee may be requested."
    candidates = AnalysisCandidateFindings(
        findings=[
            candidate(IndicatorCategory.ADVANCE_PAYMENT, EvidenceSource.MESSAGE, "upfront fee", severity=FindingSeverity.MEDIUM),
            candidate(IndicatorCategory.ADVANCE_PAYMENT, EvidenceSource.MESSAGE, "upfront fee", severity=FindingSeverity.HIGH),
        ]
    )

    result = validate_ai_candidates(candidates, text, None)

    assert len(result) == 1
    assert result[0].severity is FindingSeverity.LOW
    assert [e.quotation for e in result[0].supporting_evidence] == ["upfront fee"]


def test_exact_quote_already_attributed_to_rules_is_not_misattributed_as_ai() -> None:
    message = "Pay a $40 registration fee to proceed."
    deterministic = detect_indicators(message)
    category = IndicatorCategory.ADVANCE_PAYMENT
    candidates = AnalysisCandidateFindings(
        findings=[candidate(category, EvidenceSource.MESSAGE, "Pay a $40 registration fee")]
    )

    result = validate_ai_candidates(candidates, message, None, deterministic)

    assert result == []
    assert deterministic[0].supporting_evidence[0].detector is EvidenceDetector.DETERMINISTIC_RULES


def test_distinct_ai_quote_keeps_gemini_provenance_when_category_is_already_deterministic() -> None:
    message = "Pay a $40 registration fee to proceed. The recruiter repeated that a registration fee is needed."
    deterministic = detect_indicators(message)
    candidates = AnalysisCandidateFindings(
        findings=[candidate(IndicatorCategory.ADVANCE_PAYMENT, EvidenceSource.MESSAGE, "a registration fee is needed")]
    )

    result = validate_ai_candidates(candidates, message, None, deterministic)

    assert len(result) == 1
    assert result[0].severity is FindingSeverity.LOW
    assert result[0].supporting_evidence[0].detector is EvidenceDetector.GEMINI_CANDIDATE


def test_phase6_candidate_validation_respects_shared_evidence_budget() -> None:
    message = "An upfront fee may be requested. The recruiter also asks for an OTP."
    candidates = AnalysisCandidateFindings(
        findings=[
            candidate(
                IndicatorCategory.ADVANCE_PAYMENT,
                EvidenceSource.MESSAGE,
                "upfront fee",
            ),
            candidate(
                IndicatorCategory.SENSITIVE_INFORMATION,
                EvidenceSource.MESSAGE,
                "asks for an OTP",
            ),
        ]
    )

    result = validate_ai_candidates(
        candidates,
        message,
        None,
        max_evidence_items=1,
    )

    assert len(result) == 1
    assert result[0].category is IndicatorCategory.ADVANCE_PAYMENT
    assert len(result[0].supporting_evidence) == 1
    assert result[0].supporting_evidence[0].detector is EvidenceDetector.GEMINI_CANDIDATE

    no_capacity = validate_ai_candidates(
        candidates,
        message,
        None,
        max_evidence_items=0,
    )
    assert no_capacity == []

def test_invalid_quote_after_evidence_budget_is_exhausted_rejects_candidate() -> None:
    message = "The recruiter requests an upfront fee."

    candidate_finding = AnalysisFinding(
        category=IndicatorCategory.ADVANCE_PAYMENT,
        severity=FindingSeverity.HIGH,
        explanation="Untrusted model explanation.",
        supporting_evidence=[
            AnalysisEvidence(
                source=EvidenceSource.MESSAGE,
                quotation="upfront fee",
                category=IndicatorCategory.ADVANCE_PAYMENT,
            ),
            AnalysisEvidence(
                source=EvidenceSource.MESSAGE,
                quotation="fabricated recruiter guarantee",
                category=IndicatorCategory.ADVANCE_PAYMENT,
            ),
        ],
    )

    result = validate_ai_candidates(
        AnalysisCandidateFindings(findings=[candidate_finding]),
        message,
        None,
        max_evidence_items=1,
    )

    assert result == []
