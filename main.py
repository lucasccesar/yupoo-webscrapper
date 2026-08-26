from dotenv import load_dotenv

from db.connection import get_connection
from scraper.aliases import load_team_aliases
from scraper.pipeline import run_scrape


def main() -> None:
    load_dotenv()
    conn = get_connection()
    try:
        team_aliases = load_team_aliases(conn)
        new_count = run_scrape(conn, team_aliases)
        print(f"Scrape finalizado. {new_count} novo(s) album(ns) salvo(s).")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
