import time
from typing import Any

from openai import BadRequestError, OpenAI

from app.core.exceptions import ChatProviderError, EmbeddingProviderError


class OpenAICompatibleClient:
    def __init__(
        self, api_key: str, base_url: str | None, chat_model: str, embedding_model: str, dimension: int
    ) -> None:
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.chat_model, self.embedding_model, self.dimension = chat_model, embedding_model, dimension

    def embed(self, texts: list[str]) -> list[list[float]]:
        for attempt in range(3):
            try:
                response = self.client.embeddings.create(
                    model=self.embedding_model,
                    input=texts,
                    dimensions=self.dimension,
                )
                vectors = [item.embedding for item in sorted(response.data, key=lambda item: item.index)]
                if any(len(vector) != self.dimension for vector in vectors):
                    raise EmbeddingProviderError(f"Embedding dimension mismatch; expected {self.dimension}.")
                return vectors
            except EmbeddingProviderError:
                raise
            except BadRequestError as exc:
                raise EmbeddingProviderError(
                    "The configured embedding model or dimension is not accepted by the provider."
                ) from exc
            except Exception as exc:
                if attempt == 2:
                    raise EmbeddingProviderError("The embedding provider is temporarily unavailable.") from exc
                time.sleep(0.25 * (2**attempt))
        raise EmbeddingProviderError("The embedding provider is unavailable.")

    def complete(self, system: str, user: str) -> str:
        try:
            response: Any = self.client.chat.completions.create(
                model=self.chat_model,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            )
            return response.choices[0].message.content or ""
        except BadRequestError as exc:
            raise ChatProviderError(
                "The configured chat model or request parameters are not accepted by the provider."
            ) from exc
