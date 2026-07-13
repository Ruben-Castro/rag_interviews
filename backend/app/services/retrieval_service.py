import math
import re
from collections import Counter
from typing import Protocol
from uuid import UUID

from app.core.exceptions import DocumentNotFoundError, DocumentNotReadyError
from app.domain.enums import DocumentStatus
from app.domain.interfaces import ChunkRepository, DocumentRepository
from app.domain.models import Chunk, RetrievedContext
from app.services.embedding_service import EmbeddingService
from app.services.vector_store_service import VectorStoreService


class ContextReranker(Protocol):
    def rerank(self, question: str, contexts: list[RetrievedContext], top_k: int) -> list[RetrievedContext]: ...


def _terms(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _bm25(question: str, chunks: list[Chunk]) -> list[tuple[Chunk, float]]:
    if not chunks:
        return []
    documents = [_terms(chunk.text) for chunk in chunks]
    query_terms = set(_terms(question))
    average_length = sum(map(len, documents)) / len(documents) or 1
    frequencies = Counter(term for document in documents for term in set(document))
    scored: list[tuple[Chunk, float]] = []
    for chunk, document in zip(chunks, documents, strict=True):
        counts = Counter(document)
        score = 0.0
        for term in query_terms:
            frequency = counts[term]
            if not frequency:
                continue
            inverse_document_frequency = math.log(
                1 + (len(documents) - frequencies[term] + 0.5) / (frequencies[term] + 0.5)
            )
            denominator = frequency + 1.5 * (1 - 0.75 + 0.75 * len(document) / average_length)
            score += inverse_document_frequency * frequency * 2.5 / denominator
        if score > 0:
            scored.append((chunk, score))
    return sorted(scored, key=lambda item: item[1], reverse=True)


class RetrievalService:
    def __init__(
        self,
        documents: DocumentRepository,
        chunks: ChunkRepository,
        embeddings: EmbeddingService,
        vectors: VectorStoreService,
        strategy: str = "dense",
        reranker: ContextReranker | None = None,
    ) -> None:
        self.documents, self.chunks, self.embeddings, self.vectors = documents, chunks, embeddings, vectors
        self.strategy, self.reranker = strategy, reranker

    def retrieve(self, question: str, document_ids: list[UUID] | None, top_k: int) -> list[RetrievedContext]:
        for document_id in document_ids or []:
            document = self.documents.get(document_id)
            if not document:
                raise DocumentNotFoundError(f"Document {document_id} was not found.")
            if document.status != DocumentStatus.READY:
                raise DocumentNotReadyError(f"Document {document_id} is not ready.")
        candidate_count = top_k * (4 if self.strategy == "hybrid" else 1)
        vector = self.embeddings.embed([question])[0]
        matches = self.vectors.query(vector, candidate_count, document_ids)
        ids = [UUID(str(match.metadata["chunk_id"])) for match in matches if match.metadata.get("chunk_id")]
        by_id = {chunk.id: chunk for chunk in self.chunks.get_many(ids)}
        dense = [
            RetrievedContext(chunk=by_id[chunk_id], score=match.score, rank=rank)
            for rank, match in enumerate(matches, 1)
            if (chunk_id := UUID(str(match.metadata["chunk_id"]))) in by_id
        ]
        if self.strategy != "hybrid":
            return dense[:top_k]
        if document_ids:
            candidate_chunks = self.chunks.list_for_documents(document_ids)
        else:
            ready, _ = self.documents.list(1, 1000, "ready", None)
            candidate_chunks = self.chunks.list_for_documents([document.id for document in ready])
        lexical = _bm25(question, candidate_chunks)[:candidate_count]
        fused: dict[UUID, float] = {}
        chunks_by_id = {context.chunk.id: context.chunk for context in dense}
        for rank, context in enumerate(dense, 1):
            fused[context.chunk.id] = fused.get(context.chunk.id, 0) + 1 / (60 + rank)
        for rank, (chunk, _) in enumerate(lexical, 1):
            chunks_by_id[chunk.id] = chunk
            fused[chunk.id] = fused.get(chunk.id, 0) + 1 / (60 + rank)
        contexts = [
            RetrievedContext(chunk=chunks_by_id[chunk_id], score=score, rank=rank)
            for rank, (chunk_id, score) in enumerate(sorted(fused.items(), key=lambda item: item[1], reverse=True), 1)
        ]
        if self.reranker:
            return self.reranker.rerank(question, contexts, top_k)
        return contexts[:top_k]
