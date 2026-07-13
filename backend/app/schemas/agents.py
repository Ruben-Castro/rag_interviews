from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.schemas.rag import SourceResponse


class AgentRequest(BaseModel):
    question: str = Field(max_length=4000)
    document_ids: list[UUID] | None = None
    max_steps: int = Field(default=3, ge=1)

    @field_validator("question")
    @classmethod
    def nonblank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("question cannot be blank")
        return value.strip()


class AgentStep(BaseModel):
    step: int
    tool: str
    input: dict[str, object]
    result_summary: str


class AgentResponse(BaseModel):
    run_id: UUID
    answer: str
    sources: list[SourceResponse]
    steps: list[AgentStep]
    status: str
