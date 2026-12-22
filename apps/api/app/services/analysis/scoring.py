"""Transparent deterministic scoring for already-detected indicators."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable

from app.schemas.analysis import (
    AnalysisEvidence,
    AnalysisFinding,
    AnalysisResponse,
    EvidenceSource,
    FindingSeverity,
    IndicatorCategory,
    RiskLabel,
)


MIN_SCORE = 0
MAX_SCORE = 100
INSUFFICIENT_EVIDENCE_MIN_CHARACTERS = 100
WEAK_ONLY_SCORE_CAP = 19

CATEGORY_WEIGHTS: dict[IndicatorCategory, int] = {
    IndicatorCategory.ADVANCE_PAYMENT: 30,
    IndicatorCategory.UNREALISTIC_COMPENSATION: 26,
    IndicatorCategory.URGENCY_AND_PRESSURE: 20,
    IndicatorCategory.SENSITIVE_INFORMATION: 28,
    IndicatorCategory.SUSPICIOUS_COMMUNICATION_CHANNEL: 16,
    IndicatorCategory.RECRUITMENT_INCONSISTENCY: 24,
    IndicatorCategory.POSSIBLE_IMPERSONATION: 16,
    IndicatorCategory.SUSPICIOUS_URL: 16,
}

SEVERITY_MULTIPLIERS: dict[FindingSeverity, Decimal] = {
    FindingSeverity.LOW: Decimal("0.25"),
    FindingSeverity.MEDIUM: Decimal("0.60"),
    FindingSeverity.HIGH: Decimal("1.00"),
}

_SEVERITY_ORDER = {
    FindingSeverity.LOW: 1,
    FindingSeverity.MEDIUM: 2,
    FindingSeverity.HIGH: 3,
}

_RECOMMENDATIONS_BY_CATEGORY: dict[IndicatorCategory, str] = {
    IndicatorCategory.ADVANCE_PAYMENT: (
        "Do not pay recruitment, registration or equipment fees; clarify any stated costs in writing before proceeding."
    ),
    IndicatorCategory.UNREALISTIC_COMPENSATION: (
        "Request written compensation terms and compare them with independently sourced information for similar roles."
    ),
    IndicatorCategory.URGENCY_AND_PRESSURE: (
        "Pause before responding to a deadline and confirm it through a contact channel obtained independently."
    ),
    IndicatorCategory.SENSITIVE_INFORMATION: (
        "Do not share passwords, one-time codes or financial credentials; confirm any request for personal documents before sending them."
    ),
    IndicatorCategory.SUSPICIOUS_COMMUNICATION_CHANNEL: (
        "Use contact details obtained independently from the organization to confirm the recruiter and role."
    ),
    IndicatorCategory.RECRUITMENT_INCONSISTENCY: (
        "Ask for discrepancies in the recruitment details to be clarified in writing before proceeding."
    ),
    IndicatorCategory.POSSIBLE_IMPERSONATION: (
        "Use contact details obtained independently from the organization to confirm the recruiter and role."
    ),
    IndicatorCategory.SUSPICIOUS_URL: (
        "Avoid opening the link or entering information until you have independently confirmed its destination."
    ),
}


def _deduplicate_findings(findings: Iterable[AnalysisFinding]) -> list[AnalysisFinding]:
    """Keep one finding per category, using its highest severity."""
    grouped: dict[IndicatorCategory, list[AnalysisFinding]] = {}
    for finding in findings:
        grouped.setdefault(finding.category, []).append(finding)

    normalized: list[AnalysisFinding] = []
    for category in IndicatorCategory:
        entries = grouped.get(category)
        if not entries:
            continue
        strongest = max(entries, key=lambda item: _SEVERITY_ORDER[item.severity])
        evidence: list[AnalysisEvidence] = []
        seen: set[tuple[EvidenceSource, str, IndicatorCategory]] = set()
        for entry in entries:
            for item in entry.supporting_evidence:
                key = (item.source, item.quotation, item.category)
                if key not in seen:
                    seen.add(key)
                    evidence.append(item)
        normalized.append(
            AnalysisFinding(
                category=category,
                severity=strongest.severity,
                explanation=strongest.explanation,
                supporting_evidence=evidence,
            )
        )
    return normalized


def _significant_findings(findings: Iterable[AnalysisFinding]) -> bool:
    return any(f.severity in {FindingSeverity.MEDIUM, FindingSeverity.HIGH} for f in findings)


def _evidence_character_count(recruitment_message: str | None, document_text: str | None) -> int:
    return sum(
        1
        for text in (recruitment_message or "", document_text or "")
        for character in text
        if not character.isspace()
    )


def calculate_score(findings: Iterable[AnalysisFinding]) -> int:
    """Calculate a capped 0–100 score with one contribution per category."""
    normalized = _deduplicate_findings(findings)
    contributions = (
        Decimal(CATEGORY_WEIGHTS[finding.category]) * SEVERITY_MULTIPLIERS[finding.severity]
        for finding in normalized
    )
    total = sum(contributions, start=Decimal("0"))
    score = int(total.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    if normalized and all(f.severity is FindingSeverity.LOW for f in normalized):
        score = min(score, WEAK_ONLY_SCORE_CAP)
    return min(MAX_SCORE, max(MIN_SCORE, score))


def risk_label_for_score(
    score: int,
    has_significant_findings: bool,
    has_high_severity: bool = False,
) -> RiskLabel:
    """Apply score bands while preventing HIGH findings from receiving LOW_RISK."""
    if not MIN_SCORE <= score <= MAX_SCORE:
        raise ValueError("score must be between 0 and 100")
    if not has_significant_findings:
        return RiskLabel.LOW_RISK
    if score >= 60:
        return RiskLabel.HIGH_RISK
    if score >= 20 or has_high_severity:
        return RiskLabel.MEDIUM_RISK
    return RiskLabel.LOW_RISK


def _flatten_evidence(findings: list[AnalysisFinding]) -> list[AnalysisEvidence]:
    evidence: list[AnalysisEvidence] = []
    seen: set[tuple[EvidenceSource, str, IndicatorCategory]] = set()
    for finding in findings:
        for item in finding.supporting_evidence:
            key = (item.source, item.quotation, item.category)
            if key not in seen:
                seen.add(key)
                evidence.append(item)
    return evidence


def _recommendations_for_findings(findings: list[AnalysisFinding]) -> list[str]:
    """Return one concise protective action per distinct detected action."""
    recommendations: list[str] = []
    seen: set[str] = set()
    for finding in findings:
        recommendation = _RECOMMENDATIONS_BY_CATEGORY[finding.category]
        if recommendation not in seen:
            seen.add(recommendation)
            recommendations.append(recommendation)
    return recommendations


def score_analysis(
    recruitment_message: str | None,
    findings: Iterable[AnalysisFinding],
    document_text: str | None = None,
) -> AnalysisResponse:
    """Normalize findings, apply the evidence gate, and construct a report.

    The input findings should come from the deterministic rules engine. This
    function does not detect indicators, call Gemini, or verify external facts.
    """
    normalized = _deduplicate_findings(findings)
    has_significant = _significant_findings(normalized)
    enough_text = _evidence_character_count(recruitment_message, document_text) >= INSUFFICIENT_EVIDENCE_MIN_CHARACTERS

    if not enough_text and not has_significant:
        return AnalysisResponse(
            risk_label=RiskLabel.INSUFFICIENT_EVIDENCE,
            score=0,
            summary="There is not enough submitted information to assess the recruitment opportunity. This result does not verify whether it is genuine.",
            findings=normalized,
            evidence=_flatten_evidence(normalized),
            recommendations=_recommendations_for_findings(normalized),
            limitations=[
                "The submitted message and document text did not meet the minimum evidence requirement, and no moderate or strong indicator was detected.",
                "Risk assessments identify indicators in the submitted information. They do not independently establish the legitimacy of a company, recruiter or job opportunity.",
            ],
        )

    score = calculate_score(normalized)
    has_high_severity = any(
        item.severity is FindingSeverity.HIGH for item in normalized
    )
    risk_label = risk_label_for_score(
        score, has_significant, has_high_severity
    )
    if risk_label is RiskLabel.LOW_RISK:
        summary = (
            "No significant indicator pattern (a high-severity finding or a score of 20 or more) was detected in the submitted material. "
            "This does not verify that the opportunity is genuine."
        )
        if has_significant:
            has_high_severity = any(
                item.severity is FindingSeverity.HIGH for item in normalized
            )
            if has_high_severity:
                detail = "A high-severity indicator was detected"
            else:
                detail = "A moderate indicator was detected"

            summary = (
                f"{detail}, but the weighted score remains below the threshold of 20 for a higher risk label. "
                "Review the individual findings and supporting evidence carefully. "
                "This does not verify that the opportunity is genuine."
            )
    elif risk_label is RiskLabel.MEDIUM_RISK:
        summary = "One or more indicators in the submitted material warrant careful follow-up. This is not a finding that the recruiter or company is fraudulent."
    else:
        summary = "Multiple or substantial indicators in the submitted material warrant careful independent review. This is not a finding that the recruiter or company is fraudulent."

    return AnalysisResponse(
        risk_label=risk_label,
        score=score,
        summary=summary,
        findings=normalized,
        evidence=_flatten_evidence(normalized),
        recommendations=_recommendations_for_findings(normalized),
        limitations=[
            "This deterministic heuristic uses only the submitted message and document text; it does not verify company identity, recruiter identity, or URL ownership.",
            "Risk assessments identify indicators in the submitted information. They do not independently establish the legitimacy of a company, recruiter or job opportunity.",
        ],
    )
