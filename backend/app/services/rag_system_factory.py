import hashlib
from collections import defaultdict
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5

from app.clients.llm_client import OpenAICompatibleClient
from app.clients.pinecone_client import PineconeStore
from app.core.config import Settings
from app.core.exceptions import EvaluationError
from app.domain.enums import DocumentStatus
from app.domain.interfaces import ChunkRepository, DocumentRepository, QueryRepository
from app.domain.models import Chunk, Document, PageText
from app.services.chunking_service import ChunkingService
from app.services.embedding_service import EmbeddingService
from app.services.rag_service import RagService
from app.services.rag_system_service import (
    SUPPORTED_EMBEDDING_MODELS,
    RagSystemConfig,
    default_rag_systems,
    namespace_for_embedding,
)
from app.services.reranking_service import OpenAIReranker
from app.services.retrieval_service import RetrievalService
from app.services.vector_store_service import VectorStoreService


class VariantChunkRepository:
    def __init__(self, chunks: list[Chunk]) -> None:
        self.chunks = chunks
        self.by_id = {chunk.id: chunk for chunk in chunks}

    def insert_many(self, chunks: list[Chunk]) -> None:
        raise NotImplementedError

    def get_many(self, chunk_ids: list[UUID]) -> list[Chunk]:
        return [self.by_id[chunk_id] for chunk_id in chunk_ids if chunk_id in self.by_id]

    def list_for_documents(self, document_ids: list[UUID]) -> list[Chunk]:
        selected = set(document_ids)
        return [chunk for chunk in self.chunks if chunk.document_id in selected]

    def delete_for_document(self, document_id: UUID) -> None:
        raise NotImplementedError


class SnapshotDocumentRepository:
    def __init__(self, documents: list[Document]) -> None:
        self.documents = documents
        self.by_id = {document.id: document for document in documents}

    def find_by_sha256(self, sha256: str) -> Document | None:
        return next((document for document in self.documents if document.sha256 == sha256), None)

    def create(self, document: Document) -> Document:
        raise NotImplementedError

    def get(self, document_id: UUID) -> Document | None:
        return self.by_id.get(document_id)

    def list(
        self,
        page: int,
        page_size: int,
        status: str | None,
        search: str | None,
    ) -> tuple[list[Document], int]:
        selected = self.documents
        if status:
            selected = [document for document in selected if document.status == DocumentStatus(status)]
        if search:
            term = search.lower()
            selected = [document for document in selected if term in document.original_filename.lower()]
        start = (page - 1) * page_size
        return selected[start : start + page_size], len(selected)

    def update(self, document_id: UUID, **fields: Any) -> Document:
        raise NotImplementedError

    def delete(self, document_id: UUID) -> None:
        raise NotImplementedError


def _merge_overlapping_chunks(chunks: list[Chunk]) -> str:
    merged: list[str] = []
    for chunk in sorted(chunks, key=lambda item: item.chunk_index):
        incoming = chunk.text.split()
        overlap = 0
        for size in range(min(len(merged), len(incoming)), 0, -1):
            if merged[-size:] == incoming[:size]:
                overlap = size
                break
        merged.extend(incoming[overlap:])
    return " ".join(merged)


