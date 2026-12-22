"""Validate Gemini candidates against exact submitted text and rule evidence."""

from __future__ import annotations

from app.schemas.analysis import (
    AnalysisCandidateFindings,
    AnalysisEvidence,
    AnalysisFinding,
    EvidenceDetector,
    EvidenceSource,
    FindingSeverity,
    IndicatorCategory,
    MAX_EVIDENCE_ITEMS,
)


_CAUTIOUS_EXPLANATIONS: dict[IndicatorCategory, str] = {
    IndicatorCategory.ADVANCE_PAYMENT: "The quoted submitted text may indicate an advance-payment request; this is a candidate signal, not proof of fraud.",
    IndicatorCategory.UNREALISTIC_COMPENSATION: "The quoted submitted text may warrant review of the compensation claim; this is a candidate signal, not proof of fraud.",
    IndicatorCategory.URGENCY_AND_PRESSURE: "The quoted submitted text may indicate pressure to act; this is a candidate signal, not proof of fraud.",
    IndicatorCategory.SENSITIVE_INFORMATION: "The quoted submitted text may warrant review of the information requested; this is a candidate signal, not proof of fraud.",
    IndicatorCategory.SUSPICIOUS_COMMUNICATION_CHANNEL: "The quoted submitted text may warrant review of the communication channel; this is a candidate signal, not proof of fraud.",
    IndicatorCategory.RECRUITMENT_INCONSISTENCY: "The quoted submitted text may warrant comparison with other recruitment material; this is a candidate signal, not proof of fraud.",
    IndicatorCategory.POSSIBLE_IMPERSONATION: "The quoted submitted text may warrant independent identity checks; this is a candidate signal and does not verify identity.",
    IndicatorCategory.SUSPICIOUS_URL: "The quoted submitted text may warrant careful link review; this is a candidate signal and does not verify the URL.",
}


def validate_ai_candidates(
    candidates: AnalysisCandidateFindings,
    recruitment_message: str | None,
    document_text: str | None,
    deterministic_findings: list[AnalysisFinding] | None = None,
    max_evidence_items: int = MAX_EVIDENCE_ITEMS,
) -> list[AnalysisFinding]:
    """Discard candidates without exact, source-correct, category-correct evidence.

    AI severity and explanation are ignored. Accepted AI-only findings are
    always LOW and receive a local cautious explanation. Exact quotes already
    attributed to deterministic evidence are omitted from the AI candidates.
    """
    submitted = {
        EvidenceSource.MESSAGE: recruitment_message or "",
        EvidenceSource.DOCUMENT: document_text or "",
    }
    deterministic_evidence = {
        (item.source, item.quotation, item.category)
        for finding in (deterministic_findings or [])
        for item in finding.supporting_evidence
    }

    validated: list[AnalysisFinding] = []
    remaining_evidence_items = max(0, max_evidence_items)
    seen_categories: set[IndicatorCategory] = set()

    for candidate in candidates.findings:
        if candidate.category in seen_categories or not candidate.supporting_evidence:
            continue

        evidence: list[AnalysisEvidence] = []
        seen_quotes: set[tuple[EvidenceSource, str, IndicatorCategory]] = set()
        candidate_valid = True

        for item in candidate.supporting_evidence:
            key = (item.source, item.quotation, item.category)

            if (
                item.category is not candidate.category
                or not item.quotation
                or item.quotation not in submitted[item.source]
            ):
                candidate_valid = False
                break

            if key in deterministic_evidence or key in seen_quotes:
                continue

            seen_quotes.add(key)

            if len(evidence) >= remaining_evidence_items:
                continue

            evidence.append(
                AnalysisEvidence(
                    source=item.source,
                    quotation=item.quotation,
                    category=candidate.category,
                    detector=EvidenceDetector.GEMINI_CANDIDATE,
                )
            )

        if not candidate_valid or not evidence:
            continue

        seen_categories.add(candidate.category)
        remaining_evidence_items -= len(evidence)

        validated.append(
            AnalysisFinding(
                category=candidate.category,
                severity=FindingSeverity.LOW,
                explanation=_CAUTIOUS_EXPLANATIONS[candidate.category],
                supporting_evidence=evidence,
            )
        )

    return validated
