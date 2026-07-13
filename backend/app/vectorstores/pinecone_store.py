# app/vectorstores/pinecone_store.py

from uuid import UUID

from pinecone import Pinecone

from app.vectorstores.base import (
    VectorMatch,
    VectorRecord,
    VectorStore,
)


class PineconeVectorStore(VectorStore):
    def __init__(
        self,
        api_key: str,
        index_host: str,
        namespace: str,
    ) -> None:
        client = Pinecone(api_key=api_key)

        self._index = client.Index(
            host=index_host,
        )
        self._namespace = namespace

    def upsert(
        self,
        records: list[VectorRecord],
    ) -> int:
        if not records:
            return 0

        vectors = [
            {
                "id": record.vector_id,
                "values": record.values,
                "metadata": record.metadata,
            }
            for record in records
        ]

        self._index.upsert(
            vectors=vectors,
            namespace=self._namespace,
        )

        return len(vectors)

    def query(
        self,
        vector: list[float],
        top_k: int,
        filters: dict | None = None,
    ) -> list[VectorMatch]:
        response = self._index.query(
            namespace=self._namespace,
            vector=vector,
            top_k=top_k,
            filter=filters,
            include_metadata=True,
            include_values=False,
        )

        return [
            VectorMatch(
                vector_id=match.id,
                score=float(match.score),
                metadata=dict(match.metadata or {}),
            )
            for match in response.matches
        ]

    def delete_document(
        self,
        document_id: UUID,
    ) -> None:
        self._index.delete(
            namespace=self._namespace,
            filter={
                "document_id": {
                    "$eq": str(document_id),
                }
            },
        )
