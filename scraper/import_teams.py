import csv


def import_teams_csv(conn, csv_path) -> tuple[int, int]:
    teams_touched: set[str] = set()
    aliases_inserted = 0

    with open(csv_path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        with conn.cursor() as cur:
            for row in reader:
                division = row["division"].strip() or None
                canonical_name = row["canonical_name"].strip()
                csv_alias = row["alias"].strip().lower()

                cur.execute(
                    """
                    INSERT INTO teams (canonical_name, division)
                    VALUES (%s, %s)
                    ON CONFLICT (canonical_name) DO UPDATE SET division = EXCLUDED.division
                    RETURNING id
                    """,
                    (canonical_name, division),
                )
                team_id = cur.fetchone()[0]
                teams_touched.add(canonical_name)

                for alias in {csv_alias, canonical_name.lower()}:
                    cur.execute(
                        "INSERT INTO team_aliases (team_id, alias) VALUES (%s, %s) ON CONFLICT (alias) DO NOTHING",
                        (team_id, alias),
                    )
                    aliases_inserted += cur.rowcount

    conn.commit()
    return len(teams_touched), aliases_inserted
