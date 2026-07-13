import logging
from datetime import UTC, datetime
from typing import Any, cast
from uuid import UUID

logger = logging.getLogger(__name__)

LEGACY_RESULT_COLUMNS = {
    "evaluation_run_id",
    "rag_system_id",
    "question",
    "generated_answer",
    "reference_answer",
    "retrieved_contexts",
    "scores",
    "latency_ms",
}


def enrich_evaluation_run(run: dict[str, Any]) -> dict[str, Any]:
    """Join run-snapshot metadata into results for old and new database schemas."""
    configuration = cast(dict[str, Any], run.get("configuration") or {})
    samples = cast(list[dict[str, Any]], configuration.get("samples") or [])
    samples_by_question = {str(sample.get("question")): sample for sample in samples}
    for result in cast(list[dict[str, Any]], run.get("evaluation_results") or []):
        sample = samples_by_question.get(str(result.get("question")))
        if sample:
            fields = {
                "question_id": sample.get("question_id"),
                "golden_document_id": sample.get("document_id"),
                "document_title": sample.get("document_title"),
                "answerable": sample.get("answerable"),
                "context_expected": sample.get("answerable"),
                "question_type": sample.get("question_type"),
                "difficulty": sample.get("difficulty"),
                "supporting_pages": sample.get("supporting_pages") or [],
                "supporting_section": sample.get("supporting_section"),
                "evidence_text": sample.get("evidence_text"),
                "expected_citation": sample.get("expected_citation"),
                "evaluation_notes": sample.get("evaluation_notes"),
            }
            for name, value in fields.items():
                if result.get(name) is None:
                    result[name] = value
        contexts = cast(list[Any], result.get("retrieved_contexts") or [])
        scores = cast(dict[str, Any], result.get("scores") or {})
        if result.get("retrieved_context_count") is None:
            result["retrieved_context_count"] = len(contexts)
        if result.get("zero_relevant_context") is None:
            result["zero_relevant_context"] = not contexts or scores.get("context_precision") == 0
        if result.get("context_status") is None and result.get("answerable") is not None:
            if result["answerable"]:
                result["context_status"] = (
                    "missing_required" if result["zero_relevant_context"] else "retrieved_required"
                )
            else:
                result["context_status"] = (
                    "expected_none" if result["zero_relevant_context"] else "retrieved_for_unanswerable"
                )
    return run


class SupabaseEvaluationRepository:
    def __init__(self, client: Any) -> None:
        self.client = client

    def create_run(self, **values: Any) -> UUID:
        return UUID(self.client.table("evaluation_runs").insert(values).execute().data[0]["id"])

    def add_result(self, **values: Any) -> None:
        values["evaluation_run_id"] = str(values["evaluation_run_id"])
        try:
            self.client.table("evaluation_results").insert(values).execute()
        except Exception as exc:
            if getattr(exc, "code", None) != "PGRST204":
                raise
            logger.warning(
                "Golden metadata columns are not migrated; storing the legacy result shape. "
                "Apply migration 003_golden_dataset_metadata.sql."
            )
            legacy_values = {name: value for name, value in values.items() if name in LEGACY_RESULT_COLUMNS}
            self.client.table("evaluation_results").insert(legacy_values).execute()

    def update_run(self, run_id: UUID, **values: Any) -> None:
        self.client.table("evaluation_runs").update(values).eq("id", str(run_id)).execute()

    def claim_next_pending(self) -> dict[str, Any] | None:
        rows = (
            self.client.table("evaluation_runs")
            .select("*")
            .eq("status", "pending")
            .order("created_at")
            .limit(1)
            .execute()
            .data
        )
        if not rows:
            return None
        run = rows[0]
        claimed = (
            self.client.table("evaluation_runs")
            .update({"status": "running"})
            .eq("id", run["id"])
            .eq("status", "pending")
            .execute()
            .data
        )
        return claimed[0] if claimed else None

    def list_runs(self) -> list[dict[str, Any]]:
        return cast(
            list[dict[str, Any]],
            self.client.table("evaluation_runs").select("*").order("created_at", desc=True).execute().data,
        )

    def get_run(self, run_id: UUID) -> dict[str, Any] | None:
        rows = (
            self.client.table("evaluation_runs")
            .select("*, evaluation_results(*)")
            .eq("id", str(run_id))
            .limit(1)
            .execute()
            .data
        )
        return enrich_evaluation_run(rows[0]) if rows else None

    def is_run_active(self, run_id: UUID) -> bool:
        return self.get_run_status(run_id) == "running"

    def get_run_status(self, run_id: UUID) -> str | None:
        rows = self.client.table("evaluation_runs").select("status").eq("id", str(run_id)).limit(1).execute().data
        return str(rows[0]["status"]) if rows else None

    def delete_run(self, run_id: UUID) -> bool:
        # Signal cancellation before deleting the queue row. The worker polls the
        # status and stops the targeted run as soon as its current provider call returns.
        (
            self.client.table("evaluation_runs")
            .update(
                {
                    "status": "cancelled",
                    "completed_at": datetime.now(UTC).isoformat(),
                    "error_message": None,
                }
            )
            .eq("id", str(run_id))
            .in_("status", ["pending", "running"])
            .execute()
        )
        return bool(self.client.table("evaluation_runs").delete().eq("id", str(run_id)).execute().data)
