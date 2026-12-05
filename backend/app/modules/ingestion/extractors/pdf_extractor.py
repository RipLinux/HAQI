import fitz


def extract_pdf(file_path: str, *, include_empty_pages: bool = False) -> list[dict]:
    pages = []

    with fitz.open(file_path) as pdf:
        for page_number, page in enumerate(pdf, start=1):
            text = page.get_text("text", sort=True)

            if text.strip() or include_empty_pages:
                pages.append({
                    "page_number": page_number,
                    "text": text.strip(),
                })

    return pages