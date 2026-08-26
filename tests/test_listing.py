from pathlib import Path
from unittest.mock import MagicMock, patch

from scraper.listing import fetch_listing_page, parse_album_cards

FIXTURE_HTML = (Path(__file__).parent / "fixtures" / "albums_page1.html").read_text(encoding="utf-8")
GALLERY_FIXTURE_HTML = (Path(__file__).parent / "fixtures" / "albums_gallery_page1.html").read_text(encoding="utf-8")
TEST_STORE_URL = "https://exampleshop.x.yupoo.com"


def test_parse_album_cards_extracts_id_and_raw_title():
    stubs = parse_album_cards(FIXTURE_HTML)

    assert len(stubs) == 2
    assert stubs[0].id == 230479919
    assert stubs[0].title_raw == "FIFA World Cup 2026"
    assert stubs[1].id == 230479842
    assert stubs[1].title_raw == "Player version 2026 Brazil home 1:1 Jersey S-XXXXL"


def test_parse_album_cards_extracts_from_gallery_tab_markup():
    stubs = parse_album_cards(GALLERY_FIXTURE_HTML)

    assert len(stubs) == 2
    assert stubs[0].id == 248015972
    assert stubs[0].title_raw == "."
    assert stubs[1].id == 248014234
    assert stubs[1].title_raw == "2026/27 Botafogo White Jersey S-XXXXL"


def test_parse_album_cards_deduplicates_repeated_ids():
    html = FIXTURE_HTML.replace("</main>", FIXTURE_HTML.split('<main class="showindex__gallerycardwrap">')[1])
    stubs = parse_album_cards(html)
    ids = [stub.id for stub in stubs]
    assert len(ids) == len(set(ids))


def test_fetch_listing_page_parses_response_body(monkeypatch):
    monkeypatch.setenv("YUPOO_STORE_URL", TEST_STORE_URL)
    session = MagicMock()
    with patch("scraper.listing.get_with_retry", return_value=MagicMock(text=FIXTURE_HTML)) as mock_get:
        stubs = fetch_listing_page(session, page=1)

    mock_get.assert_called_once_with(session, f"{TEST_STORE_URL}/albums/", params={"tab": "gallery", "page": 1})
    assert len(stubs) == 2


def test_fetch_listing_page_returns_empty_list_when_request_fails(monkeypatch):
    monkeypatch.setenv("YUPOO_STORE_URL", TEST_STORE_URL)
    session = MagicMock()
    with patch("scraper.listing.get_with_retry", return_value=None):
        stubs = fetch_listing_page(session, page=99)

    assert stubs == []
