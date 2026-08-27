from unittest.mock import patch

from scraper.models import AlbumDetail, AlbumStub, Photo
from scraper.pipeline import run_scrape
from scraper.storage import get_known_album_ids


def test_run_scrape_stops_at_first_known_album(db_conn, monkeypatch):
    monkeypatch.setenv("YUPOO_STORE_URL", "https://exampleshop.x.yupoo.com")
    with db_conn.cursor() as cur:
        cur.execute("INSERT INTO teams (canonical_name) VALUES ('Brasil') RETURNING id")
        team_id = cur.fetchone()[0]
        cur.execute("INSERT INTO team_aliases (team_id, alias) VALUES (%s, 'brazil')", (team_id,))
        cur.execute(
            "INSERT INTO albums (id, url, title_raw, kit_type, version, needs_review) "
            "VALUES (111, 'https://x/albums/111', 'old album', 'home', 'jogador', false)"
        )
    db_conn.commit()

    stubs_page_1 = [
        AlbumStub(id=333, title_raw="Player version 2026 Brazil home 1:1 Jersey"),
        AlbumStub(id=222, title_raw="Fan Version 2025 Brazil Away Jersey"),
        AlbumStub(id=111, title_raw="old album"),
    ]
    detail_333 = AlbumDetail(
        id=333, title_raw=stubs_page_1[0].title_raw, permission=0,
        photos=[Photo(id=1, url="https://photo.yupoo.com/a.jpg", sort=1)],
    )
    detail_222 = AlbumDetail(
        id=222, title_raw=stubs_page_1[1].title_raw, permission=0,
        photos=[Photo(id=2, url="https://photo.yupoo.com/b.jpg", sort=1)],
    )

    with patch("scraper.pipeline.fetch_listing_page", return_value=stubs_page_1), \
         patch("scraper.pipeline.fetch_album_detail", side_effect=[detail_333, detail_222]), \
         patch("scraper.pipeline.time.sleep"):
        new_count = run_scrape(db_conn, {"brazil": team_id})

    assert new_count == 2
    assert get_known_album_ids(db_conn) == {111, 222, 333}


def test_run_scrape_skips_locked_albums_without_saving(db_conn):
    stubs_page_1 = [AlbumStub(id=444, title_raw="Locked album")]

    with patch("scraper.pipeline.fetch_listing_page", side_effect=[stubs_page_1, []]), \
         patch("scraper.pipeline.fetch_album_detail", return_value=None), \
         patch("scraper.pipeline.time.sleep"):
        new_count = run_scrape(db_conn, {})

    assert new_count == 0
    assert get_known_album_ids(db_conn) == set()


def test_run_scrape_stops_when_listing_returns_empty_page(db_conn):
    with patch("scraper.pipeline.fetch_listing_page", return_value=[]), \
         patch("scraper.pipeline.fetch_album_detail") as mock_detail, \
         patch("scraper.pipeline.time.sleep"):
        new_count = run_scrape(db_conn, {})

    assert new_count == 0
    mock_detail.assert_not_called()


def test_run_scrape_skips_other_sports_and_casual_items_without_fetching_detail(db_conn):
    stubs_page_1 = [
        AlbumStub(id=555, title_raw="2026 Lakers NBA Jersey S-XXL"),
        AlbumStub(id=556, title_raw="Casual Brazil T-Shirt S-XXL"),
    ]

    with patch("scraper.pipeline.fetch_listing_page", side_effect=[stubs_page_1, []]), \
         patch("scraper.pipeline.fetch_album_detail") as mock_detail, \
         patch("scraper.pipeline.time.sleep"):
        new_count = run_scrape(db_conn, {})

    assert new_count == 0
    mock_detail.assert_not_called()
    assert get_known_album_ids(db_conn) == set()


def test_run_scrape_honors_start_page_to_resume_a_partial_run(db_conn):
    with db_conn.cursor() as cur:
        cur.execute("INSERT INTO teams (canonical_name) VALUES ('Brasil') RETURNING id")
        team_id = cur.fetchone()[0]
        cur.execute("INSERT INTO team_aliases (team_id, alias) VALUES (%s, 'brazil')", (team_id,))
    db_conn.commit()

    stubs_page_2 = [AlbumStub(id=888, title_raw="Fan Version 2025 Brazil Away Jersey")]
    detail_888 = AlbumDetail(
        id=888, title_raw=stubs_page_2[0].title_raw, permission=0,
        photos=[Photo(id=1, url="https://photo.yupoo.com/a.jpg", sort=1)],
    )

    with patch("scraper.pipeline.fetch_listing_page", side_effect=[stubs_page_2, []]) as mock_listing, \
         patch("scraper.pipeline.fetch_album_detail", return_value=detail_888), \
         patch("scraper.pipeline.time.sleep"):
        new_count = run_scrape(db_conn, {"brazil": team_id}, start_page=2)

    assert new_count == 1
    assert mock_listing.call_args_list[0].args[1] == 2
    assert get_known_album_ids(db_conn) == {888}


def test_run_scrape_with_stop_at_watermark_false_skips_known_and_keeps_going(db_conn):
    with db_conn.cursor() as cur:
        cur.execute("INSERT INTO teams (canonical_name) VALUES ('Brasil') RETURNING id")
        team_id = cur.fetchone()[0]
        cur.execute("INSERT INTO team_aliases (team_id, alias) VALUES (%s, 'brazil')", (team_id,))
        cur.execute(
            "INSERT INTO albums (id, url, title_raw, kit_type, version, needs_review) "
            "VALUES (111, 'https://x/albums/111', 'old album', 'home', 'jogador', false)"
        )
    db_conn.commit()

    stubs_page_1 = [
        AlbumStub(id=111, title_raw="old album"),
        AlbumStub(id=222, title_raw="Fan Version 2025 Brazil Away Jersey"),
    ]
    detail_222 = AlbumDetail(
        id=222, title_raw=stubs_page_1[1].title_raw, permission=0,
        photos=[Photo(id=1, url="https://photo.yupoo.com/a.jpg", sort=1)],
    )

    with patch("scraper.pipeline.fetch_listing_page", side_effect=[stubs_page_1, []]), \
         patch("scraper.pipeline.fetch_album_detail", return_value=detail_222), \
         patch("scraper.pipeline.time.sleep"):
        new_count = run_scrape(db_conn, {"brazil": team_id}, stop_at_watermark=False)

    assert new_count == 1
    assert get_known_album_ids(db_conn) == {111, 222}


def test_run_scrape_skips_low_signal_single_photo_album_without_saving(db_conn):
    stubs_page_1 = [AlbumStub(id=777, title_raw="FIFA World Cup 2026")]
    detail = AlbumDetail(
        id=777, title_raw="FIFA World Cup 2026", permission=0,
        photos=[Photo(id=1, url="https://photo.yupoo.com/a.jpg", sort=1)],
    )

    with patch("scraper.pipeline.fetch_listing_page", side_effect=[stubs_page_1, []]), \
         patch("scraper.pipeline.fetch_album_detail", return_value=detail), \
         patch("scraper.pipeline.time.sleep"):
        new_count = run_scrape(db_conn, {})

    assert new_count == 0
    assert get_known_album_ids(db_conn) == set()
