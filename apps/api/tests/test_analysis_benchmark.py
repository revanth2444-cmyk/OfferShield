
"""Reproducible synthetic benchmark for deterministic recruitment indicators.

This benchmark is an engineering evaluation tool, not evidence of real-world
fraud-detection accuracy. All scenarios are synthetic.
"""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from app.schemas.analysis import IndicatorCategory
from app.services.analysis.rules import detect_indicators


@dataclass(frozen=True)
class EvaluationCase:
    case_id: str
    description: str
    message: str
    expected_categories: frozenset[IndicatorCategory]
    document: str | None = None


@dataclass(frozen=True)
class CategoryMetrics:
    category: IndicatorCategory
    true_positive: int
    false_positive: int
    false_negative: int
    true_negative: int
    precision: float | None
    recall: float | None
    f1: float | None
    false_positive_rate: float | None
    positive_support: int
    negative_support: int


EVALUATION_DATASET: tuple[EvaluationCase, ...] = (
    EvaluationCase(
        case_id="POS-001",
        description="Recruitment application fee request",
        message="To continue, you must pay a $75 registration fee before the interview.",
        expected_categories=frozenset({IndicatorCategory.ADVANCE_PAYMENT}),
    ),
    EvaluationCase(
        case_id="POS-002",
        description="Unrealistic compensation promise",
        message="Earn up to $9,000 per week with no experience required.",
        expected_categories=frozenset({
            IndicatorCategory.UNREALISTIC_COMPENSATION
        }),
    ),
    EvaluationCase(
        case_id="POS-003",
        description="High-pressure offer deadline",
        message="You must decide today or lose this offer.",
        expected_categories=frozenset({
            IndicatorCategory.URGENCY_AND_PRESSURE
        }),
    ),
    EvaluationCase(
        case_id="POS-004",
        description="Premature request for financial information",
        message="Please send your bank account details before the interview.",
        expected_categories=frozenset({
            IndicatorCategory.SENSITIVE_INFORMATION
        }),
    ),
    EvaluationCase(
        case_id="POS-005",
        description="Exclusive unofficial communication channel",
        message="Use WhatsApp only instead of company email.",
        expected_categories=frozenset({
            IndicatorCategory.SUSPICIOUS_COMMUNICATION_CHANNEL
        }),
    ),
    EvaluationCase(
        case_id="POS-006",
        description="Potential recruiter impersonation signal",
        message="I am an official recruiter for Acme Corp; email acme.hiring@gmail.com.",
        expected_categories=frozenset({
            IndicatorCategory.POSSIBLE_IMPERSONATION
        }),
    ),
    EvaluationCase(
        case_id="POS-007",
        description="Shortened application URL",
        message="Apply at https://bit.ly/offer-review",
        expected_categories=frozenset({
            IndicatorCategory.SUSPICIOUS_URL
        }),
    ),
    EvaluationCase(
        case_id="POS-008",
        description="Conflicting salary terms across sources",
        message="The salary is $70,000 per year.",
        document="The salary is $95,000 per year.",
        expected_categories=frozenset({
            IndicatorCategory.RECRUITMENT_INCONSISTENCY
        }),
    ),
    EvaluationCase(
        case_id="NEG-001",
        description="Ordinary interview and employment communication",
        message=(
            "We invite you to interview for the Data Analyst role. "
            "The salary is $80,000 per year. Please respond by Friday "
            "if you remain interested. A standard background check "
            "follows a written offer."
        ),
        expected_categories=frozenset(),
    ),
    EvaluationCase(
        case_id="NEG-002",
        description="Advice warning applicants against application fees",
        message="Never pay an employment application fee; legitimate employers should not request one.",
        expected_categories=frozenset(),
    ),
    EvaluationCase(
        case_id="NEG-003",
        description="Advice warning applicants against sharing passwords",
        message="Do not send your password to a recruiter.",
        expected_categories=frozenset(),
    ),
    EvaluationCase(
        case_id="NEG-004",
        description="Warning about shortened links",
        message="Avoid shortened links such as https://bit.ly/example.",
        expected_categories=frozenset(),
    ),
    EvaluationCase(
        case_id="NEG-005",
        description="Warning describing a fake recruiter",
        message="The message warns applicants not to contact a fake recruiter on WhatsApp.",
        expected_categories=frozenset(),
    ),
    EvaluationCase(
        case_id="NEG-006",
        description="Ordinary salary claim",
        message="The salary is $250,000 per year, based on experience and qualifications.",
        expected_categories=frozenset(),
    ),
    EvaluationCase(
        case_id="NEG-007",
        description="Consistent remote-work terms across sources",
        message="Position: Data Analyst. The job is fully remote.",
        document="Position: Data Analyst. This is a fully remote role.",
        expected_categories=frozenset(),
    ),
    EvaluationCase(
        case_id="NEG-008",
        description="Consistent salary terms across sources",
        message="The salary is $70,000 per year.",
        document="The salary is $70,000 per year.",
        expected_categories=frozenset(),
    ),
    EvaluationCase(
        case_id="POS-009",
        description="Application fee request with uppercase wording",
        message="To Continue, You MUST PAY $75 APPLICATION FEE.",
        expected_categories=frozenset({
            IndicatorCategory.ADVANCE_PAYMENT
        }),
    ),
    EvaluationCase(
        case_id="POS-010",
        description="Unusually high compensation with no experience requirement",
        message="EARN UP TO $9,000 PER WEEK WITH NO EXPERIENCE REQUIRED.",
        expected_categories=frozenset({
            IndicatorCategory.UNREALISTIC_COMPENSATION
        }),
    ),
    EvaluationCase(
        case_id="POS-011",
        description="Urgent offer expiration",
        message="ACT NOW: this offer expires today.",
        expected_categories=frozenset({
            IndicatorCategory.URGENCY_AND_PRESSURE
        }),
    ),
    EvaluationCase(
        case_id="POS-012",
        description="Premature passport information request",
        message="SEND YOUR PASSPORT NUMBER BEFORE THE INTERVIEW.",
        expected_categories=frozenset({
            IndicatorCategory.SENSITIVE_INFORMATION
        }),
    ),
    EvaluationCase(
        case_id="POS-013",
        description="Exclusive Telegram communication",
        message="Use TELEGRAM ONLY instead of the official email.",
        expected_categories=frozenset({
            IndicatorCategory.SUSPICIOUS_COMMUNICATION_CHANNEL
        }),
    ),
    EvaluationCase(
        case_id="POS-014",
        description="Recruiter using a suspicious lookalike email identity",
        message="Official recruiter for Acme; hiring@acme-careers@gmail.com",
        expected_categories=frozenset({
            IndicatorCategory.POSSIBLE_IMPERSONATION
        }),
    ),
    EvaluationCase(
        case_id="POS-015",
        description="Internationalised or encoded suspicious URL",
        message="Open https://xn--acme-9za.example/jobs",
        expected_categories=frozenset({
            IndicatorCategory.SUSPICIOUS_URL
        }),
    ),
    EvaluationCase(
        case_id="POS-016",
        description="Conflicting role and work-location terms",
        message="Position: Data Analyst. The job is fully remote.",
        document="Position: Sales Associate. This is an on-site role.",
        expected_categories=frozenset({
            IndicatorCategory.RECRUITMENT_INCONSISTENCY
        }),
    ),
)


