import hashlib
import logging
import re
from pathlib import Path
from typing import Protocol
from uuid import UUID, uuid4

from app.core.exceptions import DocumentNotFoundError, DuplicateDocumentError, InvalidPdfError
from app.domain.enums import DocumentStatus
from app.domain.interfaces import ChunkRepository, DocumentRepository
from app.domain.models import Chunk, Document
from app.services.chunking_service import ChunkingService
from app.services.document_storage_service import DocumentStorageService
from app.services.embedding_service import EmbeddingService
from app.services.pdf_parser import PdfParser
from app.services.vector_store_service import VectorStoreService

logger = logging.getLogger(__name__)


class RagSystemIndexer(Protocol):
    def index_chunks(self, chunks: list[Chunk]) -> None: ...

    def delete_document(self, document_id: UUID) -> None: ...


def sanitize_filename(filename: str) -> str:
    name = Path(filename).name.replace("\x00", "")
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._")[:200] or "document.pdf"


class DocumentIngestionService:
    def __init__(
        self,
        documents: DocumentRepository,
        chunks: ChunkRepository,
        storage: DocumentStorageService,
        parser: PdfParser,
        chunker: ChunkingService,
        embeddings: EmbeddingService,
        vectors: VectorStoreService,
        max_upload_bytes: int,
        system_indexer: RagSystemIndexer | None = None,
    ) -> None:
        self.documents, self.chunks, self.storage = documents, chunks, storage
        self.parser, self.chunker, self.embeddings, self.vectors = parser, chunker, embeddings, vectors
        self.max_upload_bytes = max_upload_bytes
        self.system_indexer = system_indexer

    def _index_chunks(self, chunks: list[Chunk]) -> None:
        if self.system_indexer:
            self.system_indexer.index_chunks(chunks)

    def _delete_system_vectors(self, document_id: UUID) -> None:
        if self.system_indexer:
            self.system_indexer.delete_document(document_id)

    def validate(self, data: bytes, mime_type: str) -> None:
        if not data:
            raise InvalidPdfError("The uploaded PDF is empty.")
        if mime_type != "application/pdf":
            raise InvalidPdfError("Only application/pdf uploads are accepted.")
        if len(data) > self.max_upload_bytes:
            raise InvalidPdfError("The uploaded PDF exceeds the configured size limit.")
        if not data.startswith(b"%PDF-"):
            raise InvalidPdfError("The file does not have a valid PDF signature.")

    def ingest(
        self, data: bytes, filename: str, mime_type: str = "application/pdf", title: str | None = None
    ) -> Document:
        self.validate(data, mime_type)
        filename = sanitize_filename(filename)
        checksum = hashlib.sha256(data).hexdigest()
        if self.documents.find_by_sha256(checksum):
            raise DuplicateDocumentError("A document with the same content already exists.")
        document_id = uuid4()
        path = f"{document_id}/{filename}"
        self.documents.create(
            Document(
                id=document_id,
                original_filename=filename,
                storage_path=path,
                mime_type=mime_type,
                file_size_bytes=len(data),
                sha256=checksum,
                title=title,
                status=DocumentStatus.PROCESSING,
            )
        )
        try:
            self.storage.upload(path, data)
            pages, page_count = self.parser.parse(data)
            chunks = self.chunker.chunk(document_id, filename, pages)
            vectors = self.embeddings.embed([chunk.text for chunk in chunks])
            self.chunks.insert_many(chunks)
            self.vectors.upsert(chunks, vectors)
            self._index_chunks(chunks)
            return self.documents.update(
                document_id,
                status=DocumentStatus.READY,
                page_count=page_count,
                chunk_count=len(chunks),
                error_message=None,
            )
        except Exception:
            logger.exception("Document ingestion failed", extra={"document_id": str(document_id)})
            try:
                self.vectors.delete_document(document_id)
                self._delete_system_vectors(document_id)
            except Exception:
                logger.exception("Partial vector cleanup failed")
            try:
                self.chunks.delete_for_document(document_id)
            except Exception:
                logger.exception("Partial chunk cleanup failed")
            self.documents.update(
                document_id, status=DocumentStatus.FAILED, error_message="Document ingestion failed safely."
            )
            raise

    def reingest(self, document_id: UUID) -> Document:
        document = self.documents.get(document_id)
        if not document:
            raise DocumentNotFoundError("Document not found.")
        data = self.storage.download(document.storage_path)
        self.vectors.delete_document(document_id)
        self._delete_system_vectors(document_id)
        self.chunks.delete_for_document(document_id)
        self.documents.update(document_id, status=DocumentStatus.PROCESSING, chunk_count=0)
        try:
            pages, page_count = self.parser.parse(data)
            chunks = self.chunker.chunk(document_id, document.original_filename, pages)
            vectors = self.embeddings.embed([c.text for c in chunks])
            self.chunks.insert_many(chunks)
            self.vectors.upsert(chunks, vectors)
            self._index_chunks(chunks)
            return self.documents.update(
                document_id,
                status=DocumentStatus.READY,
                page_count=page_count,
                chunk_count=len(chunks),
                error_message=None,
            )
        except Exception:
            logger.exception("Document reingestion failed", extra={"document_id": str(document_id)})
            try:
                self.vectors.delete_document(document_id)
                self._delete_system_vectors(document_id)
            except Exception:
                logger.exception("Partial vector cleanup failed")
            try:
                self.chunks.delete_for_document(document_id)
            except Exception:
                logger.exception("Partial chunk cleanup failed")
            self.documents.update(
                document_id, status=DocumentStatus.FAILED, error_message="Document reingestion failed safely."
            )
            raise

    def delete(self, document_id: UUID) -> None:
        document = self.documents.get(document_id)
        if not document:
            raise DocumentNotFoundError("Document not found.")
        self.documents.update(document_id, status=DocumentStatus.DELETING)
        self.vectors.delete_document(document_id)
        self._delete_system_vectors(document_id)
        self.chunks.delete_for_document(document_id)
        self.storage.delete(document.storage_path)
        self.documents.delete(document_id)
