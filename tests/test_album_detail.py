import json
from pathlib import Path
from unittest.mock import MagicMock, patch

from scraper.album_detail import fetch_album_detail

FIXTURES = Path(__file__).parent / "fixtures"
TEST_STORE_URL = "https://exampleshop.x.yupoo.com"


def _mock_response(fixture_name: str) -> MagicMock:
    payload = json.loads((FIXTURES / fixture_name).read_text(encoding="utf-8"))
    response = MagicMock()
    response.json.return_value = payload
    return response


def test_fetch_album_detail_extracts_title_and_photos(monkeypatch):
    monkeypatch.setenv("YUPOO_STORE_URL", TEST_STORE_URL)
    session = MagicMock()
    with patch("scraper.album_detail.get_with_retry", return_value=_mock_response("album_detail_230479842.json")) as mock_get:
        detail = fetch_album_detail(session, 230479842)

    mock_get.assert_called_once_with(
        session, f"{TEST_STORE_URL}/api/web/albums/230479842/show", params={"uid": 1}
    )
    assert detail is not None
    assert detail.id == 230479842
    assert detail.title_raw == "Player version 2026 Brazil home 1:1 Jersey S-XXXXL"
    assert detail.permission == 0
    assert len(detail.photos) == 3
    assert detail.photos[0].id == 88996657
    assert detail.photos[0].url == "https://photo.yupoo.com/exampleshop/f408bd6e/695bbe43.jpg"
    assert detail.photos[0].sort == 11


def test_fetch_album_detail_returns_none_for_locked_album(monkeypatch):
    monkeypatch.setenv("YUPOO_STORE_URL", TEST_STORE_URL)
    session = MagicMock()
    with patch("scraper.album_detail.get_with_retry", return_value=_mock_response("album_detail_locked.json")):
        detail = fetch_album_detail(session, 230400000)

    assert detail is None


def test_fetch_album_detail_returns_none_when_request_fails(monkeypatch):
    monkeypatch.setenv("YUPOO_STORE_URL", TEST_STORE_URL)
    session = MagicMock()
    with patch("scraper.album_detail.get_with_retry", return_value=None):
        detail = fetch_album_detail(session, 1)

    assert detail is None
