from uuid import uuid4

import fitz

from app.domain.models import PageText
from app.services.chunking_service import ChunkingService
from app.services.pdf_parser import PdfParser


def test_parser_preserves_page_numbers() -> None:
    document = fitz.open()
    for text in ("first page", "second page"):
        page = document.new_page()
        page.insert_text((72, 72), text)
    pages, count = PdfParser().parse(document.tobytes())
    assert count == 2
    assert [page.page_number for page in pages] == [1, 2]


def test_chunker_nonempty_overlap() -> None:
    chunks = ChunkingService(4, 2).chunk(uuid4(), "x.pdf", [PageText(1, "one two three four five six")])
    assert [chunk.text for chunk in chunks] == ["one two three four", "three four five six"]
    assert all(chunk.token_count > 0 for chunk in chunks)
