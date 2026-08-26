from scraper.http_client import album_url
from scraper.models import AlbumDetail, ParsedTitle


def get_known_album_ids(conn) -> set[int]:
    with conn.cursor() as cur:
        cur.execute("SELECT id FROM albums")
        return {row[0] for row in cur.fetchall()}


def save_album(conn, detail: AlbumDetail, parsed: ParsedTitle) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO albums (id, url, title_raw, team_id, kit_type, version, garment, age_group, season, needs_review)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (id) DO NOTHING
            """,
            (
                detail.id,
                album_url(detail.id),
                detail.title_raw,
                parsed.team_id,
                parsed.kit_type,
                parsed.version,
                parsed.garment,
                parsed.age_group,
                parsed.season,
                parsed.needs_review,
            ),
        )
        for photo in detail.photos:
            cur.execute(
                """
                INSERT INTO photos (id, album_id, url, sort)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (id) DO NOTHING
                """,
                (photo.id, detail.id, photo.url, photo.sort),
            )
    conn.commit()