def evaluate_category(
    category: IndicatorCategory,
    cases: tuple[EvaluationCase, ...],
) -> CategoryMetrics:
    """Calculate binary classification metrics for one category."""

    tp = fp = fn = tn = 0

    for case in cases:
        expected = category in case.expected_categories
        detected = category in {
            finding.category
            for finding in detect_indicators(case.message, case.document)
        }

        if expected and detected:
            tp += 1
        elif not expected and detected:
            fp += 1
        elif expected and not detected:
            fn += 1
        else:
            tn += 1

    positive_support = tp + fn
    negative_support = fp + tn

    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / positive_support if positive_support else None

    if precision is None or recall is None:
        f1 = None
    elif precision + recall == 0:
        f1 = 0.0
    else:
        f1 = 2 * precision * recall / (precision + recall)

    false_positive_rate = (
        fp / negative_support if negative_support else None
    )

    return CategoryMetrics(
        category=category,
        true_positive=tp,
        false_positive=fp,
        false_negative=fn,
        true_negative=tn,
        precision=precision,
        recall=recall,
        f1=f1,
        false_positive_rate=false_positive_rate,
        positive_support=positive_support,
        negative_support=negative_support,
    )


def run_benchmark() -> tuple[CategoryMetrics, ...]:
    """Evaluate every indicator category against the synthetic dataset."""

    return tuple(
        evaluate_category(category, EVALUATION_DATASET)
        for category in IndicatorCategory
    )


