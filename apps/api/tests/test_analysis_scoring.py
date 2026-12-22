"""Tests for transparent deterministic score calculation and report creation."""

from decimal import Decimal

import pytest

from app.schemas.analysis import (
    AnalysisEvidence,
    AnalysisFinding,
    EvidenceSource,
    FindingSeverity,
    IndicatorCategory,
    RiskLabel,
)
from app.services.analysis.rules import detect_indicators
from app.services.analysis.scoring import (
    CATEGORY_WEIGHTS,
    INSUFFICIENT_EVIDENCE_MIN_CHARACTERS,
    MAX_SCORE,
    MIN_SCORE,
    SEVERITY_MULTIPLIERS,
    WEAK_ONLY_SCORE_CAP,
    calculate_score,
    risk_label_for_score,
    score_analysis,
)


def finding(
    category: IndicatorCategory,
    severity: FindingSeverity,
    quote: str | None = None,
    source: EvidenceSource = EvidenceSource.MESSAGE,
    explanation: str | None = None,
) -> AnalysisFinding:
    evidence = []
    if quote:
        evidence.append(AnalysisEvidence(source=source, quotation=quote, category=category))
    return AnalysisFinding(
        category=category,
        severity=severity,
        explanation=explanation or f"Rule detected {category.value}.",
        supporting_evidence=evidence,
    )


def test_score_range_and_original_category_weights() -> None:
    assert MIN_SCORE == 0
    assert MAX_SCORE == 100
    assert CATEGORY_WEIGHTS == {
        IndicatorCategory.ADVANCE_PAYMENT: 30,
        IndicatorCategory.UNREALISTIC_COMPENSATION: 26,
        IndicatorCategory.URGENCY_AND_PRESSURE: 20,
        IndicatorCategory.SENSITIVE_INFORMATION: 28,
        IndicatorCategory.SUSPICIOUS_COMMUNICATION_CHANNEL: 16,
        IndicatorCategory.RECRUITMENT_INCONSISTENCY: 24,
        IndicatorCategory.POSSIBLE_IMPERSONATION: 16,
        IndicatorCategory.SUSPICIOUS_URL: 16,
    }
    assert calculate_score([]) == 0


def test_global_score_is_capped_at_one_hundred() -> None:
    findings = [finding(category, FindingSeverity.HIGH) for category in IndicatorCategory]
    assert calculate_score(findings) == MAX_SCORE


@pytest.mark.parametrize(
    ("severity", "multiplier"),
    [
        (FindingSeverity.LOW, Decimal("0.25")),
        (FindingSeverity.MEDIUM, Decimal("0.60")),
        (FindingSeverity.HIGH, Decimal("1.00")),
    ],
)
@pytest.mark.parametrize("category", list(IndicatorCategory))
def test_each_category_uses_the_approved_severity_multiplier(category, severity, multiplier) -> None:
    expected = int((Decimal(CATEGORY_WEIGHTS[category]) * multiplier).quantize(Decimal("1"), rounding="ROUND_HALF_UP"))
    assert calculate_score([finding(category, severity)]) == expected


@pytest.mark.parametrize(
    ("score", "has_significant", "label"),
    [
        (0, False, RiskLabel.LOW_RISK),
        (19, True, RiskLabel.LOW_RISK),
        (20, True, RiskLabel.MEDIUM_RISK),
        (59, True, RiskLabel.MEDIUM_RISK),
        (60, True, RiskLabel.HIGH_RISK),
        (100, True, RiskLabel.HIGH_RISK),
        (100, False, RiskLabel.LOW_RISK),
    ],
)
def test_score_threshold_boundaries(score, has_significant, label) -> None:
    assert risk_label_for_score(score, has_significant) is label


@pytest.mark.parametrize("score", [-1, 101])
def test_risk_label_helper_rejects_out_of_range_scores(score) -> None:
    with pytest.raises(ValueError):
        risk_label_for_score(score, True)


