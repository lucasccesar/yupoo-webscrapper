from scraper.reprocess import reprocess_albums


def test_reprocess_updates_albums_using_current_parsing_rules(db_conn):
    with db_conn.cursor() as cur:
        cur.execute("INSERT INTO teams (canonical_name) VALUES ('Atlético Madrid') RETURNING id")
        team_id = cur.fetchone()[0]
        cur.execute("INSERT INTO team_aliases (team_id, alias) VALUES (%s, 'atlético madrid')", (team_id,))
        cur.execute(
            "INSERT INTO albums (id, url, title_raw, needs_review) "
            "VALUES (1, 'https://x/albums/1', 'Retro Atletico Madrid 1998/99 Away Jersey S-XXL', true)"
        )
    db_conn.commit()

    updated = reprocess_albums(db_conn, {"atlético madrid": team_id})

    with db_conn.cursor() as cur:
        cur.execute("SELECT team_id, kit_type, version, needs_review FROM albums WHERE id = 1")
        row = cur.fetchone()

    assert updated == 1
    assert row == (team_id, "away", "torcedor", False)


def test_reprocess_returns_zero_when_no_albums(db_conn):
    assert reprocess_albums(db_conn, {}) == 0
