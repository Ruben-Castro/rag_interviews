from dataclasses import asdict, dataclass


@dataclass(frozen=True, slots=True)
class RagSystemConfig:
    id: str
    version: str
    label: str
    embedding_model: str
    embedding_dimension: int
    namespace: str
    chunk_size_tokens: int
    chunk_overlap_tokens: int
    retrieval_strategy: str
    rerank: bool

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


COMMON_EMBEDDING_DIMENSIONS = (1536,)
SUPPORTED_EMBEDDING_MODELS = ("text-embedding-3-small", "text-embedding-3-large")


def default_rag_systems() -> list[RagSystemConfig]:
    versions = (
        ("v1", "Dense", "dense", False),
        ("v2", "Hybrid BM25 + Dense", "hybrid", False),
        ("v3", "Hybrid + OpenAI Rerank", "hybrid", True),
    )
    return [
        RagSystemConfig(
            id=f"{version}-large-1536",
            version=version,
            label=f"{version} · {strategy_label} · 1536 dimensions",
            embedding_model="text-embedding-3-large",
            embedding_dimension=1536,
            namespace=f"rag-{version}-large-1536",
            chunk_size_tokens=900,
            chunk_overlap_tokens=150,
            retrieval_strategy=retrieval_strategy,
            rerank=rerank,
        )
        for version, strategy_label, retrieval_strategy, rerank in versions
    ]


def namespace_for_embedding(system: RagSystemConfig, embedding_model: str) -> str:
    model_name = "small" if embedding_model == "text-embedding-3-small" else "large"
    return f"rag-{system.version}-{model_name}-1536"


def get_rag_system(system_id: str) -> RagSystemConfig:
    for system in default_rag_systems():
        if system.id == system_id:
            return system
    raise ValueError(f"Unknown RAG system: {system_id}")
