"""Validation helpers for authority-owned source URLs."""

import ipaddress
import re
from urllib.parse import urlparse


def normalize_official_domain(value: str) -> str:
    domain = value.strip().rstrip(".").lower()
    if not domain or "://" in domain or "/" in domain or "*" in domain:
        raise ValueError("Official domains must be plain hostnames without wildcards")
    normalized = domain.encode("idna").decode("ascii")
    try:
        ipaddress.ip_address(normalized)
    except ValueError:
        pass
    else:
        raise ValueError("Official domains must be DNS hostnames, not IP addresses")
    if len(normalized) > 253 or not all(
        re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
        for label in normalized.split(".")
    ) or "." not in normalized:
        raise ValueError(f"Invalid official domain: {value}")
    return normalized


def host_matches_official_domains(host: str, domains: list[str] | tuple[str, ...]) -> bool:
    normalized_host = normalize_official_domain(host)
    normalized_domains = [normalize_official_domain(domain) for domain in domains]
    return any(
        normalized_host == domain or normalized_host.endswith("." + domain)
        for domain in normalized_domains
    )


def validate_official_url(
    url: str, domains: list[str] | tuple[str, ...]
) -> str:
    parsed = urlparse(url)
    if (
        parsed.scheme.lower() != "https"
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.fragment
    ):
        raise ValueError("Official source URLs must be HTTPS URLs without credentials or fragments")
    if parsed.port not in (None, 443):
        raise ValueError("Official source URLs must use the standard HTTPS port")
    host = normalize_official_domain(parsed.hostname)
    if not host_matches_official_domains(host, domains):
        raise ValueError("Source URL host is not in the authority's official-domain allowlist")
    return host
