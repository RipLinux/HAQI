"""Provider abstractions for searching registered Egyptian official government domains."""

from __future__ import annotations

import json
import logging
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from app.database import DatabaseManager
from app.modules.ingestion.secure_fetcher import SourceFetchError, fetch_official_url
from app.source_registry import validate_official_url

logger = logging.getLogger(__name__)

_PII_PATTERNS = (
    re.compile(r"\b\d{14}\b"),  # Egyptian 14-digit National ID
    re.compile(r"\b(?:\+?20|0)?1[0125]\d{8}\b"),  # Egyptian mobile numbers
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),  # Emails
)
_WHITESPACE_RE = re.compile(r"\s+")
_XML_ACCEPTED_TYPES = {
    "application/xml": ("xml", ".xml"),
    "text/xml": ("xml", ".xml"),
    "application/rss+xml": ("xml", ".xml"),
    "application/atom+xml": ("xml", ".xml"),
}


def sanitize_search_query(raw_query: str, max_length: int = 120) -> str:
    """Strip PII and return minimal sanitized search terms safe for external queries."""
    cleaned = raw_query or ""
    for pattern in _PII_PATTERNS:
        cleaned = pattern.sub(" ", cleaned)
    cleaned = re.sub(r"[^\w\u0600-\u06FF\s\-]", " ", cleaned)
    cleaned = _WHITESPACE_RE.sub(" ", cleaned).strip()
    return cleaned[:max_length].strip()


@dataclass(frozen=True)
class OfficialSearchResult:
    """A candidate URL discovered from an official search provider (NOT evidence until fetched)."""

    url: str
    title: str
    authority_id: str
    authority_name: str
    provider_id: str
    discovered_at: datetime


class OfficialWebSearchProvider(ABC):
    """Abstract provider for discovering candidate URLs on approved official domains."""

    provider_id: str = "base"

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True when this provider has the configuration required to run."""

    @abstractmethod
    def search(
        self,
        *,
        query_terms: str,
        allowed_domains: list[str],
        authority_id: str,
        authority_name: str,
        max_results: int = 5,
    ) -> list[OfficialSearchResult]:
        """Discover candidate URLs restricted strictly to `allowed_domains`."""


class IndexedDocumentsSearchProvider(OfficialWebSearchProvider):
    """Searches already-registered official documents in HAQI's local registry."""

    provider_id = "indexed_registry"

    def __init__(self, database: DatabaseManager) -> None:
        self._database = database

    def is_configured(self) -> bool:
        return True

    def search(
        self,
        *,
        query_terms: str,
        allowed_domains: list[str],
        authority_id: str,
        authority_name: str,
        max_results: int = 5,
    ) -> list[OfficialSearchResult]:
        tokens = [t for t in sanitize_search_query(query_terms).lower().split() if len(t) >= 2]
        if not tokens:
            return []
        scored: list[tuple[int, dict[str, Any]]] = []
        for doc in self._database.list_documents():
            if doc.get("status") != "active":
                continue
            if doc.get("authority_id") != authority_id:
                continue
            url = str(doc.get("original_url") or "")
            try:
                validate_official_url(url, allowed_domains)
            except ValueError:
                continue
            haystack = f"{doc.get('title', '')} {doc.get('service_category', '')} {url}".lower()
            score = sum(1 for token in tokens if token in haystack)
            if score > 0:
                scored.append((score, doc))
        scored.sort(key=lambda item: item[0], reverse=True)
        now = datetime.now(timezone.utc)
        return [
            OfficialSearchResult(
                url=str(doc["original_url"]),
                title=str(doc.get("title") or doc["doc_code"]),
                authority_id=authority_id,
                authority_name=authority_name,
                provider_id=self.provider_id,
                discovered_at=now,
            )
            for _, doc in scored[:max_results]
        ]


