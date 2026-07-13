from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class RagQueryRequest(BaseModel):
    question: str = Field(max_length=4000)
    document_ids: list[UUID] | None = None
    top_k: int = Field(default=5, ge=1)

    @field_validator("question")
    @classmethod
    def nonblank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("question cannot be blank")
        return value.strip()


class SourceResponse(BaseModel):
    rank: int
    document_id: UUID
    chunk_id: UUID
    filename: str
    page_number: int | None
    similarity_score: float
    text_preview: str
    used_for_answer: bool = False


class RagResponse(BaseModel):
    query_id: UUID
    answer: str
    sources: list[SourceResponse]
    model: str
    latency_ms: int
