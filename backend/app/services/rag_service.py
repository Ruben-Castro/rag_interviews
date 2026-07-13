import re
from time import perf_counter
from uuid import UUID

from app.domain.interfaces import ChatProvider, QueryRepository
from app.prompts.rag_prompts import RAG_SYSTEM_PROMPT, build_rag_prompt
from app.schemas.rag import RagResponse, SourceResponse
from app.services.retrieval_service import RetrievalService


class RagService:
    def __init__(
        self,
        retrieval: RetrievalService,
        chat: ChatProvider,
        queries: QueryRepository,
        chat_model: str,
        embedding_model: str,
    ) -> None:
        self.retrieval, self.chat, self.queries = retrieval, chat, queries
        self.chat_model, self.embedding_model = chat_model, embedding_model

    def answer(
        self,
        question: str,
        document_ids: list[UUID] | None,
        top_k: int,
        persist_query: bool = True,
    ) -> RagResponse:
        started = perf_counter()
        contexts = self.retrieval.retrieve(question, document_ids, top_k)
        answer = (
            self.chat.complete(RAG_SYSTEM_PROMPT, build_rag_prompt(question, [c.chunk.text for c in contexts]))
            if contexts
            else "NOT FOUND"
        )
        latency = round((perf_counter() - started) * 1000)
        cited_ranks = {int(value) for value in re.findall(r"\[(\d+)\]", answer)}
        query_id = (
            self.queries.store(
                question=question,
                answer=answer,
                document_ids=[str(x) for x in document_ids] if document_ids else None,
                top_k=top_k,
                chat_model=self.chat_model,
                embedding_model=self.embedding_model,
                latency_ms=latency,
                sources=[{"chunk_id": str(c.chunk.id), "rank": c.rank, "similarity_score": c.score} for c in contexts],
            )
            if persist_query
            else UUID(int=0)
        )
        sources = [
            SourceResponse(
                rank=c.rank,
                document_id=c.chunk.document_id,
                chunk_id=c.chunk.id,
                filename=c.chunk.filename,
                page_number=c.chunk.page_number,
                similarity_score=c.score,
                text_preview=c.chunk.text,
                used_for_answer=c.rank in cited_ranks,
            )
            for c in contexts
        ]
        return RagResponse(query_id=query_id, answer=answer, sources=sources, model=self.chat_model, latency_ms=latency)
