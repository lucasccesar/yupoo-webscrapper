from pathlib import Path

from scraper.import_teams import import_teams_csv

FIXTURE_CSV = Path(__file__).parent / "fixtures" / "teams_sample.csv"


def test_import_creates_teams_with_division(db_conn):
    teams_touched, aliases_inserted = import_teams_csv(db_conn, FIXTURE_CSV)

    with db_conn.cursor() as cur:
        cur.execute("SELECT canonical_name, division FROM teams ORDER BY canonical_name")
        rows = cur.fetchall()

    assert teams_touched == 3
    assert rows == [
        ("Corinthians", "Série A (BRA)"),
        ("Everton de Viña del Mar", "Liga de Primera"),
        ("Everton FC", "Premier League"),
    ]


def test_import_adds_csv_alias_and_lowercased_canonical_name_as_alias(db_conn):
    import_teams_csv(db_conn, FIXTURE_CSV)

    with db_conn.cursor() as cur:
        cur.execute(
            "SELECT alias FROM team_aliases ta JOIN teams t ON t.id = ta.team_id "
            "WHERE t.canonical_name = 'Corinthians' ORDER BY alias"
        )
        aliases = {row[0] for row in cur.fetchall()}

    assert aliases == {"corinthians", "sport club corinthians paulista"}


def test_import_skips_ambiguous_alias_claimed_by_a_second_team(db_conn):
    teams_touched, aliases_inserted = import_teams_csv(db_conn, FIXTURE_CSV)

    with db_conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM team_aliases WHERE alias = 'everton'")
        count = cur.fetchone()[0]

    # both "Everton FC" and "Everton de Viña del Mar" claim the alias "everton";
    # only the first one to be inserted keeps it, the second is silently skipped
    assert count == 1
    assert teams_touched == 3


def test_import_is_idempotent(db_conn):
    import_teams_csv(db_conn, FIXTURE_CSV)
    teams_touched, aliases_inserted = import_teams_csv(db_conn, FIXTURE_CSV)

    with db_conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM teams")
        team_count = cur.fetchone()[0]

    assert team_count == 3
    assert aliases_inserted == 0
