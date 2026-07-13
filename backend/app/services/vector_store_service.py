from uuid import UUID

from app.domain.interfaces import VectorStore
from app.domain.models import Chunk, VectorMatch


class VectorStoreService:
    def __init__(self, store: VectorStore) -> None:
        self.store = store

    def upsert(self, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        self.store.upsert(
            [
                {
                    "id": chunk.pinecone_vector_id,
                    "values": vector,
                    "metadata": {
                        "document_id": str(chunk.document_id),
                        "chunk_id": str(chunk.id),
                        "chunk_index": chunk.chunk_index,
                        "page_number": chunk.page_number,
                        "filename": chunk.filename,
                    },
                }
                for chunk, vector in zip(chunks, vectors, strict=True)
            ]
        )

    def query(self, vector: list[float], top_k: int, document_ids: list[UUID] | None) -> list[VectorMatch]:
        filters = {"document_id": {"$in": [str(value) for value in document_ids]}} if document_ids else None
        return self.store.query(vector, top_k, filters)

    def delete_document(self, document_id: UUID) -> None:
        self.store.delete_document(document_id)
