"""Explainable recruitment-indicator detection using local text rules only.

This module does not score an opportunity, assign a risk label, verify an
organization, or make network requests. Signals are indicators for review.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from urllib.parse import urlsplit

from app.schemas.analysis import (
    AnalysisEvidence,
    AnalysisFinding,
    EvidenceSource,
    FindingSeverity,
    IndicatorCategory,
)


MAX_EVIDENCE_PER_CATEGORY = 5


@dataclass(frozen=True)
class _Signal:
    category: IndicatorCategory
    severity: FindingSeverity
    explanation: str
    source: EvidenceSource
    quotation: str


@dataclass
class _CategoryResult:
    severity: FindingSeverity
    explanation: str
    evidence: list[AnalysisEvidence] = field(default_factory=list)
    _evidence_keys: set[tuple[EvidenceSource, str]] = field(default_factory=set)

    def add(self, signal: _Signal) -> None:
        severity_order = {
            FindingSeverity.LOW: 1,
            FindingSeverity.MEDIUM: 2,
            FindingSeverity.HIGH: 3,
        }
        if severity_order[signal.severity] > severity_order[self.severity]:
            self.severity = signal.severity
            self.explanation = signal.explanation

        key = (signal.source, signal.quotation)
        if key not in self._evidence_keys and len(self.evidence) < MAX_EVIDENCE_PER_CATEGORY:
            self._evidence_keys.add(key)
            self.evidence.append(
                AnalysisEvidence(
                    source=signal.source,
                    quotation=signal.quotation,
                    category=signal.category,
                )
            )


_FEE_REQUEST_PATTERNS = (
    re.compile(
        r"\b(?:pay|send|transfer|wire|submit|purchase|buy)\b[^.!?\n]{0,100}"
        r"\b(?:registration|application|processing|training|equipment|security|background\s+check|"
        r"placement|interview|job|recruitment)?\s*(?:fee|deposit|payment|cost)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:registration|application|processing|training|equipment|security|background\s+check|"
        r"placement|interview|job|recruitment)\s+(?:fee|deposit|payment)\b[^.!?\n]{0,35}"
        r"\b(?:required|must\s+be\s+paid|payable)\b",
        re.IGNORECASE,
    ),
    # Indian payment instruments combined with a recruitment-related purpose.
    re.compile(
        r"\b(?:transfer|send|pay)\b[^.!?\n]{0,50}"
        r"(?:\u20b9\s*[\d,]+|(?:rs\.?|inr)\s*[\d,]+|[\d,]+\s*rupees?)"
        r"[^.!?\n]{0,45}\b(?:upi|qr\s*code|qr)\b"
        r"[^.!?\n]{0,65}\b(?:job|offer|placement|recruitment|selection|joining|interview)\b",
        re.IGNORECASE,
    ),
    # QR-code payment explicitly connected to recruitment or placement.
    re.compile(
        r"\bscan\b[^.!?\n]{0,35}\b(?:the\s+)?qr(?:\s+code)?\b"
        r"[^.!?\n]{0,70}\b(?:placement|registration|application|job|recruitment|interview)"
        r"\s+(?:fee|payment|charge)\b",
        re.IGNORECASE,
    ),
    # Hinglish: recruitment fee followed by an explicit payment instruction.
    re.compile(
        r"\b(?:interview|job|offer|selection|joining)\b[^.!?\n]{0,75}"
        r"\b(?:registration|application|processing|placement)\s+fee\b"
        r"[^.!?\n]{0,35}\b(?:pay|transfer|send)\s+"
        r"(?:karna|karo|kijiye|karein|cheyyali|cheyyandi|cheyali|cheyandi)\b",
        re.IGNORECASE,
    ),
    # Hinglish: offer/job confirmation tied to UPI or money transfer.
    re.compile(
        r"\b(?:job|offer|selection)\b[^.!?\n]{0,65}"
        r"\b(?:confirm|accept|avvalante|cheyyalante)\b"
        r"[^.!?\n]{0,65}\b(?:upi\s+)?(?:payment|money|amount)\b"
        r"[^.!?\n]{0,35}\b(?:pay|transfer|send|cheyyandi|cheyyali|cheyandi)\b",
        re.IGNORECASE,
    ),
    # Hinglish: job confirmation followed by an amount and transfer instruction.
    re.compile(
        r"\b(?:job|offer|selection)\b[^.!?\n]{0,65}"
        r"\b[\d,]+\s*(?:rupees?|rs\.?|inr)\b"
        r"[^.!?\n]{0,35}\b(?:transfer|send|pay)\s+"
        r"(?:cheyyandi|cheyyali|cheyandi|karo|kijiye)\b",
        re.IGNORECASE,
    ),
)
_FEE_NEGATION_RE = re.compile(r"\b(?:no|not|never|without|waive[ds]?)\b[^.!?\n]{0,35}$", re.IGNORECASE)


# PHASE3_INDIAN_INTELLIGENCE
# Contextual Indian recruitment-payment indicators. These remain
# indicators for review, not proof that a recruiter or agency is fraudulent.
_INDIA_RECRUITMENT_PAYMENT_PATTERNS = (
    re.compile(
        r"\b(?:pay|send|transfer|deposit)\b[^.!?\n]{0,100}"
        r"\b(?:refundable\s+)?(?:security\s+deposit|placement\s+fee|"
        r"consultancy\s+fee|training\s+fee|certification\s+fee|"
        r"certificate\s+fee|verification\s+fee|appointment\s+letter\s+fee|"
        r"offer\s+letter\s+fee)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:pay|send|transfer|deposit)\b[^.!?\n]{0,120}"
        r"\b(?:government|govt\.?|railway|ssc|upsc|police|defen[cs]e)\b"
        r"[^.!?\n]{0,100}\b(?:job|recruitment|selection|appointment\s+letter)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:government|govt\.?|railway|ssc|upsc|police|defen[cs]e)\b"
        r"[^.!?\n]{0,120}\b(?:job|recruitment|selection|appointment\s+letter)\b"
        r"[^.!?\n]{0,100}\b(?:fee|deposit|payment|"
        r"\u20b9\s*[\d,]+|rs\.?\s*[\d,]+|inr\s*[\d,]+)\b",
        re.IGNORECASE,
    ),
)

# Aadhaar/PAN requests are contextual personal-information indicators.
# UPI PIN requests are treated as highly sensitive credentials.
_INDIA_SENSITIVE_REQUEST = re.compile(
    r"\b(?:send|provide|share|submit|upload|text|email|give\s+us)\b"
    r"[^.!?\n]{0,55}\b(?:aadhaar|aadhar|pan)"
    r"(?:\s+(?:number|no\.?|card|details))?\b"
    r"|\b(?:send|provide|share|submit|upload|text|email|give\s+us)\b"
    r"[^.!?\n]{0,55}\bupi\s+pin\b",
    re.IGNORECASE,
)

_INDIA_HIGHLY_SENSITIVE = re.compile(r"\bupi\s+pin\b", re.IGNORECASE)

_INDIA_ID_DOCUMENT = re.compile(
    r"\b(?:aadhaar|aadhar|pan)\b",
    re.IGNORECASE,
)

_POST_OFFER_ID_CONTEXT = re.compile(
    r"\b(?:after\s+(?:accepting|acceptance|receiving)\s+(?:the\s+)?offer|"
    r"during\s+onboarding|joining\s+formalities|after\s+selection|"
    r"post[- ]offer)\b",
    re.IGNORECASE,
)

_UNREALISTIC_PAY_PATTERNS = (
    # Suspicious earnings promises in USD and common Indian currency formats.
    re.compile(
        r"\b(?:guaranteed|earn(?:\s+up\s+to)?|make(?:\s+up\s+to)?)\b"
        r"[^.!?\n]{0,90}"
        r"(?:"
        r"\$\s*[\d,]+\s*(?:(?:per|/|every)\s*(?:day|week)|daily|weekly)"
        r"|(?:\u20b9\s*[\d,]+(?:\.\d+)?|(?:rs\.?|inr)\s*[\d,]+(?:\.\d+)?)"
        r"(?:\s*lakh(?:s)?)?\s*(?:(?:per|/|every)\s*(?:day|week)|daily|weekly)"
        r"|[\d,]+\s*rupees?\s*(?:(?:per|/|every)\s*(?:day|week)|daily|weekly)"
        r"|six[- ]figure(?:\s+salary|\s+income)?"
        r"|unlimited\s+(?:income|earnings)"
        r")"
        r"[^.!?\n]{0,65}"
        r"\b(?:no\s+experience|without\s+(?:any\s+)?experience|"
        r"no\s+interview|without\s+(?:(?:any|an?)\s+)?interview|no\s+qualifications|without\s+(?:any\s+)?qualifications|"
        r"few\s+minutes\s+a\s+day)\b",
        re.IGNORECASE,
    ),
    # Also detect the same suspicious combination when the condition appears first.
    re.compile(
        r"\b(?:no\s+experience|without\s+(?:any\s+)?experience|"
        r"no\s+interview|without\s+(?:(?:any|an?)\s+)?interview|no\s+qualifications|without\s+(?:any\s+)?qualifications|"
        r"few\s+minutes\s+a\s+day)\b"
        r"[^.!?\n]{0,90}"
        r"(?:"
        r"\$\s*[\d,]+\s*(?:(?:per|/|every)\s*(?:day|week)|daily|weekly)"
        r"|(?:\u20b9\s*[\d,]+(?:\.\d+)?|(?:rs\.?|inr)\s*[\d,]+(?:\.\d+)?)"
        r"(?:\s*lakh(?:s)?)?\s*(?:(?:per|/|every)\s*(?:day|week)|daily|weekly)"
        r"|[\d,]+\s*rupees?\s*(?:(?:per|/|every)\s*(?:day|week)|daily|weekly)"
        r"|six[- ]figure(?:\s+salary|\s+income)?"
        r"|unlimited\s+(?:income|earnings)"
        r")",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bguaranteed\s+(?:salary|income|earnings)\b[^.!?\n]{0,60}"
        r"\b(?:no\s+experience|without\s+(?:any\s+)?experience|"
        r"no\s+interview|without\s+(?:(?:any|an?)\s+)?interview)\b",
        re.IGNORECASE,
    ),
    # Exceptionally high lakh-based monthly earnings paired with
    # no-experience or no-interview promises.
    re.compile(
        r"\b(?:guaranteed|earn(?:\s+up\s+to)?|make(?:\s+up\s+to)?)\b"
        r"[^.!?\n]{0,90}"
        r"(?:\b[\d,]+\s*lakh(?:s)?\s+rupees?\s*"
        r"(?:(?:per|/|every)\s*month|monthly)\b|"
        r"\b(?:\u20b9\s*[\d,]+|(?:rs\.?|inr)\s*[\d,]+)\s*lakh(?:s)?\s*"
        r"(?:(?:per|/|every)\s*month|monthly)\b)"
        r"[^.!?\n]{0,65}"
        r"\b(?:no\s+experience|without\s+(?:any\s+)?experience|"
        r"no\s+interview|without\s+(?:(?:any|an?)\s+)?interview|"
        r"no\s+qualifications|without\s+(?:any\s+)?qualifications)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:no\s+experience|without\s+(?:any\s+)?experience|"
        r"no\s+interview|without\s+(?:(?:any|an?)\s+)?interview|"
        r"no\s+qualifications|without\s+(?:any\s+)?qualifications)\b"
        r"[^.!?\n]{0,90}"
        r"\b(?:guaranteed|earn(?:\s+up\s+to)?|make(?:\s+up\s+to)?)\b"
        r"[^.!?\n]{0,90}"
        r"(?:\b[\d,]+\s*lakh(?:s)?\s+rupees?\s*"
        r"(?:(?:per|/|every)\s*month|monthly)\b|"
        r"\b(?:\u20b9\s*[\d,]+|(?:rs\.?|inr)\s*[\d,]+)\s*lakh(?:s)?\s*"
        r"(?:(?:per|/|every)\s*month|monthly)\b)",
        re.IGNORECASE,
    ),
)

_PRESSURE_PATTERNS = (
    # Coercive deadlines: a short deadline is tied to losing an offer or selection.
    re.compile(
        r"\b(?:"
        r"(?:you\s+)?(?:must|have\s+to)\s+(?:reply|respond|confirm|complete|submit|accept)\s+"
        r"within\s+\d+\s+(?:minutes?|hours?|days?)\s+to\s+(?:retain|keep)\s+"
        r"(?:this\s+)?(?:offer|job|selection|position)"
        r"|(?:reply|respond|confirm|complete|submit|accept)\s+"
        r"(?:within|in)\s+\d+\s+(?:minutes?|hours?|days?)"
        r"[^.!?\n]{0,55}\b(?:or|otherwise|else)\b"
        r"[^.!?\n]{0,55}\b(?:cancel(?:led|ed|lation)?|withdrawn|forfeit(?:ed)?|"
        r"revoke[ds]?|lose|lost)\b"
        r"|act\s+now|respond\s+immediately|accept\s+(?:the\s+)?(?:offer|job)\s+now"
        r"|must\s+(?:accept|decide|pay|respond)\s+(?:today|now|immediately)"
        r"|offer\s+(?:expires?|ends?)\s+(?:today|tonight|in\s+\d+\s+hours?)"
        r"|if\s+(?:(?:the|your)\s+)?(?:payment|(?:registration|application)\s+fee|fee)\s+(?:is\s+not|isn\x27t|hasn\x27t\s+been|not)\s+"
        r"(?:received|paid|made)\b[^.!?\n]{0,70}\b"
        r"(?:cancel(?:led|ed|lation)?|withdrawn|forfeit(?:ed)?|revoke[ds]?|lose|lost)\b"
        r")\b",
        re.IGNORECASE,
    ),
    # Vacancy scarcity is a weak contextual signal, not proof of fraud.
    re.compile(
        r"\b(?:only|just)\s+\d+\s+(?:vacancies|openings|roles|positions|spots?)"
        r"\s+(?:(?:are|is)\s+)?(?:remain(?:ing)?|left|available)\b|"
        r"\b(?:limited|few)\s+(?:time|spots?|positions?|vacancies|openings)"
        r"\s+(?:only|remaining|left)\b",
        re.IGNORECASE,
    ),
)

_SENSITIVE_REQUEST = re.compile(
    r"\b(?:send|provide|share|submit|upload|text|email|give\s+us)\b[^.!?\n]{0,55}"
    r"\b(?:social\s+security(?:\s+number)?|ssn|bank\s+(?:account|login|details)|"
    r"credit\s+card(?:\s+(?:number|details))?|passport(?:\s+number)?|driver'?s\s+license|"
    r"password|one[- ]time\s+(?:code|password)|otp|banking\s+credentials)\b",
    re.IGNORECASE,
)
_SENSITIVE_NEGATION = re.compile(
    r"\b(?:do\s+not|don't|never|avoid|warn(?:s|ed)?\b[^.!?\n]{0,30}\bnot\s+to)\b[^.!?\n]{0,45}$",
    re.IGNORECASE,
)
_PREMATURE_SENSITIVE_CONTEXT = re.compile(
    r"\b(?:before\s+(?:the\s+)?(?:interview|offer|hiring|hire)|prior\s+to\s+(?:the\s+)?(?:interview|offer|hire)|"
    r"to\s+apply|to\s+schedule\s+(?:an?\s+)?interview)\b",
    re.IGNORECASE,
)
_HIGHLY_SENSITIVE = re.compile(
    r"\b(?:bank\s+(?:account|login|details)|credit\s+card|password|one[- ]time\s+(?:code|password)|otp|"
    r"banking\s+credentials)\b",
    re.IGNORECASE,
)

_SUSPICIOUS_CHANNEL_PATTERNS = (
    re.compile(
        r"\b(?:whatsapp|telegram|signal|text\s+message|sms|personal\s+email)\b"
        r"[^.!?\n]{0,70}\b(?:only|instead\s+of\s+(?:company|corporate|official)\s+email|"
        r"do\s+not\s+(?:use|contact)|avoid\s+(?:the\s+)?(?:company|corporate|official)\s+email)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:do\s+not|don't|never)\s+(?:use|contact|reply\s+to)\b[^.!?\n]{0,55}"
        r"\b(?:company|corporate|official)\s+(?:email|website|channel)\b",
        re.IGNORECASE,
    ),
)
_WEAK_CHANNEL_PATTERN = re.compile(r"\b(?:whatsapp|telegram|signal)\b", re.IGNORECASE)
_CHANNEL_NEGATION = re.compile(
    r"\b(?:do\s+not|don't|never|avoid|warn(?:s|ed)?\b[^.!?\n]{0,30}\bnot\s+to)\b[^.!?\n]{0,55}$",
    re.IGNORECASE,
)

_ROLE_FACT = re.compile(
    r"\b(?:position|job\s+title|role)\s*(?:is|:|as)\s*([A-Za-z][A-Za-z0-9 /&-]{1,55})",
    re.IGNORECASE,
)
_REMOTE_FACT = re.compile(
    r"\b(?:fully\s+remote|remote\s+(?:position|role|job)|work\s+remotely|work\s+from\s+home)\b",
    re.IGNORECASE,
)
_ONSITE_FACT = re.compile(
    r"\b(?:fully\s+on[- ]?site|on[- ]?site\s+(?:position|role|job)|onsite\s+(?:position|role|job)|"
    r"work\s+on[- ]?site|work\s+onsite|in[- ]office\s+(?:position|role|job))\b",
    re.IGNORECASE,
)
_SALARY_FACT = re.compile(
    r"\b(?:salary|compensation|pay|rate)\s*(?:is|:|of)\s*"
    r"(?:USD\s*)?\$?\s*[\d,]+(?:\.\d{1,2})?(?:\s*(?:-|to)\s*(?:USD\s*)?\$?\s*[\d,]+(?:\.\d{1,2})?)?"
    r"(?:\s*(?:per\s+(?:year|month|week|hour)|annually|annual|hourly|monthly|yearly|/\s*(?:yr|year|mo|month|hr|hour)))?",
    re.IGNORECASE,
)

_OFFICIAL_CLAIM = re.compile(r"\b(?:official\s+)?(?:recruiter|representative|talent\s+acquisition|hiring\s+manager)\s+(?:for|at|from|representing)\b", re.IGNORECASE)
_FREE_EMAIL = re.compile(
    r"\b[A-Z0-9._%+-]+@(?:gmail\.com|yahoo\.(?:com|co\.[a-z]{2})|outlook\.com|hotmail\.com|proton\.me)\b",
    re.IGNORECASE,
)
_IMPERSONATION_NEGATION = re.compile(r"\b(?:not|isn't|is\s+not|avoid|beware\s+of)\b[^.!?\n]{0,30}$", re.IGNORECASE)
_URL_PATTERN = re.compile(r"(?i)(?:https?://|www\.)[^\s<>\"']+")
_SHORTENER_HOSTS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "cutt.ly", "is.gd", "ow.ly", "rebrand.ly"}
_TRAILING_URL_PUNCTUATION = ".,;:!?)]}"
_URL_NEGATION = re.compile(
    r"\b(?:do\s+not|don't|never|avoid|warn(?:s|ed)?\b[^.!?\n]{0,30}\bnot\s+to)\b[^.!?\n]{0,60}$",
    re.IGNORECASE,
)


def _non_negated_match(text: str, match: re.Match[str], negation: re.Pattern[str]) -> bool:
    prefix = text[max(0, match.start() - 100) : match.start()]
    return negation.search(prefix) is None


def _add_match_signals(
    signals: list[_Signal],
    text: str,
    source: EvidenceSource,
    category: IndicatorCategory,
    explanation: str,
    severity: FindingSeverity,
    patterns: tuple[re.Pattern[str], ...],
    *,
    negation: re.Pattern[str] | None = None,
) -> None:
    for pattern in patterns:
        for match in pattern.finditer(text):
            if negation is not None and not _non_negated_match(text, match, negation):
                continue
            signals.append(
                _Signal(category, severity, explanation, source, text[match.start() : match.end()])
            )


def _input_sources(recruitment_message: str | None, document_text: str | None) -> tuple[tuple[EvidenceSource, str], ...]:
    sources: list[tuple[EvidenceSource, str]] = []
    if recruitment_message and recruitment_message.strip():
        sources.append((EvidenceSource.MESSAGE, recruitment_message))
    if document_text and document_text.strip():
        sources.append((EvidenceSource.DOCUMENT, document_text))
    return tuple(sources)


def _salary_terms_conflict(
    message_match: re.Match[str],
    document_match: re.Match[str],
) -> bool:
    """Compare salary amounts and explicit pay periods conservatively."""

    def extract_terms(match: re.Match[str]) -> tuple[tuple[str, ...], str | None]:
        text = match.group(0).lower()

        amounts = tuple(
            _normalize_salary_number(number)
            for number in re.findall(r"\d+(?:,\d{3})*(?:\.\d{1,2})?", text)
        )

        period_match = re.search(
            r"\b(?:per\s+)?"
            r"(year|yr|annually|annual|yearly|month|mo|monthly|"
            r"week|weekly|hour|hr|hourly)\b",
            text,
        )

        period_aliases = {
            "year": "year", "yr": "year", "annually": "year",
            "annual": "year", "yearly": "year",
            "month": "month", "mo": "month", "monthly": "month",
            "week": "week", "weekly": "week",
            "hour": "hour", "hr": "hour", "hourly": "hour",
        }

        period = (
            period_aliases[period_match.group(1)]
            if period_match
            else None
        )
        return amounts, period

    message_amounts, message_period = extract_terms(message_match)
    document_amounts, document_period = extract_terms(document_match)

    if not message_amounts or not document_amounts:
        return False

    if message_amounts != document_amounts:
        return True

    # Only compare periods when both sources explicitly provide one.
    return (
        message_period is not None
        and document_period is not None
        and message_period != document_period
    )


def _normalize_salary_number(value: str) -> str:
    """Normalize harmless comma and trailing-decimal differences."""
    value = value.replace(",", "")
    if "." in value:
        value = value.rstrip("0").rstrip(".")
    return value


def _detect_inconsistencies(
    sources: tuple[tuple[EvidenceSource, str], ...],
) -> list[_Signal]:
    by_source = {source: text for source, text in sources}
    if (
        EvidenceSource.MESSAGE not in by_source
        or EvidenceSource.DOCUMENT not in by_source
    ):
        return []

    message = by_source[EvidenceSource.MESSAGE]
    document = by_source[EvidenceSource.DOCUMENT]

    signal_pairs: list[
        tuple[re.Pattern[str], re.Pattern[str], str]
    ] = [
        (
            _REMOTE_FACT,
            _ONSITE_FACT,
            "The message and document describe conflicting remote and on-site work arrangements.",
        ),
        (
            _ONSITE_FACT,
            _REMOTE_FACT,
            "The message and document describe conflicting on-site and remote work arrangements.",
        ),
    ]

    signals: list[_Signal] = []

    for message_pattern, document_pattern, explanation in signal_pairs:
        message_match = message_pattern.search(message)
        document_match = document_pattern.search(document)

        if message_match and document_match:
            signals.extend(
                (
                    _Signal(
                        IndicatorCategory.RECRUITMENT_INCONSISTENCY,
                        FindingSeverity.MEDIUM,
                        explanation,
                        EvidenceSource.MESSAGE,
                        message[message_match.start():message_match.end()],
                    ),
                    _Signal(
                        IndicatorCategory.RECRUITMENT_INCONSISTENCY,
                        FindingSeverity.MEDIUM,
                        explanation,
                        EvidenceSource.DOCUMENT,
                        document[document_match.start():document_match.end()],
                    ),
                )
            )

    message_salary = _SALARY_FACT.search(message)
    document_salary = _SALARY_FACT.search(document)

    if (
        message_salary
        and document_salary
        and _salary_terms_conflict(message_salary, document_salary)
    ):
        explanation = (
            "The salary terms stated in the message and document do not match."
        )
        signals.extend(
            (
                _Signal(
                    IndicatorCategory.RECRUITMENT_INCONSISTENCY,
                    FindingSeverity.MEDIUM,
                    explanation,
                    EvidenceSource.MESSAGE,
                    message[message_salary.start():message_salary.end()],
                ),
                _Signal(
                    IndicatorCategory.RECRUITMENT_INCONSISTENCY,
                    FindingSeverity.MEDIUM,
                    explanation,
                    EvidenceSource.DOCUMENT,
                    document[document_salary.start():document_salary.end()],
                ),
            )
        )

    message_role = _ROLE_FACT.search(message)
    document_role = _ROLE_FACT.search(document)

    if message_role and document_role:
        message_title = re.sub(
            r"\\W", "", message_role.group(1)
        ).casefold()
        document_title = re.sub(
            r"\\W", "", document_role.group(1)
        ).casefold()

        if message_title != document_title:
            explanation = (
                "The role titles stated in the message and document do not match."
            )
            signals.extend(
                (
                    _Signal(
                        IndicatorCategory.RECRUITMENT_INCONSISTENCY,
                        FindingSeverity.MEDIUM,
                        explanation,
                        EvidenceSource.MESSAGE,
                        message[message_role.start():message_role.end()],
                    ),
                    _Signal(
                        IndicatorCategory.RECRUITMENT_INCONSISTENCY,
                        FindingSeverity.MEDIUM,
                        explanation,
                        EvidenceSource.DOCUMENT,
                        document[document_role.start():document_role.end()],
                    ),
                )
            )

    return signals


def _sentence_containing(text: str, start: int, end: int) -> str:
    left = max(text.rfind(".", 0, start), text.rfind("!", 0, start), text.rfind("?", 0, start), text.rfind("\n", 0, start)) + 1
    candidates = [index for mark in (".", "!", "?", "\n") if (index := text.find(mark, end)) >= 0]
    right = min(candidates) + 1 if candidates else len(text)
    return text[left:right].strip()


def _detect_impersonation(text: str, source: EvidenceSource) -> list[_Signal]:
    signals: list[_Signal] = []

    for email_match in _FREE_EMAIL.finditer(text):
        sentence_start = max(
            text.rfind(".", 0, email_match.start()),
            text.rfind("!", 0, email_match.start()),
            text.rfind("?", 0, email_match.start()),
            text.rfind("\n", 0, email_match.start()),
        ) + 1

        sentence_end_candidates = [
            index
            for mark in (".", "!", "?", "\n")
            if (index := text.find(mark, email_match.end())) >= 0
        ]
        sentence_end = (
            min(sentence_end_candidates) + 1
            if sentence_end_candidates
            else len(text)
        )

        current_sentence = text[sentence_start:sentence_end].strip()
        claim_text = current_sentence
        evidence = current_sentence
        claim_match = _OFFICIAL_CLAIM.search(claim_text)

        if claim_match is None:
            if sentence_start <= 0:
                continue

            boundary_search_end = max(0, sentence_start - 2)
            previous_start = max(
                text.rfind(".", 0, boundary_search_end),
                text.rfind("!", 0, boundary_search_end),
                text.rfind("?", 0, boundary_search_end),
                text.rfind("\n", 0, boundary_search_end),
            ) + 1

            previous_sentence_raw = text[previous_start:sentence_start]
            previous_sentence = previous_sentence_raw.strip()

            if not previous_sentence or "\n\n" in previous_sentence_raw:
                continue

            claim_match = _OFFICIAL_CLAIM.search(previous_sentence)
            if claim_match is None:
                continue

            claim_text = previous_sentence
            evidence = text[previous_start:sentence_end].strip()

        if _IMPERSONATION_NEGATION.search(claim_text[:claim_match.start()]):
            continue

        signals.append(
            _Signal(
                IndicatorCategory.POSSIBLE_IMPERSONATION,
                FindingSeverity.LOW,
                "The text pairs a claimed recruiting affiliation with a public email service; this is only a contextual cue and does not verify identity.",
                source,
                evidence,
            )
        )

    return signals


def _url_has_structural_warning(value: str) -> bool:
    candidate = value.rstrip(_TRAILING_URL_PUNCTUATION)
    parsed = urlsplit(candidate if "://" in candidate else f"https://{candidate}")
    host = (parsed.hostname or "").lower().rstrip(".")
    if not host:
        return False
    return bool(
        parsed.username
        or parsed.password
        or "xn--" in host
        or host in _SHORTENER_HOSTS
        or re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", host)
    )


def _detect_urls(text: str, source: EvidenceSource) -> list[_Signal]:
    signals: list[_Signal] = []
    for match in _URL_PATTERN.finditer(text):
        quote = match.group(0).rstrip(_TRAILING_URL_PUNCTUATION)
        if quote and _url_has_structural_warning(quote) and _non_negated_match(text, match, _URL_NEGATION):
            signals.append(
                _Signal(
                    IndicatorCategory.SUSPICIOUS_URL,
                    FindingSeverity.LOW,
                    "The URL has a structural feature commonly associated with obfuscated or shortened links; its destination has not been externally checked.",
                    source,
                    quote,
                )
            )
    return signals


def _signals_for_source(text: str, source: EvidenceSource) -> list[_Signal]:
    signals: list[_Signal] = []
    _add_match_signals(
        signals,
        text,
        source,
        IndicatorCategory.ADVANCE_PAYMENT,
        "The text appears to request an upfront payment connected to recruitment. This is an indicator to verify, not proof of fraud.",
        FindingSeverity.HIGH,
        _FEE_REQUEST_PATTERNS,
        negation=_FEE_NEGATION_RE,
    )
    _add_match_signals(
        signals,
        text,
        source,
        IndicatorCategory.ADVANCE_PAYMENT,
        "The text links a recruitment, placement, consultancy, training or government-job process to a payment request. Verify the stated cost independently; this is an indicator, not proof of fraud.",
        FindingSeverity.HIGH,
        _INDIA_RECRUITMENT_PAYMENT_PATTERNS,
        negation=_FEE_NEGATION_RE,
    )
    _add_match_signals(
        signals,
        text,
        source,
        IndicatorCategory.UNREALISTIC_COMPENSATION,
        "The text combines an unusually certain or large compensation promise with little experience or interview requirements.",
        FindingSeverity.HIGH,
        _UNREALISTIC_PAY_PATTERNS,
    )
    _add_match_signals(
        signals,
        text,
        source,
        IndicatorCategory.URGENCY_AND_PRESSURE,
        "The text uses a specific high-pressure deadline or demand to act immediately.",
        FindingSeverity.HIGH,
        (_PRESSURE_PATTERNS[0],),
    )
    _add_match_signals(
        signals,
        text,
        source,
        IndicatorCategory.URGENCY_AND_PRESSURE,
        "The text mentions limited availability without a clear coercive demand; treat it as a weak contextual signal.",
        FindingSeverity.LOW,
        (_PRESSURE_PATTERNS[1],),
    )

    for match in _SENSITIVE_REQUEST.finditer(text):
        if not _non_negated_match(text, match, _SENSITIVE_NEGATION):
            continue
        quote = text[match.start() : match.end()]
        severe = bool(_HIGHLY_SENSITIVE.search(quote))
        premature = bool(_PREMATURE_SENSITIVE_CONTEXT.search(text[max(0, match.start() - 100) : match.end() + 100]))
        if not severe and not premature:
            continue
        signals.append(
            _Signal(
                IndicatorCategory.SENSITIVE_INFORMATION,
                FindingSeverity.HIGH if severe else FindingSeverity.MEDIUM,
                "The text requests highly sensitive credentials or information before a clearly described secure hiring stage.",
                source,
                quote,
            )
        )

    # India-specific Aadhaar, PAN and UPI PIN requests.
    for match in _INDIA_SENSITIVE_REQUEST.finditer(text):
        if not _non_negated_match(text, match, _SENSITIVE_NEGATION):
            continue

        quote = text[match.start() : match.end()]
        context = text[max(0, match.start() - 100) : min(len(text), match.end() + 80)]

        is_id_document = bool(_INDIA_ID_DOCUMENT.search(quote))
        post_offer_context = bool(_POST_OFFER_ID_CONTEXT.search(context))

        # Ordinary post-offer identity-document collection is not flagged.
        if is_id_document and post_offer_context:
            continue

        severe = bool(_INDIA_HIGHLY_SENSITIVE.search(quote))
        signals.append(
            _Signal(
                IndicatorCategory.SENSITIVE_INFORMATION,
                FindingSeverity.HIGH if severe else FindingSeverity.MEDIUM,
                "The text requests Indian identity information or a sensitive payment credential. Verify the hiring stage and never disclose a UPI PIN or other financial authentication credential.",
                source,
                quote,
            )
        )

    channel_matches: list[re.Match[str]] = []
    for pattern in _SUSPICIOUS_CHANNEL_PATTERNS:
        channel_matches.extend(pattern.finditer(text))
    for match in channel_matches:
        if not _non_negated_match(text, match, _CHANNEL_NEGATION):
            continue
        signals.append(
            _Signal(
                IndicatorCategory.SUSPICIOUS_COMMUNICATION_CHANNEL,
                FindingSeverity.MEDIUM,
                "The text directs recruitment communication away from official company channels or insists on a personal messaging channel.",
                source,
                text[match.start() : match.end()],
            )
        )

    signals.extend(_detect_impersonation(text, source))
    signals.extend(_detect_urls(text, source))
    return signals


def detect_indicators(
    recruitment_message: str | None,
    document_text: str | None = None,
) -> list[AnalysisFinding]:
    """Return deduplicated, evidence-backed indicator findings.

    Every evidence quotation is sliced directly from ``recruitment_message``
    or ``document_text``. Empty inputs produce no findings. This function does
    not return a risk label or numerical score.
    """
    sources = _input_sources(recruitment_message, document_text)
    if not sources:
        return []

    signals: list[_Signal] = []
    for source, text in sources:
        signals.extend(_signals_for_source(text, source))
    signals.extend(_detect_inconsistencies(sources))

    results: dict[IndicatorCategory, _CategoryResult] = {}
    for signal in signals:
        result = results.get(signal.category)
        if result is None:
            results[signal.category] = _CategoryResult(
                severity=signal.severity,
                explanation=signal.explanation,
            )
            result = results[signal.category]
        result.add(signal)

    return [
        AnalysisFinding(
            category=category,
            severity=results[category].severity,
            explanation=results[category].explanation,
            supporting_evidence=results[category].evidence,
        )
        for category in IndicatorCategory
        if category in results
    ]