class RagSystemFactory:
    def __init__(
        self,
        settings: Settings,
        documents: DocumentRepository,
        chunks: ChunkRepository,
        queries: QueryRepository,
    ) -> None:
        self.settings, self.documents, self.chunks, self.queries = settings, documents, chunks, queries
        self._prepared_namespaces: set[str] = set()
        self._embedding_cache: dict[tuple[str, int, str], list[list[float]]] = {}

    def _embed_cached(
        self,
        system: RagSystemConfig,
        embeddings: EmbeddingService,
        chunks: list[Chunk],
        embedding_model: str | None = None,
    ) -> list[list[float]]:
        digest = hashlib.sha256("\n\0\n".join(chunk.text for chunk in chunks).encode()).hexdigest()
        key = (embedding_model or system.embedding_model, system.embedding_dimension, digest)
        if key not in self._embedding_cache:
            self._embedding_cache[key] = embeddings.embed([chunk.text for chunk in chunks])
        return self._embedding_cache[key]

    def _services(
        self,
        system: RagSystemConfig,
        namespace: str | None = None,
        chat_model: str | None = None,
        embedding_model: str | None = None,
    ) -> tuple[OpenAICompatibleClient, EmbeddingService, VectorStoreService]:
        host = self.settings.pinecone_index_hosts.get(system.embedding_dimension)
        if not host and system.embedding_dimension == self.settings.embedding_dimension:
            host = self.settings.pinecone_index_host
        if not host:
            raise EvaluationError(
                f"No Pinecone index host is configured for {system.embedding_dimension}-dimension vectors."
            )
        provider = OpenAICompatibleClient(
            self.settings.openai_api_key,
            self.settings.openai_base_url,
            chat_model or self.settings.chat_model,
            embedding_model or system.embedding_model,
            system.embedding_dimension,
        )
        embeddings = EmbeddingService(provider)
        vectors = VectorStoreService(
            PineconeStore(
                self.settings.pinecone_api_key,
                self.settings.pinecone_index_name,
                host,
                namespace or system.namespace,
            )
        )
        return provider, embeddings, vectors

    def index_chunks(self, chunks: list[Chunk]) -> None:
        if not chunks:
            return
        texts = [chunk.text for chunk in chunks]
        embedded: dict[tuple[str, int], list[list[float]]] = {}
        for system in default_rag_systems():
            for embedding_model in SUPPORTED_EMBEDDING_MODELS:
                namespace = namespace_for_embedding(system, embedding_model)
                _, embeddings, vectors = self._services(system, namespace, embedding_model=embedding_model)
                key = (embedding_model, system.embedding_dimension)
                if key not in embedded:
                    embedded[key] = embeddings.embed(texts)
                vectors.upsert(chunks, embedded[key])

    def delete_document(self, document_id: UUID) -> None:
        for system in default_rag_systems():
            for embedding_model in SUPPORTED_EMBEDDING_MODELS:
                try:
                    _, _, vectors = self._services(
                        system,
                        namespace_for_embedding(system, embedding_model),
                        embedding_model=embedding_model,
                    )
                except EvaluationError:
                    continue
                vectors.delete_document(document_id)

    def _variant_chunks(
        self,
        source_chunks: list[Chunk],
        chunk_size: int,
        chunk_overlap: int,
        key: str,
    ) -> list[Chunk]:
        grouped: defaultdict[tuple[UUID, str, int | None], list[Chunk]] = defaultdict(list)
        for chunk in source_chunks:
            grouped[(chunk.document_id, chunk.filename, chunk.page_number)].append(chunk)
        pages_by_document: defaultdict[tuple[UUID, str], list[PageText]] = defaultdict(list)
        for (document_id, filename, page_number), chunks in grouped.items():
            pages_by_document[(document_id, filename)].append(
                PageText(page_number or 1, _merge_overlapping_chunks(chunks))
            )
        chunker = ChunkingService(chunk_size, chunk_overlap)
        result: list[Chunk] = []
        for (document_id, filename), pages in pages_by_document.items():
            generated = chunker.chunk(document_id, filename, sorted(pages, key=lambda page: page.page_number))
            for chunk in generated:
                identity = f"{key}:{document_id}:{chunk.page_number}:{chunk.chunk_index}:{chunk.text}"
                chunk.id = uuid5(NAMESPACE_URL, identity)
                chunk.pinecone_vector_id = f"{key}-{chunk.id}"
            result.extend(generated)
        return result

    def create(
        self,
        system: RagSystemConfig,
        chat_model: str | None = None,
        embedding_model: str | None = None,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ) -> RagService:
        size = chunk_size or system.chunk_size_tokens
        overlap = system.chunk_overlap_tokens if chunk_overlap is None else chunk_overlap
        custom_chunking = size != system.chunk_size_tokens or overlap != system.chunk_overlap_tokens
        selected_embedding_model = embedding_model or system.embedding_model
        base_namespace = namespace_for_embedding(system, selected_embedding_model)
        namespace = base_namespace if not custom_chunking else f"{base_namespace}-c{size}-o{overlap}"
        provider, embeddings, vectors = self._services(
            system,
            namespace,
            chat_model,
            selected_embedding_model,
        )
        ready, _ = self.documents.list(1, 1000, "ready", None)
        source_chunks = self.chunks.list_for_documents([document.id for document in ready])
        snapshot_documents = SnapshotDocumentRepository(ready)
        chunk_repository: ChunkRepository = VariantChunkRepository(source_chunks)
        active_chunks = source_chunks
        if custom_chunking:
            variant_chunks = self._variant_chunks(source_chunks, size, overlap, namespace)
            chunk_repository = VariantChunkRepository(variant_chunks)
            active_chunks = variant_chunks
        if namespace not in self._prepared_namespaces and active_chunks:
            vectors.upsert(
                active_chunks,
                self._embed_cached(system, embeddings, active_chunks, selected_embedding_model),
            )
            self._prepared_namespaces.add(namespace)
        reranker = OpenAIReranker(provider) if system.rerank else None
        retrieval = RetrievalService(
            snapshot_documents,
            chunk_repository,
            embeddings,
            vectors,
            strategy=system.retrieval_strategy,
            reranker=reranker,
        )
        return RagService(
            retrieval,
            provider,
            self.queries,
            chat_model or self.settings.chat_model,
            selected_embedding_model,
        )
