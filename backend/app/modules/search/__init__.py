"""Official Government Web Search module restricted to registered authorities."""

from app.modules.search.providers import (
    ExternalSearchApiProvider,
    IndexedDocumentsSearchProvider,
    OfficialSearchResult,
    OfficialSitemapSearchProvider,
    OfficialWebSearchProvider,
    sanitize_search_query,
)
from app.modules.search.service import (
    OfficialGovernmentSearchService,
    OfficialSearchOutcome,
)

__all__ = [
    "ExternalSearchApiProvider",
    "IndexedDocumentsSearchProvider",
    "OfficialGovernmentSearchService",
    "OfficialSearchOutcome",
    "OfficialSearchResult",
    "OfficialSitemapSearchProvider",
    "OfficialWebSearchProvider",
    "sanitize_search_query",
]
