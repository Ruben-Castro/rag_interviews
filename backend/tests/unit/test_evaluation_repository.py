from types import SimpleNamespace
from uuid import uuid4

from app.repositories.evaluation_repository import SupabaseEvaluationRepository, enrich_evaluation_run


def test_enriches_legacy_result_from_run_snapshot() -> None:
    run = {
        "configuration": {
            "samples": [
                {
                    "question_id": "Q-1",
                    "document_id": "DOC-1",
                    "document_title": "Report",
                    "question": "Who was named?",
                    "reference_answer": "The document does not identify a person.",
                    "answerable": False,
                    "question_type": "unanswerable",
                    "difficulty": "easy",
                    "supporting_pages": [],
                    "supporting_section": None,
                    "evidence_text": None,
                    "expected_citation": None,
                    "evaluation_notes": "Expected behavior: abstain.",
                }
            ]
        },
        "evaluation_results": [
            {
                "question": "Who was named?",
                "retrieved_contexts": [],
                "scores": {"context_precision": None},
            }
        ],
    }

    result = enrich_evaluation_run(run)["evaluation_results"][0]

    assert result["question_id"] == "Q-1"
    assert result["golden_document_id"] == "DOC-1"
    assert result["answerable"] is False
    assert result["context_expected"] is False
    assert result["zero_relevant_context"] is True
    assert result["context_status"] == "expected_none"


class RecordingQuery:
    def __init__(self, calls: list[tuple[str, object]], action: str) -> None:
        self.calls = calls
        self.action = action

    def update(self, values: dict[str, object]) -> "RecordingQuery":
        self.calls.append(("update", values))
        return self

    def delete(self) -> "RecordingQuery":
        self.calls.append(("delete", None))
        return self

    def eq(self, column: str, value: object) -> "RecordingQuery":
        self.calls.append(("eq", (column, value)))
        return self

    def in_(self, column: str, values: list[str]) -> "RecordingQuery":
        self.calls.append(("in", (column, values)))
        return self

    def execute(self) -> SimpleNamespace:
        self.calls.append(("execute", self.action))
        return SimpleNamespace(data=[{"id": "deleted"}] if self.action == "delete" else [])


class RecordingClient:
    def __init__(self) -> None:
        self.calls: list[tuple[str, object]] = []

    def table(self, name: str) -> RecordingQuery:
        self.calls.append(("table", name))
        action = "delete" if any(call[0] == "execute" for call in self.calls) else "update"
        return RecordingQuery(self.calls, action)


def test_delete_signals_cancellation_before_removing_the_run() -> None:
    client = RecordingClient()
    run_id = uuid4()

    assert SupabaseEvaluationRepository(client).delete_run(run_id) is True

    update_values = next(value for action, value in client.calls if action == "update")
    assert isinstance(update_values, dict)
    assert update_values["status"] == "cancelled"
    assert ("in", ("status", ["pending", "running"])) in client.calls
    assert [value for action, value in client.calls if action == "execute"] == ["update", "delete"]
