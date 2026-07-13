from functools import lru_cache
from typing import Any, cast

from app.clients.llm_client import OpenAICompatibleClient
from app.clients.pinecone_client import PineconeStore
from app.clients.supabase_client import create_supabase_client
from app.core.config import Settings, get_settings
from app.core.exceptions import ProviderNotConfiguredError
from app.repositories.chunk_repository import SupabaseChunkRepository
from app.repositories.document_repository import SupabaseDocumentRepository
from app.repositories.evaluation_repository import SupabaseEvaluationRepository
from app.repositories.query_repository import SupabaseQueryRepository
from app.services.agent_service import AgentService
from app.services.chunking_service import ChunkingService
from app.services.document_ingestion_service import DocumentIngestionService
from app.services.document_storage_service import DocumentStorageService, SupabaseObjectStorage
from app.services.embedding_service import EmbeddingService
from app.services.evaluation_service import CurrentRagasEvaluator, EvaluationService
from app.services.golden_dataset_service import GoldenDatasetService
from app.services.pdf_parser import PdfParser
from app.services.rag_service import RagService
from app.services.rag_system_factory import RagSystemFactory
from app.services.retrieval_service import RetrievalService
from app.services.vector_store_service import VectorStoreService


@lru_cache
def get_container() -> dict[str, Any]:
    s = get_settings()
    if not all((s.supabase_url, s.supabase_service_role_key, s.pinecone_api_key, s.openai_api_key)):
        raise ProviderNotConfiguredError(
            "Supabase, Pinecone, and OpenAI-compatible provider settings are required for this operation."
        )
    supabase = create_supabase_client(s.supabase_url, s.supabase_service_role_key)
    documents, chunks = SupabaseDocumentRepository(supabase), SupabaseChunkRepository(supabase)
    llm = OpenAICompatibleClient(
        s.openai_api_key, s.openai_base_url, s.chat_model, s.embedding_model, s.embedding_dimension
    )
    embeddings = EmbeddingService(llm)
    vectors = VectorStoreService(
        PineconeStore(
            s.pinecone_api_key,
            s.pinecone_index_name,
            s.pinecone_index_hosts.get(s.embedding_dimension) or s.pinecone_index_host,
            s.pinecone_namespace,
        )
    )
    retrieval = RetrievalService(documents, chunks, embeddings, vectors)
    queries = SupabaseQueryRepository(supabase)
    system_factory = RagSystemFactory(s, documents, chunks, queries)
    rag = RagService(retrieval, llm, queries, s.chat_model, s.embedding_model)
    ingestion = DocumentIngestionService(
        documents,
        chunks,
        DocumentStorageService(SupabaseObjectStorage(supabase, s.supabase_document_bucket)),
        PdfParser(),
        ChunkingService(s.chunk_size_tokens, s.chunk_overlap_tokens),
        embeddings,
        vectors,
        s.max_upload_size_mb * 1024 * 1024,
        system_factory,
    )
    evaluations = SupabaseEvaluationRepository(supabase)
    return {
        "documents": documents,
        "ingestion": ingestion,
        "rag": rag,
        "agent": AgentService(documents, retrieval, llm, s.agent_max_steps),
        "evaluations": EvaluationService(
            rag,
            CurrentRagasEvaluator(
                api_key=s.openai_api_key,
                base_url=s.openai_base_url,
                evaluator_model=s.ragas_evaluator_model or "gpt-4o-mini",
                embedding_model=s.ragas_embedding_model or s.embedding_model,
                embedding_dimension=s.embedding_dimension,
                max_workers=s.evaluation_max_workers,
                batch_size=s.evaluation_ragas_batch_size,
            ),
            evaluations,
            GoldenDatasetService(s.golden_dataset_path, documents),
            system_factory,
            s.evaluation_max_workers,
            s.evaluation_chat_models,
        ),
        "evaluation_repository": evaluations,
    }


def get_document_repository() -> Any:
    return get_container()["documents"]


def get_ingestion_service() -> DocumentIngestionService:
    return cast(DocumentIngestionService, get_container()["ingestion"])


def get_rag_service() -> RagService:
    return cast(RagService, get_container()["rag"])


def get_agent_service() -> AgentService:
    return cast(AgentService, get_container()["agent"])


def get_evaluation_service() -> EvaluationService:
    return cast(EvaluationService, get_container()["evaluations"])


def get_evaluation_repository() -> Any:
    return get_container()["evaluation_repository"]


def settings_dependency() -> Settings:
    return get_settings()
