"""Official Government Web Search orchestrator restricted to registered authorities."""

from __future__ import annotations

import hashlib
import logging
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from app.database import DatabaseManager
from app.modules.ingestion.ingestor import ingest_registered_source
from app.modules.ingestion.secure_fetcher import SourceFetchError
from app.modules.retrieval.embeddings.base import EmbeddingProvider
from app.modules.search.providers import (
    ExternalSearchApiProvider,
    IndexedDocumentsSearchProvider,
    OfficialSearchResult,
    OfficialSitemapSearchProvider,
    OfficialWebSearchProvider,
    sanitize_search_query,
)
from app.services.authority_routing import (
    INTENT_ROUTING_RULES,
    authority_matches_intent,
)
from app.source_provenance import SourceVerificationStatus
from app.source_registry import validate_official_url

logger = logging.getLogger(__name__)

PROVISIONAL_AI_REVIEW_DISCLAIMER = (
    "PROVISIONAL AI-ASSISTED APPROVAL FOR HAQI MVP ACCEPTANCE TESTING ONLY. "
    "NOT A FINAL HUMAN OR INSTITUTIONAL VERIFICATION. "
    "SUBJECT TO USER REVIEW AND MODIFICATION."
)

_LOGIN_WALL_MARKERS = (
    "keycloak",
    "openid-connect",
    "oauth2/callback",
    "تسجيل الدخول إلى",
    "sign in to your account",
)

_INTENT_AUTHORITY_HINTS: dict[str, tuple[str, ...]] = {
    "takaful_karama": ("moss", "social_solidarity", "التضامن"),
    "social_solidarity": ("moss", "التضامن"),
    "passport_application": ("moi", "passports", "الداخلية", "الجوازات"),
    "national_id_application": ("moi", "cso", "الداخلية", "الأحوال"),
    "civil_status": ("moi", "cso", "الداخلية", "الأحوال"),
    "notary_services": ("khadamatmisr", "moj", "الشهر العقاري", "خدمات مصر", "العدل"),
    "social_insurance": ("nosi", "التأمين الاجتماعي", "التأمينات", "المعاش"),
}


@dataclass
class OfficialSearchOutcome:
    """Transparency and ingestion metadata for an official-government web search run."""

    search_performed: bool = False
    authorities_searched: list[str] = field(default_factory=list)
    domains_searched: list[str] = field(default_factory=list)
    providers_used: list[str] = field(default_factory=list)
    candidate_urls_count: int = 0
    ingested_doc_codes: list[str] = field(default_factory=list)
    skipped_reasons: list[str] = field(default_factory=list)
    searched_at: str | None = None

    def to_public_dict(self) -> dict[str, Any]:
        """Return safe, citizen-facing transparency metadata (no keys/secrets/internal logs)."""
        return {
            "search_performed": self.search_performed,
            "authorities_searched": list(self.authorities_searched),
            "domains_searched": list(self.domains_searched),
            "candidate_urls_count": self.candidate_urls_count,
            "ingested_doc_codes": list(self.ingested_doc_codes),
            "searched_at": self.searched_at,
        }


