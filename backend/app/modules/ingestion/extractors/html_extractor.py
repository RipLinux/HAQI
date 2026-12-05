
import re
from pathlib import Path

from bs4 import BeautifulSoup

_TEMPLATE_PLACEHOLDER_RE = re.compile(r"\{\{[^}]+\}\}")
_ZERO_WIDTH_RE = re.compile(r"[\u200b\u200c\u200d\ufeff]")


def _clean_extracted_line(text: str) -> str:
    cleaned = _TEMPLATE_PLACEHOLDER_RE.sub("", text)
    cleaned = _ZERO_WIDTH_RE.sub("", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def extract_html(file_path: str, *, content: str | None = None) -> dict:
    path = Path(file_path)

    html = content
    if html is None:
        html = path.read_text(encoding="utf-8", errors="replace")

    soup = BeautifulSoup(html, "lxml")

    title = (
        _clean_extracted_line(soup.title.get_text(" ", strip=True))
        if soup.title
        else path.stem
    )

    # Remove irrelevant HTML elements and navigation/footer chrome
    for tag in soup(["script", "style", "noscript", "nav", "footer", "header", "aside"]):
        tag.decompose()
    for chrome in soup.select(".region-footer, .site-footer, .breadcrumb, .menu--footer, .menu--main"):
        chrome.decompose()

    # Prefer semantic main or known Egyptian government CMS containers (SharePoint / Drupal)
    container = (
        soup.select_one("#DeltaPlaceHolderMain")
        or soup.select_one(".node__content")
        or soup.find("main")
        or soup.find("article")
        or soup.select_one(".region-content")
        or soup.body
        or soup
    )

    lines: list[str] = []
    seen_lines: set[str] = set()

    for element in container.find_all(["h1", "h2", "h3", "h4", "p", "li", "dd", "td"]):
        text = _clean_extracted_line(element.get_text(" ", strip=True))
        if not text or text in seen_lines:
            continue
        seen_lines.add(text)
        if element.name in ("h1", "h2", "h3", "h4"):
            lines.append(f"\n## {text}\n")
        else:
            lines.append(text)

    joined = "\n".join(lines).strip()

    # Fallback for SharePoint/Drupal pages where main text lives inside <div>/<span> blocks
    raw_lines: list[str] = []
    seen_fallback: set[str] = set()
    for raw_line in container.get_text("\n", strip=True).splitlines():
        cleaned = _clean_extracted_line(raw_line)
        if len(cleaned) < 3 or cleaned in seen_fallback:
            continue
        seen_fallback.add(cleaned)
        raw_lines.append(cleaned)
    fallback_joined = "\n".join(raw_lines).strip()
    if len(joined) < 80 or (len(fallback_joined) > len(joined) * 1.5 and len(fallback_joined) >= 120):
        joined = fallback_joined

    return {
        "title": title,
        "text": joined,
    }
