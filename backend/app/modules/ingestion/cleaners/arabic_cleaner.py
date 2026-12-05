
import re
import unicodedata


def clean_arabic_text(text: str) -> str:
    """Clean whitespace and punctuation in Arabic and English text."""

    if not text:
        return ""

    text = unicodedata.normalize("NFC", text)
    text = text.replace("\u00a0", " ").replace("\u0640", "")
    text = re.sub(r"[\u064B-\u065F\u0670]", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    text = re.sub(r"\s+([،؛:,.!?؟])", r"\1", text)

    return text.strip()
