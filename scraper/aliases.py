def load_team_aliases(conn) -> dict[str, int]:
    with conn.cursor() as cur:
        cur.execute("SELECT alias, team_id FROM team_aliases")
        return dict(cur.fetchall())
