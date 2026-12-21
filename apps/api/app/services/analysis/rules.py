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
)
_FEE_NEGATION_RE = re.compile(r"\b(?:no|not|never|without|waive[ds]?)\b[^.!?\n]{0,35}$", re.IGNORECASE)

_UNREALISTIC_PAY_PATTERNS = (
    re.compile(
        r"\b(?:guaranteed|earn\s+up\s+to|make\s+up\s+to)\b[^.!?\n]{0,90}"
        r"(?:\$\s*[\d,]+\s*(?:per|/)\s*(?:day|week)|six[- ]figure(?:\s+salary|\s+income)?|"
        r"unlimited\s+(?:income|earnings))[^.!?\n]{0,65}"
        r"\b(?:no\s+experience|without\s+experience|no\s+interview|few\s+minutes\s+a\s+day)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:no\s+experience|without\s+experience|no\s+interview|few\s+minutes\s+a\s+day)\b"
        r"[^.!?\n]{0,90}(?:\$\s*[\d,]+\s*(?:per|/)\s*(?:day|week)|six[- ]figure(?:\s+salary|\s+income)?|"
        r"unlimited\s+(?:income|earnings))",
        re.IGNORECASE,
    ),
    re.compile(
        r"\bguaranteed\s+(?:salary|income|earnings)\b[^.!?\n]{0,60}"
        r"\b(?:no\s+experience|without\s+experience|no\s+interview)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:earn|make)\s+\$\s*[\d,]+\s*(?:per|/)\s*(?:day|week)\b[^.!?\n]{0,55}"
        r"\b(?:no\s+experience|without\s+experience|no\s+interview|few\s+minutes\s+a\s+day)\b",
        re.IGNORECASE,
    ),
)

_PRESSURE_PATTERNS = (
    re.compile(
        r"\b(?:act\s+now|respond\s+immediately|accept\s+(?:the\s+)?(?:offer|job)\s+now|"
        r"must\s+(?:accept|decide|pay|respond)\s+(?:today|now|immediately)|"
        r"offer\s+(?:expires?|ends?)\s+(?:today|tonight|in\s+\d+\s+hours?)|"
        r"(?:only|just)\s+\d+\s+(?:spots?|positions?)\s+left)\b",
        re.IGNORECASE,
    ),
    re.compile(r"\b(?:limited|few)\s+(?:time|spots?|positions?)\s+(?:only|remaining|left)\b", re.IGNORECASE),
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

_OFFICIAL_CLAIM = re.compile(r"\b(?:official\s+)?(?:recruiter|representative|talent\s+acquisition)\s+(?:for|at|from)\b", re.IGNORECASE)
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


def _detect_inconsistencies(sources: tuple[tuple[EvidenceSource, str], ...]) -> list[_Signal]:
    by_source = {source: text for source, text in sources}
    if EvidenceSource.MESSAGE not in by_source or EvidenceSource.DOCUMENT not in by_source:
        return []

    message = by_source[EvidenceSource.MESSAGE]
    document = by_source[EvidenceSource.DOCUMENT]
    signal_pairs: list[tuple[re.Pattern[str], re.Pattern[str], str]] = [
        (_REMOTE_FACT, _ONSITE_FACT, "The message and document describe conflicting remote and on-site work arrangements."),
        (_ONSITE_FACT, _REMOTE_FACT, "The message and document describe conflicting on-site and remote work arrangements."),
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
                        message[message_match.start() : message_match.end()],
                    ),
                    _Signal(
                        IndicatorCategory.RECRUITMENT_INCONSISTENCY,
                        FindingSeverity.MEDIUM,
                        explanation,
                        EvidenceSource.DOCUMENT,
                        document[document_match.start() : document_match.end()],
                    ),
                )
            )

    message_salary = _SALARY_FACT.search(message)
    document_salary = _SALARY_FACT.search(document)
    if message_salary and document_salary:
        message_value = re.sub(r"\W", "", message_salary.group(0).split(maxsplit=1)[-1]).lower()
        document_value = re.sub(r"\W", "", document_salary.group(0).split(maxsplit=1)[-1]).lower()
        if message_value != document_value:
            explanation = "The salary terms stated in the message and document do not match."
            signals.extend(
                (
                    _Signal(IndicatorCategory.RECRUITMENT_INCONSISTENCY, FindingSeverity.MEDIUM, explanation, EvidenceSource.MESSAGE, message[message_salary.start() : message_salary.end()]),
                    _Signal(IndicatorCategory.RECRUITMENT_INCONSISTENCY, FindingSeverity.MEDIUM, explanation, EvidenceSource.DOCUMENT, document[document_salary.start() : document_salary.end()]),
                )
            )

    message_role = _ROLE_FACT.search(message)
    document_role = _ROLE_FACT.search(document)
    if message_role and document_role:
        message_title = re.sub(r"\W", "", message_role.group(1)).lower()
        document_title = re.sub(r"\W", "", document_role.group(1)).lower()
        if message_title != document_title:
            explanation = "The role titles stated in the message and document do not match."
            signals.extend(
                (
                    _Signal(IndicatorCategory.RECRUITMENT_INCONSISTENCY, FindingSeverity.MEDIUM, explanation, EvidenceSource.MESSAGE, message[message_role.start() : message_role.end()]),
                    _Signal(IndicatorCategory.RECRUITMENT_INCONSISTENCY, FindingSeverity.MEDIUM, explanation, EvidenceSource.DOCUMENT, document[document_role.start() : document_role.end()]),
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
        sentence = _sentence_containing(text, email_match.start(), email_match.end())
        if not _OFFICIAL_CLAIM.search(sentence):
            continue
        claim_match = _OFFICIAL_CLAIM.search(sentence)
        if claim_match and _IMPERSONATION_NEGATION.search(sentence[: claim_match.start()]):
            continue
        signals.append(
            _Signal(
                IndicatorCategory.POSSIBLE_IMPERSONATION,
                FindingSeverity.LOW,
                "The text pairs a claimed recruiting affiliation with a public email service; this is only a contextual cue and does not verify identity.",
                source,
                sentence,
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
    if not channel_matches:
        for match in _WEAK_CHANNEL_PATTERN.finditer(text):
            if not _non_negated_match(text, match, _CHANNEL_NEGATION):
                continue
            signals.append(
                _Signal(
                    IndicatorCategory.SUSPICIOUS_COMMUNICATION_CHANNEL,
                    FindingSeverity.LOW,
                    "A personal messaging app is mentioned, but the text does not establish that it is exclusive or improper; this is a weak contextual signal.",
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