def test_weak_only_findings_are_capped_at_nineteen_and_cannot_raise_label() -> None:
    findings = [finding(category, FindingSeverity.LOW) for category in IndicatorCategory]

    response = score_analysis("substantive recruitment content " * 4, findings)

    assert calculate_score(findings) == 19
    assert response.score == 19
    assert response.risk_label is RiskLabel.LOW_RISK
    assert "No significant indicator pattern" in response.summary


def test_moderate_sensitive_request_can_remain_low_below_threshold_but_is_disclosed() -> None:
    findings = [finding(IndicatorCategory.SENSITIVE_INFORMATION, FindingSeverity.MEDIUM)]

    response = score_analysis("x" * 100, findings)

    assert response.score == 17
    assert response.risk_label is RiskLabel.LOW_RISK
    assert "moderate indicator" in response.summary
    assert "does not verify that the opportunity is genuine" in response.summary


@pytest.mark.parametrize(
    ("category", "expected_text"),
    [
        (IndicatorCategory.ADVANCE_PAYMENT, "Do not pay recruitment, registration or equipment fees"),
        (IndicatorCategory.UNREALISTIC_COMPENSATION, "Request written compensation terms"),
        (IndicatorCategory.URGENCY_AND_PRESSURE, "Pause before responding to a deadline"),
        (IndicatorCategory.SENSITIVE_INFORMATION, "Do not share passwords, one-time codes or financial credentials"),
        (IndicatorCategory.SUSPICIOUS_COMMUNICATION_CHANNEL, "Use contact details obtained independently"),
        (IndicatorCategory.RECRUITMENT_INCONSISTENCY, "Ask for discrepancies in the recruitment details to be clarified"),
        (IndicatorCategory.POSSIBLE_IMPERSONATION, "Use contact details obtained independently"),
        (IndicatorCategory.SUSPICIOUS_URL, "Avoid opening the link or entering information"),
    ],
)
def test_detected_category_produces_relevant_protective_recommendation(category, expected_text) -> None:
    response = score_analysis("x" * 100, [finding(category, FindingSeverity.MEDIUM)])

    assert len(response.recommendations) == 1
    assert expected_text in response.recommendations[0]


def test_multiple_findings_produce_combined_deduplicated_recommendations() -> None:
    findings = [
        finding(IndicatorCategory.SUSPICIOUS_COMMUNICATION_CHANNEL, FindingSeverity.MEDIUM),
        finding(IndicatorCategory.POSSIBLE_IMPERSONATION, FindingSeverity.HIGH),
        finding(IndicatorCategory.ADVANCE_PAYMENT, FindingSeverity.HIGH),
    ]

    response = score_analysis("x" * 100, findings)

    assert response.risk_label is RiskLabel.MEDIUM_RISK
    assert len(response.recommendations) == 2
    assert len(response.recommendations) == len(set(response.recommendations))
    assert any("contact details obtained independently" in item for item in response.recommendations)
    assert any("Do not pay recruitment" in item for item in response.recommendations)


def test_insufficient_evidence_does_not_invent_recommendations() -> None:
    no_findings = score_analysis("too short", [])
    assert no_findings.risk_label is RiskLabel.INSUFFICIENT_EVIDENCE
    assert no_findings.recommendations == []

    one_observed_weak_indicator = score_analysis(
        "short", [finding(IndicatorCategory.SUSPICIOUS_URL, FindingSeverity.LOW)]
    )
    assert one_observed_weak_indicator.risk_label is RiskLabel.INSUFFICIENT_EVIDENCE
    assert len(one_observed_weak_indicator.recommendations) == 1
    assert "Avoid opening the link" in one_observed_weak_indicator.recommendations[0]


