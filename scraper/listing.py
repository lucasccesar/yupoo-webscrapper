import re

from bs4 import BeautifulSoup

from scraper.http_client import base_url, get_with_retry
from scraper.models import AlbumStub

ALBUM_ID_PATTERN = re.compile(r"/albums/(\d+)")


def parse_album_cards(html: str) -> list[AlbumStub]:
    soup = BeautifulSoup(html, "html.parser")
    stubs: list[AlbumStub] = []
    seen_ids: set[int] = set()

    # album3__main = default /albums/ view (category_commerce layout);
    # album__main = /albums/?tab=gallery view (flat "album" layout). Both
    # use the same title-attribute pattern on the anchor.
    for anchor in soup.select("a.album3__main[href], a.album__main[href]"):
        match = ALBUM_ID_PATTERN.search(anchor["href"])
        if not match:
            continue
        album_id = int(match.group(1))
        if album_id in seen_ids:
            continue
        seen_ids.add(album_id)
        stubs.append(AlbumStub(id=album_id, title_raw=anchor.get("title", "").strip()))

    return stubs


def fetch_listing_page(session, page: int) -> list[AlbumStub]:
    response = get_with_retry(session, f"{base_url()}/albums/", params={"tab": "gallery", "page": page})
    if response is None:
        return []
    return parse_album_cards(response.text)