def format_metric(value: float | None) -> str:
    """Format a metric as a percentage or mark it unavailable."""

    return "N/A" if value is None else f"{value * 100:.1f}%"


def print_benchmark_report(
    metrics: tuple[CategoryMetrics, ...],
) -> None:
    """Print a readable category-level evaluation report."""

    print("\nOFFER SHIELD — SYNTHETIC RULE BENCHMARK")
    print("=" * 105)
    print(f"Evaluation scenarios: {len(EVALUATION_DATASET)}")
    print(
        "Positive scenarios: "
        f"{sum(bool(case.expected_categories) for case in EVALUATION_DATASET)}"
    )
    print(
        "Negative scenarios: "
        f"{sum(not case.expected_categories for case in EVALUATION_DATASET)}"
    )
    print("-" * 105)

    header = (
        f"{'Category':38} {'TP':>3} {'FP':>3} {'FN':>3} {'TN':>3} "
        f"{'Precision':>10} {'Recall':>9} {'F1':>9} {'FPR':>9}"
    )
    print(header)
    print("-" * 105)

    for item in metrics:
        print(
            f"{item.category.value:38} "
            f"{item.true_positive:>3} "
            f"{item.false_positive:>3} "
            f"{item.false_negative:>3} "
            f"{item.true_negative:>3} "
            f"{format_metric(item.precision):>10} "
            f"{format_metric(item.recall):>9} "
            f"{format_metric(item.f1):>9} "
            f"{format_metric(item.false_positive_rate):>9}"
        )

    print("=" * 105)
    print(
        "IMPORTANT: These are synthetic test results, not measured "
        "real-world detection performance."
    )


def test_evaluation_dataset_has_unique_ids_and_valid_inputs() -> None:
    case_ids = [case.case_id for case in EVALUATION_DATASET]

    assert len(case_ids) == len(set(case_ids))
    assert len(EVALUATION_DATASET) == 24

    for case in EVALUATION_DATASET:
        assert case.case_id
        assert case.description
        assert case.message.strip()
        assert isinstance(case.expected_categories, frozenset)

        for category in case.expected_categories:
            assert isinstance(category, IndicatorCategory)


def test_dataset_covers_every_indicator_category() -> None:
    expected_coverage = {
        category
        for case in EVALUATION_DATASET
        for category in case.expected_categories
    }

    assert expected_coverage == set(IndicatorCategory)


def test_metric_calculation_handles_perfect_classification() -> None:
    cases = (
        EvaluationCase(
            case_id="METRIC-POS",
            description="Positive metric fixture",
            message="To continue, you must pay a $75 registration fee before the interview.",
            expected_categories=frozenset({
                IndicatorCategory.ADVANCE_PAYMENT
            }),
        ),
        EvaluationCase(
            case_id="METRIC-NEG",
            description="Negative metric fixture",
            message="We invite you to interview for the Data Analyst role.",
            expected_categories=frozenset(),
        ),
    )

    result = evaluate_category(
        IndicatorCategory.ADVANCE_PAYMENT,
        cases,
    )

    assert result.true_positive == 1
    assert result.false_positive == 0
    assert result.false_negative == 0
    assert result.true_negative == 1
    assert result.precision == 1.0
    assert result.recall == 1.0
    assert result.f1 == 1.0
    assert result.false_positive_rate == 0.0


def test_metric_calculation_handles_missing_positive_support() -> None:
    cases = (
        EvaluationCase(
            case_id="METRIC-EMPTY",
            description="No positive examples",
            message="We invite you to interview for the Data Analyst role.",
            expected_categories=frozenset(),
        ),
    )

    result = evaluate_category(
        IndicatorCategory.ADVANCE_PAYMENT,
        cases,
    )

    assert result.positive_support == 0
    assert result.recall is None
    assert result.f1 is None


def test_benchmark_runs_and_reports_all_categories() -> None:
    metrics = run_benchmark()

    assert len(metrics) == len(IndicatorCategory)

    for item in metrics:
        assert (
            item.true_positive
            + item.false_positive
            + item.false_negative
            + item.true_negative
            == len(EVALUATION_DATASET)
        )

    print_benchmark_report(metrics)