@pytest.mark.parametrize(
    "response",
    [
        score_analysis("x" * 100, []),
        score_analysis("x" * 100, [finding(IndicatorCategory.URGENCY_AND_PRESSURE, FindingSeverity.HIGH)]),
        score_analysis(
            "x" * 100,
            [
                finding(IndicatorCategory.ADVANCE_PAYMENT, FindingSeverity.HIGH),
                finding(IndicatorCategory.SENSITIVE_INFORMATION, FindingSeverity.HIGH),
                finding(IndicatorCategory.URGENCY_AND_PRESSURE, FindingSeverity.MEDIUM),
            ],
        ),
        score_analysis("short", []),
    ],
)
def test_all_risk_categories_use_risk_neutral_safety_limitation(response) -> None:
    limitations = " ".join(response.limitations)
    assert "Risk assessments identify indicators in the submitted information." in limitations
    assert "Low Risk result means" not in limitations


@pytest.mark.parametrize(
    "category",
    [
        IndicatorCategory.SUSPICIOUS_COMMUNICATION_CHANNEL,
        IndicatorCategory.POSSIBLE_IMPERSONATION,
        IndicatorCategory.SUSPICIOUS_URL,
    ],
)
def test_high_severity_low_weight_categories_never_receive_low_risk(category) -> None:
    response = score_analysis(
        "x" * 100,
        [finding(category, FindingSeverity.HIGH)],
    )

    assert response.score == 16
    assert response.risk_label is RiskLabel.MEDIUM_RISK


def test_high_severity_floor_does_not_change_numerical_score() -> None:
    category = IndicatorCategory.SUSPICIOUS_URL
    response = score_analysis(
        "x" * 100,
        [finding(category, FindingSeverity.HIGH)],
    )

    assert response.score == calculate_score(
        [finding(category, FindingSeverity.HIGH)]
    )
    assert response.risk_label is RiskLabel.MEDIUM_RISK


def test_medium_and_high_labels_require_significant_findings() -> None:
    weak_only = [finding(category, FindingSeverity.LOW) for category in IndicatorCategory]
    response = score_analysis("x" * 100, weak_only)
    assert response.risk_label is RiskLabel.LOW_RISK
    assert response.score <= WEAK_ONLY_SCORE_CAP

    one_strong = [finding(IndicatorCategory.URGENCY_AND_PRESSURE, FindingSeverity.HIGH)]
    assert score_analysis("x" * 100, one_strong).risk_label is RiskLabel.MEDIUM_RISK


@pytest.mark.parametrize(
    ("message", "document", "findings"),
    [
        (None, None, []),
        ("", " \t\n", []),
        ("short", None, [finding(IndicatorCategory.SUSPICIOUS_URL, FindingSeverity.LOW)]),
    ],
)
def test_insufficient_evidence_gate_returns_zero_and_preserves_findings(message, document, findings) -> None:
    response = score_analysis(message, findings, document)

    assert response.risk_label is RiskLabel.INSUFFICIENT_EVIDENCE
    assert response.score == 0
    assert response.findings == findings
    assert response.limitations


def test_exactly_one_hundred_non_whitespace_characters_passes_evidence_gate() -> None:
    message = "a " * 100
    assert len([character for character in message if not character.isspace()]) == INSUFFICIENT_EVIDENCE_MIN_CHARACTERS

    response = score_analysis(message, [])

    assert response.risk_label is RiskLabel.LOW_RISK
    assert response.score == 0


@pytest.mark.parametrize("severity", [FindingSeverity.MEDIUM, FindingSeverity.HIGH])
def test_medium_or_high_finding_passes_evidence_gate_for_short_input(severity) -> None:
    response = score_analysis("Fee required.", [finding(IndicatorCategory.ADVANCE_PAYMENT, severity)])
    assert response.risk_label is (RiskLabel.MEDIUM_RISK if severity is FindingSeverity.HIGH else RiskLabel.LOW_RISK)
    assert response.score == (30 if severity is FindingSeverity.HIGH else 18)
    assert response.risk_label is not RiskLabel.INSUFFICIENT_EVIDENCE


