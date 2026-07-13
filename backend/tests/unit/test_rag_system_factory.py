from unittest.mock import Mock
from uuid import uuid4

from app.domain.models import Chunk
from app.services.rag_system_factory import RagSystemFactory
from app.services.rag_system_service import default_rag_systems


def test_1536_embedding_dimension_has_all_three_rag_versions() -> None:
    systems = default_rag_systems()

    assert len(systems) == 3
    assert {system.version for system in systems} == {"v1", "v2", "v3"}
    assert {system.embedding_dimension for system in systems} == {1536}


def test_index_chunks_embeds_every_default_system() -> None:
    factory = object.__new__(RagSystemFactory)
    embeddings = [Mock() for _ in range(6)]
    vectors = [Mock() for _ in range(6)]
    for embedding in embeddings:
        embedding.embed.return_value = [[0.1]]
    factory._services = Mock(  # type: ignore[method-assign]
        side_effect=[(Mock(), embedding, vector) for embedding, vector in zip(embeddings, vectors, strict=True)]
    )
    chunk = Chunk(
        id=uuid4(),
        document_id=uuid4(),
        chunk_index=0,
        page_number=1,
        text="maintenance context",
        token_count=2,
        pinecone_vector_id="vector-1",
        filename="manual.pdf",
    )

    factory.index_chunks([chunk])

    assert factory._services.call_count == 6
    assert sum(embedding.embed.call_count for embedding in embeddings) == 2
    for vector in vectors:
        vector.upsert.assert_called_once_with([chunk], [[0.1]])
