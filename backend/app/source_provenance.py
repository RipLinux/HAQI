"""Source verification states and metadata binding for human review records."""

from collections.abc import Sequence
from enum import Enum
from hashlib import sha256
import json
import re
from typing import Any


class SourceVerificationStatus(str, Enum):
    PENDING_REVIEW = "pending_review"
    VERIFIED = "verified"
    REJECTED = "rejected"
    OUTDATED = "outdated"


def normalize_extracted_content(pages: Sequence[tuple[int | None, str]]) -> str:
    """Conservatively normalize extracted page texts without altering semantic content.

    Preserves Arabic characters, numerals, fees, dates, punctuation, and reading order;
    normalizes only line endings, NBSP, and redundant horizontal whitespace/blank lines.
    """
    normalized_pages: list[str] = []
    for page_number, text in pages:
        unified = (text or "").replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ")
        lines = [
            re.sub(r"[ \t]+", " ", line).strip()
            for line in unified.split("\n")
        ]
        page_body = "\n".join(line for line in lines if line)
        page_label = "" if page_number is None else str(page_number)
        normalized_pages.append(f"{page_label}\0{page_body}")
    return "\x1e".join(normalized_pages)


def extracted_content_fingerprint(pages: Sequence[tuple[int | None, str]]) -> str:
    """Deterministic SHA-256 over conservatively normalized extracted document text."""
    canonical = normalize_extracted_content(pages)
    return sha256(canonical.encode("utf-8")).hexdigest()


def authority_metadata_fingerprint(authority: dict[str, Any]) -> str:
    fields = (
        "authority_id",
        "name",
        "official_domains",
        "official_portal_url",
        "category",
        "verification_evidence_urls",
        "status",
    )
    values = {}
    for field in fields:
        value = authority.get(field)
        if field in {"official_domains", "verification_evidence_urls"}:
            value = sorted(str(item).strip().lower() for item in (value or []))
        else:
            value = str(value or "").strip()
        values[field] = value
    serialized = json.dumps(values, ensure_ascii=False, sort_keys=True)
    return sha256(serialized.encode("utf-8")).hexdigest()


def source_metadata_fingerprint(document: dict[str, Any]) -> str:
    fields = (
        "doc_code",
        "title",
        "authority",
        "original_url",
        "publication_date",
        "last_updated",
        "service_category",
        "version",
    )
    parts = []
    for field in fields:
        value = document.get(field)
        if field == "title" and not value:
            value = document.get("doc_title")
        parts.append(str(value or "").strip())
    authority_id = document.get("authority_id")
    document_type = document.get("document_type")
    authority_fingerprint = document.get("authority_fingerprint")
    if authority_id:
        parts.append(str(authority_id).strip())
    if document_type and document_type != "unknown":
        parts.append(str(document_type).strip())
    if authority_fingerprint:
        parts.append(str(authority_fingerprint).strip())
    values = "\0".join(parts)
    return sha256(values.encode("utf-8")).hexdigest()
