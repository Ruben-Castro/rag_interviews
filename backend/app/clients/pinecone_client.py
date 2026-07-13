from typing import Any
from uuid import UUID

from pinecone import Pinecone
from pinecone.errors.exceptions import NotFoundError

from app.domain.models import VectorMatch


class PineconeStore:
    def __init__(self, api_key: str, index_name: str, index_host: str, namespace: str) -> None:
        client = Pinecone(api_key=api_key)
        self.index = client.Index(host=index_host) if index_host else client.Index(index_name)
        self.namespace = namespace

    def upsert(self, records: list[dict[str, Any]]) -> None:
        if records:
            self.index.upsert(vectors=records, namespace=self.namespace)

    def query(self, vector: list[float], top_k: int, filters: dict[str, Any] | None = None) -> list[VectorMatch]:
        try:
            response = self.index.query(
                vector=vector, top_k=top_k, filter=filters, namespace=self.namespace, include_metadata=True
            )
        except NotFoundError:
            # A namespace is created by Pinecone on its first upsert. Until then,
            # an empty index has no matches rather than being an application error.
            return []
        return [
            VectorMatch(vector_id=item.id, score=float(item.score), metadata=dict(item.metadata or {}))
            for item in response.matches
        ]

    def delete_document(self, document_id: UUID) -> None:
        try:
            self.index.delete(filter={"document_id": {"$eq": str(document_id)}}, namespace=self.namespace)
        except NotFoundError:
            # Cleanup is idempotent when no vectors have been written yet.
            return
