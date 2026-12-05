"""Bounded HTTPS fetches restricted to registered authority domains."""

import http.client
import ipaddress
import socket
import ssl
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

from app.database import DatabaseManager
from app.source_registry import validate_official_url

MAX_FETCH_BYTES = 25 * 1024 * 1024
FETCH_TIMEOUT_SECONDS = 10
MAX_REDIRECTS = 5
_DNS_RESOLUTION_SLOTS = threading.BoundedSemaphore(4)
_ACCEPTED_TYPES = {
    "application/pdf": ("pdf", ".pdf"),
    "text/html": ("html", ".html"),
    "application/xhtml+xml": ("html", ".html"),
}


class SourceFetchError(ValueError):
    """A registered source could not be fetched within the security policy."""


@dataclass(frozen=True)
class FetchedSource:
    content: bytes
    content_type: str
    final_url: str
    registered_url: str
    authority_fingerprint: str
    fetched_at: datetime


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self, host: str, address: str, timeout: float):
        super().__init__(host, port=443, timeout=timeout)
        self._pinned_address = address

    def connect(self) -> None:
        raw_socket = socket.create_connection(
            (self._pinned_address, 443), timeout=self.timeout
        )
        self.sock = self._context.wrap_socket(
            raw_socket, server_hostname=self.host
        )


def _is_public_unicast_address(address: str) -> bool:
    ip = ipaddress.ip_address(address)
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return ip.is_global and not (
        ip.is_multicast
        or ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_unspecified
    )


def _resolve_public_addresses(host: str, timeout: float) -> list[str]:
    if not _DNS_RESOLUTION_SLOTS.acquire(blocking=False):
        raise SourceFetchError("DNS resolution capacity is temporarily exhausted")
    completed = threading.Event()
    result: list[list[str] | OSError] = []

    def resolve() -> None:
        try:
            records = socket.getaddrinfo(
                host, 443, type=socket.SOCK_STREAM, proto=socket.IPPROTO_TCP
            )
            result.append(sorted({record[4][0] for record in records}))
        except OSError as exc:
            result.append(exc)
        finally:
            _DNS_RESOLUTION_SLOTS.release()
            completed.set()

    threading.Thread(target=resolve, daemon=True).start()
    if not completed.wait(timeout):
        raise SourceFetchError("DNS resolution timed out")
    outcome = result[0]
    if isinstance(outcome, OSError):
        raise SourceFetchError(f"Unable to resolve registered source host: {host}") from outcome
    addresses = outcome
    if not addresses:
        raise SourceFetchError(f"Registered source host has no addresses: {host}")
    for address in addresses:
        if not _is_public_unicast_address(address):
            raise SourceFetchError("Source host resolves to a non-public network address")
    return addresses


def download_registered_source(
    database: DatabaseManager, doc_code: str
) -> FetchedSource:
    source = database.get_registered_source_for_ingestion(doc_code)
    if source["document_status"] != "active":
        raise SourceFetchError("Inactive documents cannot be fetched")
    if source["authority_status"] != "active":
        raise SourceFetchError("The registered authority is inactive")
    allowed_domains = source["official_domains"]
    current_url = source["original_url"]
    deadline = time.monotonic() + FETCH_TIMEOUT_SECONDS

    for redirect_number in range(MAX_REDIRECTS + 1):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise SourceFetchError("Official source fetch timed out")
        host = validate_official_url(current_url, allowed_domains)
        address = _resolve_public_addresses(host, remaining)[0]
        parsed = urlparse(current_url)
        request_target = parsed.path or "/"
        if parsed.query:
            request_target += "?" + parsed.query
        connection = _PinnedHTTPSConnection(host, address, remaining)
        try:
            connection.request(
                "GET",
                request_target,
                headers={
                    "Accept": "application/pdf, text/html, application/xhtml+xml",
                    "Accept-Encoding": "identity",
                    "Connection": "close",
                    "User-Agent": "HAQI-source-ingestor/1.0",
                },
            )
            response = connection.getresponse()
            if response.status in {301, 302, 303, 307, 308}:
                location = response.getheader("Location")
                if not location or redirect_number >= MAX_REDIRECTS:
                    raise SourceFetchError("Source redirect limit exceeded or Location missing")
                current_url = urljoin(current_url, location)
                continue
            if response.status < 200 or response.status >= 300:
                raise SourceFetchError(
                    f"Official source returned HTTP status {response.status}"
                )
            if response.getheader("Content-Encoding", "identity").lower() != "identity":
                raise SourceFetchError("Compressed source responses are not accepted")

            content_type = (
                response.getheader("Content-Type", "").split(";", 1)[0].strip().lower()
            )
            if content_type not in _ACCEPTED_TYPES:
                raise SourceFetchError(f"Unsupported source content type: {content_type or 'missing'}")
            expected_type = source["document_type"]
            actual_type = _ACCEPTED_TYPES[content_type][0]
            if expected_type != "unknown" and expected_type != actual_type:
                raise SourceFetchError("Response content type does not match registered document type")
            declared_length = response.getheader("Content-Length")
            if declared_length:
                try:
                    content_length = int(declared_length)
                    if content_length < 0:
                        raise SourceFetchError("Source returned an invalid Content-Length")
                    if content_length > MAX_FETCH_BYTES:
                        raise SourceFetchError("Document exceeds the 25 MiB fetch limit")
                except ValueError as exc:
                    if isinstance(exc, SourceFetchError):
                        raise
                    raise SourceFetchError("Source returned an invalid Content-Length") from exc

            content = bytearray()
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise SourceFetchError("Official source fetch timed out")
                if connection.sock is not None:
                    connection.sock.settimeout(remaining)
                block = response.read(64 * 1024)
                if not block:
                    break
                content.extend(block)
                if len(content) > MAX_FETCH_BYTES:
                    raise SourceFetchError("Document exceeds the 25 MiB fetch limit")
            if content_type == "application/pdf" and not content.startswith(b"%PDF-"):
                raise SourceFetchError("PDF response has an invalid file signature")
            if content_type != "application/pdf" and content.startswith(b"%PDF-"):
                raise SourceFetchError("HTML response contains PDF data")
            return FetchedSource(
                content=bytes(content),
                content_type=content_type,
                final_url=current_url,
                registered_url=source["original_url"],
                authority_fingerprint=source["authority_fingerprint"],
                fetched_at=datetime.now(timezone.utc),
            )
        except (OSError, ssl.SSLError, http.client.HTTPException) as exc:
            raise SourceFetchError("Failed to fetch registered official source") from exc
        finally:
            connection.close()

    raise SourceFetchError("Source redirect limit exceeded")
