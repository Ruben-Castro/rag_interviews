import re
from uuid import UUID, uuid4

from app.domain.models import Chunk, PageText


class ChunkingService:
    def __init__(self, chunk_size: int = 900, overlap: int = 150) -> None:
        if overlap >= chunk_size:
            raise ValueError("chunk overlap must be smaller than chunk size")
        self.chunk_size, self.overlap = chunk_size, overlap

    @staticmethod
    def _tokens(text: str) -> list[str]:
        return re.findall(r"\S+", text)

    def chunk(self, document_id: UUID, filename: str, pages: list[PageText]) -> list[Chunk]:
        result: list[Chunk] = []
        step = self.chunk_size - self.overlap
        for page in pages:
            tokens = self._tokens(page.text)
            for start in range(0, len(tokens), step):
                selected = tokens[start : start + self.chunk_size]
                if not selected:
                    continue
                index = len(result)
                result.append(
                    Chunk(
                        id=uuid4(),
                        document_id=document_id,
                        chunk_index=index,
                        page_number=page.page_number,
                        text=" ".join(selected),
                        token_count=len(selected),
                        filename=filename,
                        pinecone_vector_id=f"document-{document_id}-chunk-{index}",
                    )
                )
                if start + self.chunk_size >= len(tokens):
                    break
        return result
