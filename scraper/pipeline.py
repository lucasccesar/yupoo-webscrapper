import time

from scraper.album_detail import fetch_album_detail
from scraper.filters import is_excluded_title, is_low_signal_album
from scraper.http_client import RATE_LIMIT_DELAY_SECONDS, make_session
from scraper.listing import fetch_listing_page
from scraper.parser import parse_title
from scraper.storage import get_known_album_ids, save_album


def run_scrape(
    conn,
    team_aliases: dict[str, int],
    max_pages: int | None = None,
    start_page: int = 1,
    stop_at_watermark: bool = True,
) -> int:
    session = make_session()
    known_ids = get_known_album_ids(conn)
    new_count = 0
    page = start_page

    while True:
        stubs = fetch_listing_page(session, page)
        if not stubs:
            break

        hit_known_album = False
        for stub in stubs:
            if stub.id in known_ids:
                if stop_at_watermark:
                    hit_known_album = True
                    break
                continue

            if is_excluded_title(stub.title_raw):
                continue

            detail = fetch_album_detail(session, stub.id)
            time.sleep(RATE_LIMIT_DELAY_SECONDS)
            if detail is None:
                continue

            parsed = parse_title(detail.title_raw, team_aliases)
            if is_low_signal_album(len(detail.photos), parsed.team_id):
                continue

            save_album(conn, detail, parsed)
            known_ids.add(stub.id)
            new_count += 1

        if hit_known_album:
            break

        page += 1
        if max_pages is not None and page > max_pages:
            break
        time.sleep(RATE_LIMIT_DELAY_SECONDS)

    return new_count