class OfficialGovernmentSearchService:
    """Discovers, securely fetches, validates, and provisionally reviews official pages.

    Security & Evidence Guarantees:
    - Uses ONLY active authorities and approved domains from HAQI's authority registry.
    - Never treats search snippets or URLs as evidence; every candidate must be fetched
      through HAQI's SSRF-protected, HTTPS-only `ingest_registered_source` pipeline.
    - Enforces per-request fetch budgets, bounded result counts, TTL caching, and rate limits.
    - Never auto-approves login walls, deceptive domains, or empty/low-text pages.
    """

    def __init__(
        self,
        database: DatabaseManager,
        providers: list[OfficialWebSearchProvider] | None = None,
        *,
        max_results: int = 5,
        max_fetches_per_request: int = 3,
        cache_ttl_seconds: int = 300,
        min_interval_seconds: float = 1.0,
        min_arabic_chars_for_approval: int = 120,
    ) -> None:
        self._database = database
        self._providers = providers or [
            IndexedDocumentsSearchProvider(database),
            OfficialSitemapSearchProvider(cache_ttl_seconds=cache_ttl_seconds),
        ]
        self._max_results = max(1, min(max_results, 10))
        self._max_fetches = max(1, min(max_fetches_per_request, 5))
        self._cache_ttl_seconds = max(30, cache_ttl_seconds)
        self._min_interval_seconds = max(0.0, min_interval_seconds)
        self._min_arabic_chars = max(40, min_arabic_chars_for_approval)
        self._query_cache: dict[str, tuple[float, OfficialSearchOutcome]] = {}
        self._last_authority_fetch: dict[str, float] = {}

    @classmethod
    def from_settings(
        cls,
        database: DatabaseManager,
        settings: Any,
    ) -> "OfficialGovernmentSearchService":
        provider_mode = getattr(settings, "official_web_search_provider", "sitemap")
        cache_ttl = int(getattr(settings, "official_web_search_cache_ttl_seconds", 300))
        providers: list[OfficialWebSearchProvider] = [
            IndexedDocumentsSearchProvider(database),
        ]
        if provider_mode in {"sitemap", "hybrid"}:
            providers.append(OfficialSitemapSearchProvider(cache_ttl_seconds=cache_ttl))
        if provider_mode in {"api", "hybrid"}:
            ext = ExternalSearchApiProvider(
                api_url=getattr(settings, "official_web_search_api_url", None),
                api_key=getattr(settings, "official_web_search_api_key", None),
            )
            if ext.is_configured():
                providers.append(ext)
        return cls(
            database=database,
            providers=providers,
            max_results=int(getattr(settings, "official_web_search_max_results", 5)),
            max_fetches_per_request=int(getattr(settings, "official_web_search_max_fetches", 3)),
            cache_ttl_seconds=cache_ttl,
        )

    def resolve_target_authorities(
        self,
        *,
        query_terms: str,
        extracted_intent: str | None = None,
    ) -> list[dict[str, Any]]:
        """Select active registered authorities relevant to the user's intent/query."""
        active_authorities = [
            auth
            for auth in self._database.list_authorities()
            if auth.get("status") == "active" and auth.get("official_domains")
        ]
        if not active_authorities:
            return []

        intent_key = (extracted_intent or "").strip().lower()
        if intent_key in INTENT_ROUTING_RULES:
            # Strict authority routing: search ONLY registered authorities that own this intent.
            return [
                auth
                for auth in active_authorities
                if authority_matches_intent(auth, intent_key)
            ][:2]

        hints = _INTENT_AUTHORITY_HINTS.get(intent_key, ())
        sanitized_tokens = [
            t for t in sanitize_search_query(query_terms).lower().split() if len(t) >= 2
        ]

        scored: list[tuple[int, dict[str, Any]]] = []
        for auth in active_authorities:
            haystack = " ".join(
                [
                    str(auth.get("authority_id") or ""),
                    str(auth.get("name") or ""),
                    str(auth.get("category") or ""),
                    " ".join(auth.get("official_domains") or []),
                ]
            ).lower()
            score = 0
            for hint in hints:
                if hint.lower() in haystack:
                    score += 3
            for token in sanitized_tokens:
                if token in haystack:
                    score += 1
            if score > 0:
                scored.append((score, auth))

        if scored:
            scored.sort(key=lambda item: item[0], reverse=True)
            return [auth for _, auth in scored[:2]]

        # Fallback: search up to 2 active registered authorities without hardcoding any directory
        return active_authorities[:2]

    def search_and_ingest(
        self,
        *,
        question: str,
        extracted_intent: str | None = None,
        embedding_provider: EmbeddingProvider | None = None,
        allow_provisional_review: bool = True,
    ) -> OfficialSearchOutcome:
        """Execute bounded official-domain discovery, secure fetch, and provisional review."""
        sanitized = sanitize_search_query(question)
        if not sanitized:
            return OfficialSearchOutcome()

        cache_key = f"{(extracted_intent or '').lower()}::{sanitized.lower()}"
        now_mono = time.monotonic()
        cached = self._query_cache.get(cache_key)
        if cached and (now_mono - cached[0]) < self._cache_ttl_seconds:
            return cached[1]

        authorities = self.resolve_target_authorities(
            query_terms=sanitized,
            extracted_intent=extracted_intent,
        )
        if not authorities:
            return OfficialSearchOutcome()

        outcome = OfficialSearchOutcome(
            search_performed=True,
            authorities_searched=[str(a["name"]) for a in authorities],
            domains_searched=sorted(
                {domain for a in authorities for domain in (a.get("official_domains") or [])}
            ),
            searched_at=datetime.now(timezone.utc).isoformat(),
        )

        candidates: list[tuple[dict[str, Any], OfficialSearchResult]] = []
        seen_urls: set[str] = set()
        for auth in authorities:
            authority_id = str(auth["authority_id"])
            authority_name = str(auth["name"])
            allowed_domains = list(auth.get("official_domains") or [])

            last_ts = self._last_authority_fetch.get(authority_id, 0.0)
            if self._min_interval_seconds > 0 and (time.monotonic() - last_ts) < self._min_interval_seconds:
                outcome.skipped_reasons.append(f"rate_limited:{authority_id}")
                continue
            self._last_authority_fetch[authority_id] = time.monotonic()

            for provider in self._providers:
                if not provider.is_configured():
                    continue
                if provider.provider_id not in outcome.providers_used:
                    outcome.providers_used.append(provider.provider_id)
                try:
                    hits = provider.search(
                        query_terms=sanitized,
                        allowed_domains=allowed_domains,
                        authority_id=authority_id,
                        authority_name=authority_name,
                        max_results=self._max_results,
                    )
                except Exception as exc:
                    logger.warning(
                        "Official search provider %s failed: %s",
                        provider.provider_id,
                        type(exc).__name__,
                    )
                    continue
                for hit in hits:
                    if hit.url in seen_urls:
                        continue
                    try:
                        validate_official_url(hit.url, allowed_domains)
                    except ValueError:
                        outcome.skipped_reasons.append("rejected_unapproved_domain")
                        continue
                    seen_urls.add(hit.url)
                    candidates.append((auth, hit))
                    if len(candidates) >= self._max_results:
                        break
                if len(candidates) >= self._max_results:
                    break

        outcome.candidate_urls_count = len(candidates)

        # Fetch and ingest up to max_fetches_per_request candidates
        existing_by_url = {
            str(doc.get("original_url") or ""): doc
            for doc in self._database.list_documents()
        }
        fetches_used = 0
        for auth, hit in candidates:
            if fetches_used >= self._max_fetches:
                break
            fetches_used += 1
            existing_doc = existing_by_url.get(hit.url)
            if existing_doc is not None:
                doc_code = str(existing_doc["doc_code"])
                if existing_doc.get("verification_status") == SourceVerificationStatus.VERIFIED.value:
                    outcome.ingested_doc_codes.append(doc_code)
                    continue
            else:
                url_hash = hashlib.sha256(hit.url.encode("utf-8")).hexdigest()[:10].upper()
                doc_code = f"WEB-{str(auth['authority_id']).upper()[:10]}-{url_hash}"
                try:
                    self._database.create_document(
                        {
                            "doc_code": doc_code,
                            "authority_id": auth["authority_id"],
                            "title": hit.title[:255],
                            "authority": auth["name"],
                            "original_url": hit.url,
                            "document_type": "unknown",
                            "service_category": str(auth.get("category") or "government_service"),
                            "status": "active",
                        }
                    )
                except Exception as exc:
                    outcome.skipped_reasons.append(f"register_failed:{type(exc).__name__}")
                    continue

            try:
                ingestion = ingest_registered_source(
                    self._database,
                    doc_code,
                    embedding_provider=embedding_provider,
                )
            except (SourceFetchError, ValueError) as exc:
                outcome.skipped_reasons.append(f"fetch_or_extract_failed:{type(exc).__name__}")
                continue

            if not self._passes_preliminary_quality_review(ingestion, doc_code):
                outcome.skipped_reasons.append(f"quality_review_failed:{doc_code}")
                continue

            if allow_provisional_review:
                try:
                    self._database.record_source_review(
                        doc_code=doc_code,
                        verification_status=SourceVerificationStatus.VERIFIED,
                        reviewer_id="provisional-ai-web-search-reviewer",
                        review_evidence_url=hit.url,
                        review_notes=(
                            f"{PROVISIONAL_AI_REVIEW_DISCLAIMER} "
                            f"Discovered via {hit.provider_id}, fetched over HTTPS from "
                            f"approved domain, sha256={ingestion.extracted_content_sha256}."
                        ),
                        expected_content_sha256=ingestion.extracted_content_sha256,
                    )
                    outcome.ingested_doc_codes.append(doc_code)
                except Exception as exc:
                    outcome.skipped_reasons.append(f"review_failed:{type(exc).__name__}")

        self._query_cache[cache_key] = (now_mono, outcome)
        return outcome

    def _passes_preliminary_quality_review(self, ingestion: Any, doc_code: str) -> bool:
        """Reject login walls, empty extractions, and low-content pages."""
        quality = ingestion.extraction_quality or {}
        if not quality.get("extraction_success"):
            return False
        if ingestion.chunks_inserted <= 0:
            return False
        ar_chars = int(quality.get("arabic_character_count") or 0)
        total_chars = int(quality.get("character_count") or 0)
        if ar_chars < self._min_arabic_chars and total_chars < self._min_arabic_chars:
            return False
        final_url = str(quality.get("final_url") or "").lower()
        if any(marker in final_url for marker in _LOGIN_WALL_MARKERS):
            return False
        # Inspect extracted chunk text for login wall indicators
        chunks = [
            c
            for c in self._database.get_all_chunks_with_docs()
            if c.get("doc_code") == doc_code
        ]
        combined_text = " ".join(str(c.get("chunk_text") or "") for c in chunks).lower()
        if any(marker in combined_text for marker in _LOGIN_WALL_MARKERS):
            return False
        if len(re.sub(r"\s+", "", combined_text)) < self._min_arabic_chars:
            return False
        return True
