from scraper.models import AlbumDetail, ParsedTitle, Photo
from scraper.storage import get_known_album_ids, save_album

TEST_STORE_URL = "https://exampleshop.x.yupoo.com"


def test_get_known_album_ids_returns_stored_ids(db_conn):
    with db_conn.cursor() as cur:
        cur.execute(
            "INSERT INTO albums (id, url, title_raw) VALUES (111, 'https://x/albums/111', 'old')"
        )
    db_conn.commit()

    assert get_known_album_ids(db_conn) == {111}


def test_save_album_persists_album_and_photos(db_conn, monkeypatch):
    monkeypatch.setenv("YUPOO_STORE_URL", TEST_STORE_URL)
    detail = AlbumDetail(
        id=230479842,
        title_raw="Player version 2026 Brazil home 1:1 Jersey S-XXXXL",
        permission=0,
        photos=[
            Photo(id=88996657, url="https://photo.yupoo.com/exampleshop/f408bd6e/695bbe43.jpg", sort=11),
            Photo(id=88996647, url="https://photo.yupoo.com/exampleshop/7a7fd903/7eeb1149.jpg", sort=1),
        ],
    )
    parsed = ParsedTitle(
        team_id=None, kit_type="home", version="jogador", season="2026",
        garment="camisa", age_group="adulto", needs_review=True,
    )

    save_album(db_conn, detail, parsed)

    with db_conn.cursor() as cur:
        cur.execute(
            "SELECT url, title_raw, kit_type, version, garment, age_group, season, needs_review "
            "FROM albums WHERE id = 230479842"
        )
        row = cur.fetchone()
        cur.execute("SELECT count(*) FROM photos WHERE album_id = 230479842")
        photo_count = cur.fetchone()[0]

    assert row == (
        f"{TEST_STORE_URL}/albums/230479842",
        "Player version 2026 Brazil home 1:1 Jersey S-XXXXL",
        "home",
        "jogador",
        "camisa",
        "adulto",
        "2026",
        True,
    )
    assert photo_count == 2


def test_save_album_is_idempotent(db_conn, monkeypatch):
    monkeypatch.setenv("YUPOO_STORE_URL", TEST_STORE_URL)
    detail = AlbumDetail(id=1, title_raw="t", permission=0, photos=[Photo(id=1, url="u", sort=1)])
    parsed = ParsedTitle(
        team_id=None, kit_type="desconhecido", version="desconhecido", season=None,
        garment="camisa", age_group="adulto", needs_review=True,
    )

    save_album(db_conn, detail, parsed)
    save_album(db_conn, detail, parsed)

    with db_conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM albums WHERE id = 1")
        assert cur.fetchone()[0] == 1
