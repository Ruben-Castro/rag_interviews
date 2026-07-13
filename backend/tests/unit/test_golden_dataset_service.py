from pathlib import Path
from typing import Any
from uuid import uuid4

from app.domain.enums import DocumentStatus
from app.domain.models import Document
from app.services.golden_dataset_service import GoldenDatasetService


class ReadyDocuments:
    def __init__(self) -> None:
        self.documents = [
            Document(
                id=uuid4(),
                original_filename=f"SYN-AIR-00{number}_report.pdf",
                storage_path=f"documents/{number}.pdf",
                mime_type="application/pdf",
                file_size_bytes=1,
                sha256=str(number),
                status=DocumentStatus.READY,
            )
            for number in range(1, 5)
        ]

    def list(self, *_args: Any) -> tuple[list[Document], int]:
        return self.documents, len(self.documents)


def test_loads_all_xlsx_golden_fields() -> None:
    path = Path(__file__).parents[3] / "data" / "golden_dataset.xlsx"
    samples = GoldenDatasetService(str(path), ReadyDocuments()).load()  # type: ignore[arg-type]

    assert len(samples) == 60
    assert samples[0].question_id == "SYN-AIR-001-Q01"
    assert samples[0].document_id == "SYN-AIR-001"
    assert samples[0].document_title == "Asterion X-47 Boreal Thermal Regulation Incident"
    assert samples[0].answerable is True
    assert samples[0].question_type == "fact_retrieval"
    assert samples[0].difficulty == "easy"
    assert samples[0].supporting_pages == [2]
    assert samples[0].supporting_section == "1. Mission and System Context"
    assert samples[0].evidence_text
    assert samples[0].expected_citation == "SYN-AIR-001, page(s) 2"
    assert samples[12].answerable is False
    assert samples[12].reference_answer == "NOT FOUND"
    assert samples[12].supporting_pages == []
    assert samples[12].evaluation_notes == "Expected behavior: abstain rather than invent a serial number."
