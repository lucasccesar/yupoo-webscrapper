from scraper.aliases import load_team_aliases


def test_load_team_aliases_maps_lowercase_alias_to_team_id(db_conn):
    with db_conn.cursor() as cur:
        cur.execute("INSERT INTO teams (canonical_name) VALUES ('Brasil') RETURNING id")
        team_id = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO team_aliases (team_id, alias) VALUES (%s, 'brazil'), (%s, 'brasil')",
            (team_id, team_id),
        )
    db_conn.commit()

    aliases = load_team_aliases(db_conn)

    assert aliases == {"brazil": team_id, "brasil": team_id}


def test_load_team_aliases_returns_empty_dict_when_no_teams(db_conn):
    assert load_team_aliases(db_conn) == {}
