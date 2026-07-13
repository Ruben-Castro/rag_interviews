from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "RAG Document Assistant"
    app_env: str = "development"
    app_version: str = "1.0.0"
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"
    cors_origins: list[str] = ["http://localhost:5173"]
    supabase_url: str = ""
    supabase_service_role_key: str = ""
    supabase_document_bucket: str = "documents"
    pinecone_api_key: str = ""
    pinecone_index_name: str = ""
    pinecone_index_host: str = ""
    pinecone_index_hosts: dict[int, str] = Field(default_factory=dict)
    pinecone_namespace: str = "rag-v1"
    pinecone_metric: str = "cosine"
    openai_api_key: str = ""
    openai_base_url: str | None = None
    chat_model: str = ""
    embedding_model: str = ""
    embedding_dimension: int = Field(default=1536, gt=0)
    chunk_size_tokens: int = Field(default=900, gt=0)
    chunk_overlap_tokens: int = Field(default=150, ge=0)
    default_top_k: int = Field(default=5, gt=0)
    max_top_k: int = Field(default=20, gt=0)
    max_upload_size_mb: int = Field(default=25, gt=0)
    agent_max_steps: int = Field(default=3, ge=1, le=10)
    ragas_evaluator_model: str = ""
    ragas_embedding_model: str = ""
    golden_dataset_path: str = "/app/data/golden_dataset.xlsx"
    evaluation_worker_poll_seconds: float = Field(default=2.0, gt=0)
    evaluation_cancel_poll_seconds: float = Field(default=0.5, gt=0)
    evaluation_chat_models: list[str] = ["gpt-4o-mini", "gpt-4.1-nano"]
    evaluation_max_workers: int = Field(default=6, ge=1, le=32)
    evaluation_ragas_batch_size: int = Field(default=12, ge=1, le=100)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_origins(cls, value: object) -> object:
        if isinstance(value, str) and not value.lstrip().startswith("["):
            return [part.strip() for part in value.split(",") if part.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
