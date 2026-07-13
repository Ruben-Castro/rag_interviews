from fastapi.testclient import TestClient

from app.api.dependencies import get_ingestion_service
from app.core.exceptions import DuplicateDocumentError, InvalidPdfError
from app.main import app


class Validator:
    def ingest(self, data: bytes, filename: str, mime_type: str, title: str | None = None) -> None:
        if not data:
            raise InvalidPdfError("empty")
        if mime_type != "application/pdf":
            raise InvalidPdfError("not pdf")
        raise DuplicateDocumentError("duplicate")


def test_upload_rejects_non_pdf() -> None:
    app.dependency_overrides[get_ingestion_service] = lambda: Validator()
    try:
        assert (
            TestClient(app).post("/api/v1/documents/upload", files={"file": ("x.txt", b"x", "text/plain")}).status_code
            == 400
        )
    finally:
        app.dependency_overrides.clear()


def test_upload_rejects_empty() -> None:
    app.dependency_overrides[get_ingestion_service] = lambda: Validator()
    try:
        assert (
            TestClient(app)
            .post("/api/v1/documents/upload", files={"file": ("x.pdf", b"", "application/pdf")})
            .status_code
            == 400
        )
    finally:
        app.dependency_overrides.clear()


def test_upload_rejects_duplicate() -> None:
    app.dependency_overrides[get_ingestion_service] = lambda: Validator()
    try:
        assert (
            TestClient(app)
            .post("/api/v1/documents/upload", files={"file": ("x.pdf", b"%PDF-x", "application/pdf")})
            .status_code
            == 409
        )
    finally:
        app.dependency_overrides.clear()
