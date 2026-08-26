from scraper.parser import parse_title


def reprocess_albums(conn, team_aliases: dict[str, int]) -> int:
    with conn.cursor() as cur:
        cur.execute("SELECT id, title_raw FROM albums")
        rows = cur.fetchall()

    updated = 0
    with conn.cursor() as cur:
        for album_id, title_raw in rows:
            parsed = parse_title(title_raw, team_aliases)
            cur.execute(
                """
                UPDATE albums
                SET team_id = %s, kit_type = %s, version = %s, garment = %s, age_group = %s, needs_review = %s
                WHERE id = %s
                """,
                (
                    parsed.team_id,
                    parsed.kit_type,
                    parsed.version,
                    parsed.garment,
                    parsed.age_group,
                    parsed.needs_review,
                    album_id,
                ),
            )
            updated += cur.rowcount
    conn.commit()
    return updated
