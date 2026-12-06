import re

import pymupdf as fitz

_ARABIC_RE = re.compile(r"[\u0600-\u06FF]")


def extract_pdf(file_path: str, *, include_empty_pages: bool = False) -> list[dict]:
    """Extract PDF pages preserving logical RTL reading order for Arabic documents."""
    pages = []

    with fitz.open(file_path) as pdf:
        for page_number, page in enumerate(pdf, start=1):
            logical_text = page.get_text("text", sort=False)
            # PyMuPDF sort=True sorts spans left-to-right, which reverses Arabic RTL word order.
            # Use logical stream order (sort=False) for Arabic pages, and sort=True for LTR-only pages.
            text = (
                logical_text
                if _ARABIC_RE.search(logical_text)
                else page.get_text("text", sort=True)
            )

            if text.strip() or include_empty_pages:
                pages.append({
                    "page_number": page_number,
                    "text": text.strip(),
                })

    return pages