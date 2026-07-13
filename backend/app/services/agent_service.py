from uuid import UUID, uuid4

from app.domain.interfaces import ChatProvider, DocumentRepository
from app.prompts.rag_prompts import RAG_SYSTEM_PROMPT, build_rag_prompt
from app.schemas.agents import AgentResponse, AgentStep
from app.schemas.rag import SourceResponse
from app.services.retrieval_service import RetrievalService


class AgentService:
    ALLOWED_TOOLS = frozenset({"list_documents", "get_document_metadata", "retrieve_document_context"})

    def __init__(
        self, documents: DocumentRepository, retrieval: RetrievalService, chat: ChatProvider, hard_max_steps: int
    ) -> None:
        self.documents, self.retrieval, self.chat, self.hard_max_steps = documents, retrieval, chat, hard_max_steps

    def run(self, question: str, document_ids: list[UUID] | None, max_steps: int) -> AgentResponse:
        limit = min(max_steps, self.hard_max_steps)
        steps: list[AgentStep] = []
        if limit > 1 and not document_ids:
            docs, total = self.documents.list(1, 100, "ready", None)
            document_ids = [d.id for d in docs]
            steps.append(
                AgentStep(step=1, tool="list_documents", input={}, result_summary=f"Found {total} ready documents.")
            )
        contexts = self.retrieval.retrieve(question, document_ids, 5) if len(steps) < limit else []
        if len(steps) < limit:
            steps.append(
                AgentStep(
                    step=len(steps) + 1,
                    tool="retrieve_document_context",
                    input={"document_ids": [str(x) for x in document_ids] if document_ids else []},
                    result_summary=f"Retrieved {len(contexts)} relevant chunks.",
                )
            )
        answer = (
            self.chat.complete(RAG_SYSTEM_PROMPT, build_rag_prompt(question, [c.chunk.text for c in contexts]))
            if contexts
            else "The available documents do not contain enough information."
        )
        sources = [
            SourceResponse(
                rank=c.rank,
                document_id=c.chunk.document_id,
                chunk_id=c.chunk.id,
                filename=c.chunk.filename,
                page_number=c.chunk.page_number,
                similarity_score=c.score,
                text_preview=c.chunk.text[:300],
            )
            for c in contexts
        ]
        return AgentResponse(run_id=uuid4(), answer=answer, sources=sources, steps=steps[:limit], status="completed")
