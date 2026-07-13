import re

import fitz

from app.core.exceptions import InvalidPdfError, NoExtractableTextError
from app.domain.models import PageText


class PdfParser:
    def parse(self, data: bytes) -> tuple[list[PageText], int]:
        try:
            document = fitz.open(stream=data, filetype="pdf")
        except Exception as exc:
            raise InvalidPdfError("The uploaded file is not a readable PDF.") from exc
        pages: list[PageText] = []
        try:
            for index, page in enumerate(document):
                text = re.sub(r"\s+", " ", page.get_text().replace("\x00", " ")).strip()
                if text:
                    pages.append(PageText(page_number=index + 1, text=text))
            page_count = document.page_count
        finally:
            document.close()
        if not pages:
            raise NoExtractableTextError(
                "No extractable text was found. The PDF may be scanned; OCR is not supported in Version 1.0."
            )
        return pages, page_count
