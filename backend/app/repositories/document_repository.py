from datetime import datetime
from typing import Any
from uuid import UUID

from app.domain.enums import DocumentStatus
from app.domain.models import Document


def _document(row: dict[str, Any]) -> Document:
    values = dict(row)
    for key in ("created_at", "updated_at"):
        if isinstance(values.get(key), str):
            values[key] = datetime.fromisoformat(values[key].replace("Z", "+00:00"))
    return Document(
        id=UUID(str(values["id"])),
        original_filename=str(values["original_filename"]),
        storage_path=str(values["storage_path"]),
        mime_type=str(values["mime_type"]),
        file_size_bytes=int(values["file_size_bytes"]),
        sha256=str(values["sha256"]),
        status=DocumentStatus(values["status"]),
        title=values.get("title"),
        page_count=values.get("page_count"),
        chunk_count=int(values.get("chunk_count", 0)),
        error_message=values.get("error_message"),
        created_at=values.get("created_at"),
        updated_at=values.get("updated_at"),
    )


class SupabaseDocumentRepository:
    def __init__(self, client: Any) -> None:
        self.client = client

    def find_by_sha256(self, sha256: str) -> Document | None:
        rows = self.client.table("documents").select("*").eq("sha256", sha256).limit(1).execute().data
        return _document(rows[0]) if rows else None

    def create(self, document: Document) -> Document:
        data = {
            "id": str(document.id),
            "original_filename": document.original_filename,
            "storage_path": document.storage_path,
            "mime_type": document.mime_type,
            "file_size_bytes": document.file_size_bytes,
            "sha256": document.sha256,
            "title": document.title,
            "status": document.status.value,
            "chunk_count": document.chunk_count,
        }
        return _document(self.client.table("documents").insert(data).execute().data[0])

    def get(self, document_id: UUID) -> Document | None:
        rows = self.client.table("documents").select("*").eq("id", str(document_id)).limit(1).execute().data
        return _document(rows[0]) if rows else None

    def list(self, page: int, page_size: int, status: str | None, search: str | None) -> tuple[list[Document], int]:
        query = self.client.table("documents").select("*", count="exact")
        if status:
            query = query.eq("status", status)
        if search:
            query = query.ilike("original_filename", f"%{search}%")
        response = query.order("created_at", desc=True).range((page - 1) * page_size, page * page_size - 1).execute()
        return [_document(row) for row in response.data], response.count or 0

    def update(self, document_id: UUID, **fields: Any) -> Document:
        fields = {key: (value.value if isinstance(value, DocumentStatus) else value) for key, value in fields.items()}
        return _document(self.client.table("documents").update(fields).eq("id", str(document_id)).execute().data[0])

    def delete(self, document_id: UUID) -> None:
        self.client.table("documents").delete().eq("id", str(document_id)).execute()
