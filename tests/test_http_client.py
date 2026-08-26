from unittest.mock import MagicMock, patch

import requests

from scraper.http_client import album_url, base_url, get_with_retry, make_session

TEST_STORE_URL = "https://exampleshop.x.yupoo.com"


def test_make_session_sets_browser_user_agent():
    session = make_session()
    assert "Mozilla" in session.headers["User-Agent"]


def test_base_url_reads_from_environment(monkeypatch):
    monkeypatch.setenv("YUPOO_STORE_URL", TEST_STORE_URL)
    assert base_url() == TEST_STORE_URL


def test_album_url_builds_expected_path(monkeypatch):
    monkeypatch.setenv("YUPOO_STORE_URL", TEST_STORE_URL)
    assert album_url(230479842) == "https://exampleshop.x.yupoo.com/albums/230479842"


def test_get_with_retry_returns_response_on_success():
    session = MagicMock()
    session.get.return_value = MagicMock(status_code=200)

    with patch("scraper.http_client.time.sleep"):
        response = get_with_retry(session, "https://example.com")

    assert response is not None
    assert response.status_code == 200


def test_get_with_retry_returns_none_after_exhausting_retries():
    session = MagicMock()
    session.get.side_effect = requests.RequestException("boom")

    with patch("scraper.http_client.time.sleep"):
        response = get_with_retry(session, "https://example.com")

    assert response is None
    assert session.get.call_count == 3
