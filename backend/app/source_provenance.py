"""Source verification states and metadata binding for human review records."""

from enum import Enum
from hashlib import sha256
import json
from typing import Any


class SourceVerificationStatus(str, Enum):
    PENDING_REVIEW = "pending_review"
    VERIFIED = "verified"
    REJECTED = "rejected"
    OUTDATED = "outdated"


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
