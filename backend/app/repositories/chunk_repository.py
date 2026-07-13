from typing import Any
from uuid import UUID

from app.domain.models import Chunk


def _chunk(row: dict[str, Any]) -> Chunk:
    return Chunk(
        id=UUID(row["id"]),
        document_id=UUID(row["document_id"]),
        chunk_index=row["chunk_index"],
        page_number=row.get("page_number"),
        text=row["text"],
        token_count=row["token_count"],
        pinecone_vector_id=row["pinecone_vector_id"],
        filename=row.get("filename", ""),
    )


class SupabaseChunkRepository:
    def __init__(self, client: Any) -> None:
        self.client = client

    def insert_many(self, chunks: list[Chunk]) -> None:
        rows = [
            {
                "id": str(c.id),
                "document_id": str(c.document_id),
                "chunk_index": c.chunk_index,
                "page_number": c.page_number,
                "text": c.text,
                "token_count": c.token_count,
                "pinecone_vector_id": c.pinecone_vector_id,
            }
            for c in chunks
        ]
        if rows:
            self.client.table("document_chunks").insert(rows).execute()

    def get_many(self, chunk_ids: list[UUID]) -> list[Chunk]:
        if not chunk_ids:
            return []
        rows = (
            self.client.table("document_chunks")
            .select("*, documents(original_filename)")
            .in_("id", [str(x) for x in chunk_ids])
            .execute()
            .data
        )
        for row in rows:
            row["filename"] = (row.get("documents") or {}).get("original_filename", "")
        return [_chunk(row) for row in rows]

    def list_for_documents(self, document_ids: list[UUID]) -> list[Chunk]:
        if not document_ids:
            return []
        rows = (
            self.client.table("document_chunks")
            .select("*, documents(original_filename)")
            .in_("document_id", [str(value) for value in document_ids])
            .order("chunk_index")
            .execute()
            .data
        )
        for row in rows:
            row["filename"] = (row.get("documents") or {}).get("original_filename", "")
        return [_chunk(row) for row in rows]

    def delete_for_document(self, document_id: UUID) -> None:
        self.client.table("document_chunks").delete().eq("document_id", str(document_id)).execute()
