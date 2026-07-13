from abc import ABC, abstractmethod
from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class VectorRecord:
    vector_id: str
    values: list[float]
    metadata: dict[str, str | int | float | bool]


@dataclass(frozen=True)
class VectorMatch:
    vector_id: str
    score: float
    metadata: dict


class VectorStore(ABC):
    @abstractmethod
    def upsert(
        self,
        records: list[VectorRecord],
    ) -> int:
        raise NotImplementedError

    @abstractmethod
    def query(
        self,
        vector: list[float],
        top_k: int,
        filters: dict | None = None,
    ) -> list[VectorMatch]:
        raise NotImplementedError

    @abstractmethod
    def delete_document(
        self,
        document_id: UUID,
    ) -> None:
        raise NotImplementedError
