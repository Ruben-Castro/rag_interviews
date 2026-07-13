from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID

from app.domain.enums import DocumentStatus


@dataclass(slots=True)
class PageText:
    page_number: int
    text: str


@dataclass(slots=True)
class Chunk:
    id: UUID
    document_id: UUID
    chunk_index: int
    page_number: int | None
    text: str
    token_count: int
    pinecone_vector_id: str
    filename: str


@dataclass(slots=True)
class Document:
    id: UUID
    original_filename: str
    storage_path: str
    mime_type: str
    file_size_bytes: int
    sha256: str
    status: DocumentStatus
    title: str | None = None
    page_count: int | None = None
    chunk_count: int = 0
    error_message: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(slots=True)
class VectorMatch:
    vector_id: str
    score: float
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class RetrievedContext:
    chunk: Chunk
    score: float
    rank: int
