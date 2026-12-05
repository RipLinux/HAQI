import socket

import pytest

from app.modules.ingestion import secure_fetcher
from app.modules.ingestion.secure_fetcher import (
    FetchedSource,
    SourceFetchError,
    download_registered_source,
)


def _database(monkeypatch, *, authority_status="active"):
    class RegisteredSource:
        def get_registered_source_for_ingestion(self, doc_code):
            assert doc_code == "SOURCE-1"
            return {
                "doc_code": doc_code,
                "original_url": "https://services.example.gov.eg/source",
                "document_type": "unknown",
                "document_status": "active",
                "authority_id": "test-authority",
                "authority_status": authority_status,
                "authority_fingerprint": "a" * 64,
                "official_domains": ["example.gov.eg"],
            }

    return RegisteredSource()


class _Response:
    def __init__(self, status, headers, body=b""):
        self.status = status
        self.headers = headers
        self.body = body
        self.read_calls = 0

    def getheader(self, name, default=None):
        return self.headers.get(name, default)

    def read(self, size):
        self.read_calls += 1
        if self.read_calls == 1:
            return self.body
        return b""


@pytest.mark.parametrize(
    "blocked_address",
    ["127.0.0.1", "224.0.0.1", "::ffff:127.0.0.1"],
)
def test_fetch_rejects_dns_results_that_resolve_to_private_addresses(
    monkeypatch, blocked_address
):
    database = _database(monkeypatch)
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", (blocked_address, 443))
        ],
    )

    with pytest.raises(SourceFetchError, match="non-public"):
        download_registered_source(database, "SOURCE-1")


def test_fetch_revalidates_redirects_before_connecting(monkeypatch):
    database = _database(monkeypatch)
    connections = []

    class RedirectConnection:
        def __init__(self, host, address, timeout):
            connections.append((host, address))

        def request(self, *args, **kwargs):
            pass

        def getresponse(self):
            return _Response(
                302,
                {"Location": "https://169.254.169.254/latest/meta-data/"},
            )

        def close(self):
            pass

    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))
        ],
    )
    monkeypatch.setattr(
        secure_fetcher, "_PinnedHTTPSConnection", RedirectConnection
    )

    with pytest.raises(ValueError):
        download_registered_source(database, "SOURCE-1")
    assert connections == [("services.example.gov.eg", "93.184.216.34")]


def test_fetch_accepts_only_bounded_html_from_registered_host(monkeypatch):
    database = _database(monkeypatch)
    body = b"<main><p>Synthetic source fixture.</p></main>"

    class SocketStub:
        def settimeout(self, timeout):
            assert timeout > 0

    class HtmlConnection:
        def __init__(self, host, address, timeout):
            assert host == "services.example.gov.eg"
            assert address == "93.184.216.34"
            assert 0 < timeout <= secure_fetcher.FETCH_TIMEOUT_SECONDS
            self.sock = SocketStub()

        def request(self, method, target, headers):
            assert method == "GET"
            assert target == "/source"
            assert headers["Accept-Encoding"] == "identity"

        def getresponse(self):
            return _Response(
                200,
                {"Content-Type": "text/html; charset=utf-8", "Content-Length": str(len(body))},
                body,
            )

        def close(self):
            pass

    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))
        ],
    )
    monkeypatch.setattr(secure_fetcher, "_PinnedHTTPSConnection", HtmlConnection)

    fetched = download_registered_source(database, "SOURCE-1")

    assert isinstance(fetched, FetchedSource)
    assert fetched.content == body
    assert fetched.content_type == "text/html"
    assert fetched.final_url == "https://services.example.gov.eg/source"
    assert fetched.authority_fingerprint == "a" * 64


def test_fetch_requires_active_registered_authority():
    with pytest.raises(SourceFetchError, match="authority is inactive"):
        download_registered_source(
            _database(None, authority_status="inactive"), "SOURCE-1"
        )
