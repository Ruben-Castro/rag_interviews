import json
from pathlib import Path
from typing import Any
from uuid import UUID

from openpyxl import load_workbook

from app.core.exceptions import EvaluationError
from app.domain.interfaces import DocumentRepository
from app.schemas.evaluations import EvaluationSample


class GoldenDatasetService:
    def __init__(self, path: str, documents: DocumentRepository) -> None:
        self.path = Path(path)
        self.documents = documents

    def load(self) -> list[EvaluationSample]:
        if not self.path.is_file():
            raise EvaluationError(f"Golden dataset was not found at {self.path}.")
        ready, _ = self.documents.list(1, 1000, "ready", None)
        document_ids: dict[str, UUID] = {document.original_filename.split("_", 1)[0]: document.id for document in ready}
        samples: list[EvaluationSample] = []
        seen_question_ids: set[str] = set()
        for row in self._rows():
            external_id = str(row["document_id"])
            selected = document_ids.get(external_id)
            if selected is None:
                raise EvaluationError(f"Upload the ready PDF for {external_id} before running the golden evaluation.")
            question_id = str(row["question_id"])
            if question_id in seen_question_ids:
                raise EvaluationError(f"Golden dataset contains duplicate question ID {question_id}.")
            seen_question_ids.add(question_id)
            answerable = self._as_bool(row["answerable"])
            samples.append(
                EvaluationSample(
                    question_id=question_id,
                    document_id=external_id,
                    document_title=str(row["document_title"]),
                    question=row["question"],
                    reference_answer=(row["ground_truth_answer"] if answerable else "NOT FOUND"),
                    answerable=answerable,
                    question_type=str(row["question_type"]),
                    difficulty=str(row["difficulty"]),
                    supporting_pages=self._pages(row.get("supporting_pages")),
                    supporting_section=self._optional_text(row.get("supporting_section")),
                    evidence_text=self._optional_text(row.get("evidence_text")),
                    expected_citation=self._optional_text(row.get("expected_citation")),
                    evaluation_notes=self._optional_text(row.get("evaluation_notes")),
                    document_ids=[selected],
                )
            )
        return samples

    def _rows(self) -> list[dict[str, Any]]:
        if self.path.suffix.lower() == ".xlsx":
            workbook = load_workbook(self.path, read_only=True, data_only=True)
            try:
                sheet = workbook["Golden Dataset"]
                rows = sheet.iter_rows(values_only=True)
                headers = [str(value).strip() if value is not None else "" for value in next(rows)]
                required = {
                    "question_id",
                    "document_id",
                    "document_title",
                    "question",
                    "ground_truth_answer",
                    "answerable",
                    "question_type",
                    "difficulty",
                    "supporting_pages",
                    "supporting_section",
                    "evidence_text",
                    "expected_citation",
                    "evaluation_notes",
                }
                missing = required.difference(headers)
                if missing:
                    raise EvaluationError(f"Golden dataset worksheet is missing columns: {', '.join(sorted(missing))}.")
                return [
                    dict(zip(headers, values, strict=True))
                    for values in rows
                    if any(value is not None and str(value).strip() for value in values)
                ]
            except KeyError as exc:
                raise EvaluationError("Golden dataset workbook must contain a 'Golden Dataset' worksheet.") from exc
            finally:
                workbook.close()
        if self.path.suffix.lower() == ".jsonl":
            return [json.loads(line) for line in self.path.read_text(encoding="utf-8").splitlines() if line.strip()]
        raise EvaluationError("Golden dataset must be an .xlsx or .jsonl file.")

    @staticmethod
    def _as_bool(value: Any) -> bool:
        if isinstance(value, bool):
            return value
        normalized = str(value).strip().lower()
        if normalized in {"true", "1", "yes"}:
            return True
        if normalized in {"false", "0", "no"}:
            return False
        raise EvaluationError(f"Invalid answerable value in golden dataset: {value!r}.")

    @staticmethod
    def _pages(value: Any) -> list[int]:
        if value is None or not str(value).strip():
            return []
        try:
            return [int(part.strip()) for part in str(value).split(",") if part.strip()]
        except ValueError as exc:
            raise EvaluationError(f"Invalid supporting_pages value in golden dataset: {value!r}.") from exc

    @staticmethod
    def _optional_text(value: Any) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None
