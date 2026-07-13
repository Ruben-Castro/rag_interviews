from app.domain.interfaces import EmbeddingProvider


class EmbeddingService:
    def __init__(self, provider: EmbeddingProvider, batch_size: int = 64) -> None:
        self.provider, self.batch_size = provider, batch_size

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), self.batch_size):
            vectors.extend(self.provider.embed(texts[start : start + self.batch_size]))
        if len(vectors) != len(texts):
            raise ValueError("Embedding provider returned an unexpected number of vectors")
        return vectors
