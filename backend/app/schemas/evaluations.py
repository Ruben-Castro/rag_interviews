from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from app.services.rag_system_service import SUPPORTED_EMBEDDING_MODELS, default_rag_systems


class EvaluationSample(BaseModel):
    question_id: str = Field(min_length=1)
    document_id: str = Field(min_length=1)
    document_title: str = Field(min_length=1)
    question: str = Field(min_length=1)
    reference_answer: str | None = None
    answerable: bool
    question_type: str = Field(min_length=1)
    difficulty: str = Field(min_length=1)
    supporting_pages: list[int] = Field(default_factory=list)
    supporting_section: str | None = None
    evidence_text: str | None = None
    expected_citation: str | None = None
    evaluation_notes: str | None = None
    document_ids: list[UUID] | None = None


class EvaluationRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    top_k: int = Field(default=5, ge=1)
    rag_system_ids: list[str] = Field(
        default_factory=lambda: [system.id for system in default_rag_systems()], min_length=1
    )
    embedding_model: str = "text-embedding-3-large"
    chat_models: list[str] = Field(default_factory=lambda: ["gpt-4o-mini"], min_length=1)
    chunk_size_tokens: int = Field(default=900, ge=100, le=4000)
    chunk_overlap_tokens: int = Field(default=150, ge=0, le=2000)

    @model_validator(mode="after")
    def validate_chunking(self) -> "EvaluationRequest":
        if self.chunk_overlap_tokens >= self.chunk_size_tokens:
            raise ValueError("Chunk overlap must be smaller than chunk size.")
        if self.embedding_model not in SUPPORTED_EMBEDDING_MODELS:
            raise ValueError("Select a supported embedding model.")
        return self


class EvaluationRunResponse(BaseModel):
    id: UUID
    name: str
    status: str
    sample_count: int
    configuration: dict[str, Any]
    aggregate_metrics: dict[str, float | None] | None = None
    error_message: str | None = None
    results: list[dict[str, Any]] = []