class OfficialSitemapSearchProvider(OfficialWebSearchProvider):
    """Zero-external-API discovery using official domain sitemaps through HAQI's secure fetcher."""

    provider_id = "official_sitemap"

    def __init__(self, cache_ttl_seconds: int = 300) -> None:
        self._cache_ttl_seconds = max(30, cache_ttl_seconds)
        self._sitemap_cache: dict[str, tuple[float, list[str]]] = {}

    def is_configured(self) -> bool:
        return True

    def _fetch_sitemap_urls(self, domain: str, allowed_domains: list[str]) -> list[str]:
        now = time.monotonic()
        cached = self._sitemap_cache.get(domain)
        if cached and (now - cached[0]) < self._cache_ttl_seconds:
            return cached[1]

        discovered_urls: list[str] = []
        for candidate_host in (f"www.{domain}" if not domain.startswith("www.") else domain, domain):
            sitemap_url = f"https://{candidate_host}/sitemap.xml"
            try:
                fetched = fetch_official_url(
                    sitemap_url,
                    allowed_domains,
                    accepted_types=_XML_ACCEPTED_TYPES,
                    timeout_seconds=6.0,
                    max_bytes=2 * 1024 * 1024,
                )
            except (SourceFetchError, ValueError):
                continue
            try:
                root = ET.fromstring(fetched.content)
            except ET.ParseError:
                continue
            for elem in root.iter():
                if elem.tag.endswith("loc") and elem.text:
                    loc = elem.text.strip()
                    try:
                        validate_official_url(loc, allowed_domains)
                    except ValueError:
                        continue
                    discovered_urls.append(loc)
                    if len(discovered_urls) >= 500:
                        break
            if discovered_urls:
                break

        self._sitemap_cache[domain] = (now, discovered_urls)
        return discovered_urls

    def search(
        self,
        *,
        query_terms: str,
        allowed_domains: list[str],
        authority_id: str,
        authority_name: str,
        max_results: int = 5,
    ) -> list[OfficialSearchResult]:
        tokens = [t for t in sanitize_search_query(query_terms).lower().split() if len(t) >= 2]
        if not tokens:
            return []
        scored: list[tuple[int, str]] = []
        for domain in allowed_domains[:2]:
            urls = self._fetch_sitemap_urls(domain, allowed_domains)
            for loc in urls:
                decoded = urllib.parse.unquote(loc).lower()
                score = sum(1 for token in tokens if token in decoded)
                if score > 0:
                    scored.append((score, loc))
        scored.sort(key=lambda item: item[0], reverse=True)
        now = datetime.now(timezone.utc)
        results: list[OfficialSearchResult] = []
        seen: set[str] = set()
        for _, loc in scored:
            if loc in seen:
                continue
            seen.add(loc)
            title = urllib.parse.unquote(urllib.parse.urlparse(loc).path.rstrip("/").split("/")[-1]) or loc
            results.append(
                OfficialSearchResult(
                    url=loc,
                    title=title,
                    authority_id=authority_id,
                    authority_name=authority_name,
                    provider_id=self.provider_id,
                    discovered_at=now,
                )
            )
            if len(results) >= max_results:
                break
        return results


class ExternalSearchApiProvider(OfficialWebSearchProvider):
    """Optional external JSON search-API adapter (disabled until valid API URL + key are set).

    Privacy boundary:
    - Sends ONLY minimal sanitized query terms scoped with `site:<approved_domain>`.
    - Never sends citizen documents, conversation history, personal identifiers, or RAG prompts.
    - Search result snippets are NEVER treated as evidence.
    """

    provider_id = "external_search_api"

    def __init__(
        self,
        api_url: str | None,
        api_key: str | None,
        timeout_seconds: float = 8.0,
    ) -> None:
        self._api_url = (api_url or "").strip()
        self._api_key = (api_key or "").strip()
        self._timeout_seconds = timeout_seconds

    def is_configured(self) -> bool:
        return bool(
            self._api_url.startswith("https://")
            and self._api_key
            and self._api_key.upper() not in {"CHANGE_ME", "YOUR_SEARCH_API_KEY"}
        )

    def search(
        self,
        *,
        query_terms: str,
        allowed_domains: list[str],
        authority_id: str,
        authority_name: str,
        max_results: int = 5,
    ) -> list[OfficialSearchResult]:
        if not self.is_configured():
            return []
        sanitized = sanitize_search_query(query_terms)
        if not sanitized or not allowed_domains:
            return []

        domain_filter = " OR ".join(f"site:{domain}" for domain in allowed_domains[:3])
        scoped_query = f"({domain_filter}) {sanitized}"
        params = urllib.parse.urlencode({"q": scoped_query, "count": str(min(max_results, 10))})
        sep = "&" if "?" in self._api_url else "?"
        request = urllib.request.Request(
            f"{self._api_url}{sep}{params}",
            headers={
                "Accept": "application/json",
                "X-Subscription-Token": self._api_key,
                "Authorization": f"Bearer {self._api_key}",
                "User-Agent": "HAQI-official-search/1.0",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=self._timeout_seconds) as response:
                payload = json.loads(response.read(512 * 1024).decode("utf-8", errors="replace"))
        except (urllib.error.URLError, OSError, ValueError) as exc:
            logger.warning("External official search API request failed: %s", type(exc).__name__)
            return []

        raw_items = (
            payload.get("web", {}).get("results")
            or payload.get("items")
            or payload.get("results")
            or []
        )
        now = datetime.now(timezone.utc)
        results: list[OfficialSearchResult] = []
        seen: set[str] = set()
        for item in raw_items:
            url = str(item.get("url") or item.get("link") or "").strip()
            if not url or url in seen:
                continue
            try:
                validate_official_url(url, allowed_domains)
            except ValueError:
                continue
            seen.add(url)
            results.append(
                OfficialSearchResult(
                    url=url,
                    title=str(item.get("title") or url)[:255],
                    authority_id=authority_id,
                    authority_name=authority_name,
                    provider_id=self.provider_id,
                    discovered_at=now,
                )
            )
            if len(results) >= max_results:
                break
        return results