def test_duplicate_category_uses_highest_severity_once_and_preserves_evidence() -> None:
    first = finding(IndicatorCategory.ADVANCE_PAYMENT, FindingSeverity.LOW, "Pay a registration fee.")
    second = finding(
        IndicatorCategory.ADVANCE_PAYMENT,
        FindingSeverity.HIGH,
        "Pay a registration fee before the interview.",
        explanation="Strong explicit advance payment request.",
    )

    response = score_analysis("x" * 100, [first, second])

    assert response.score == 30
    assert len(response.findings) == 1
    assert response.findings[0].severity is FindingSeverity.HIGH
    assert response.findings[0].explanation == second.explanation
    assert {e.quotation for e in response.findings[0].supporting_evidence} == {
        "Pay a registration fee.",
        "Pay a registration fee before the interview.",
    }


def test_response_preserves_exact_explanations_and_flattens_deduplicated_evidence() -> None:
    item = finding(
        IndicatorCategory.ADVANCE_PAYMENT,
        FindingSeverity.HIGH,
        "Pay $50 before the interview.",
        explanation="The quoted text requests payment before recruitment proceeds.",
    )

    response = score_analysis("Pay $50 before the interview. " + "x" * 100, [item])

    assert response.findings[0].explanation == item.explanation
    assert response.findings[0].supporting_evidence[0].quotation == "Pay $50 before the interview."
    assert response.evidence == item.supporting_evidence


def test_sensitive_password_otp_and_bank_login_requests_are_strong_when_genuine() -> None:
    for message in (
        "Send your password to continue.",
        "Provide your OTP before the interview.",
        "Share your bank login now.",
    ):
        findings = detect_indicators(message)
        sensitive = next(f for f in findings if f.category is IndicatorCategory.SENSITIVE_INFORMATION)
        assert sensitive.severity is FindingSeverity.HIGH
        response = score_analysis(message, findings)
        assert response.risk_label is RiskLabel.MEDIUM_RISK
        assert response.score == 28


def test_missing_information_does_not_add_points() -> None:
    response = score_analysis("x" * 100, [])
    assert response.score == 0
    assert response.risk_label is RiskLabel.LOW_RISK


def test_conflicting_message_and_document_terms_add_one_category_contribution() -> None:
    message = "The role is fully remote. " + "x" * 100
    document = "This is an on-site role."
    findings = detect_indicators(message, document)

    response = score_analysis(message, findings, document)

    assert len([f for f in response.findings if f.category is IndicatorCategory.RECRUITMENT_INCONSISTENCY]) == 1
    assert response.score == 14
    assert response.findings[0].supporting_evidence[0].source is EvidenceSource.MESSAGE


def test_low_risk_summary_never_claims_offer_is_verified_genuine() -> None:
    response = score_analysis("This is an ordinary job description. " * 4, [])
    assert response.risk_label is RiskLabel.LOW_RISK
    assert "No significant indicator pattern" in response.summary
    assert "does not verify" in response.summary
    assert "genuine" in response.summary


def test_combined_strong_categories_can_reach_high_risk() -> None:
    findings = [
        finding(IndicatorCategory.ADVANCE_PAYMENT, FindingSeverity.HIGH),
        finding(IndicatorCategory.SENSITIVE_INFORMATION, FindingSeverity.HIGH),
        finding(IndicatorCategory.URGENCY_AND_PRESSURE, FindingSeverity.HIGH),
    ]

    response = score_analysis("x" * 100, findings)

    assert response.score == 78
    assert response.risk_label is RiskLabel.HIGH_RISK
    assert {item.category for item in response.findings} == {item.category for item in findings}


def test_scoring_response_round_trips_through_strict_schema() -> None:
    from app.schemas.analysis import AnalysisResponse

    message = "Pay a registration fee before the interview. " + "x" * 100
    findings = detect_indicators(message)
    response = score_analysis(message, findings)

    validated = AnalysisResponse.model_validate(response.model_dump())

    assert validated.findings == response.findings
    assert validated.evidence == response.evidence
