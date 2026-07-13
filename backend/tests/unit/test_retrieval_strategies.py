from uuid import uuid4

from app.domain.models import Chunk
from app.schemas.evaluations import EvaluationRequest
from app.services.retrieval_service import _bm25


def _chunk(text: str, index: int) -> Chunk:
    return Chunk(
        id=uuid4(),
        document_id=uuid4(),
        chunk_index=index,
        page_number=1,
        text=text,
        token_count=len(text.split()),
        pinecone_vector_id=f"vector-{index}",
        filename="manual.pdf",
    )


def test_bm25_prioritizes_matching_maintenance_terms() -> None:
    relevant = _chunk("hydraulic pump pressure inspection interval", 0)
    unrelated = _chunk("crew seating and cabin lighting", 1)

    ranked = _bm25("hydraulic pressure", [unrelated, relevant])

    assert ranked[0][0] == relevant


def test_evaluation_rejects_overlap_equal_to_chunk_size() -> None:
    try:
        EvaluationRequest(name="invalid", chunk_size_tokens=200, chunk_overlap_tokens=200)
    except ValueError as exc:
        assert "overlap" in str(exc).lower()
    else:
        raise AssertionError("Invalid chunk configuration was accepted")
