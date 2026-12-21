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
    candidate_finding = AnalysisFinding(
        category=IndicatorCategory.SUSPICIOUS_URL,
        severity=FindingSeverity.HIGH,
        explanation="Unsupported claim.",
        supporting_evidence=[item],
    )
    assert validate_ai_candidates(AnalysisCandidateFindings(findings=[candidate_finding]), "Pay a fee", None) == []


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
