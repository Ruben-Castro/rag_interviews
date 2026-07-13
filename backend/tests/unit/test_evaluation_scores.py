import math
from typing import Any
from uuid import uuid4

import pytest

from app.services.evaluation_service import (
    EvaluationCancelled,
    EvaluationService,
    abstention_scores,
    context_outcome,
    normalize_scores,
)


def test_abstention_score_requires_the_explicit_not_found_response() -> None:
    assert abstention_scores("NOT FOUND")["abstention_accuracy"] == 1.0
    assert abstention_scores("  not   found  ")["abstention_accuracy"] == 1.0
    assert abstention_scores("The answer was not found.")["abstention_accuracy"] == 0.0
    assert abstention_scores("NOT FOUND")["faithfulness"] is None


def test_normalize_scores_replaces_non_finite_values_with_none() -> None:
    scores = normalize_scores(
        {
            "faithfulness": 0.75,
            "response_relevancy": math.nan,
            "context_precision": math.inf,
            "context_recall": None,
        }
    )

    assert scores == {
        "faithfulness": 0.75,
        "response_relevancy": None,
        "context_precision": None,
        "context_recall": None,
    }


def test_context_outcome_distinguishes_required_and_intentionally_missing_context() -> None:
    assert context_outcome(True, 0, None) == (True, "missing_required")
    assert context_outcome(True, 3, 0.5) == (False, "retrieved_required")
    assert context_outcome(False, 0, None) == (True, "expected_none")
    assert context_outcome(False, 3, 0.0) == (True, "expected_none")
    assert context_outcome(False, 3, 0.5) == (False, "retrieved_for_unanswerable")


class InactiveEvaluationRepository:
    def is_run_active(self, _run_id: Any) -> bool:
        return False


def test_worker_detects_a_deleted_run() -> None:
    service = EvaluationService(
        rag=object(),  # type: ignore[arg-type]
        evaluator=object(),  # type: ignore[arg-type]
        repository=InactiveEvaluationRepository(),  # type: ignore[arg-type]
    )

    with pytest.raises(EvaluationCancelled):
        service._ensure_run_active(uuid4())
