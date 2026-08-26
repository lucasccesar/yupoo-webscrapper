from scraper.http_client import base_url, get_with_retry
from scraper.models import AlbumDetail, Photo

PHOTO_CDN_ORIGIN = "https://photo.yupoo.com"


def fetch_album_detail(session, album_id: int) -> AlbumDetail | None:
    response = get_with_retry(
        session, f"{base_url()}/api/web/albums/{album_id}/show", params={"uid": 1}
    )
    if response is None:
        return None

    payload = response.json()
    album_info = payload["data"]["albumInfo"]
    if album_info["permission"] != 0:
        return None

    photos = [
        Photo(id=item["id"], url=f"{PHOTO_CDN_ORIGIN}{item['path']}", sort=item["sort"])
        for item in payload["data"]["list"]
    ]

    return AlbumDetail(
        id=album_info["id"],
        title_raw=album_info["name"],
        permission=album_info["permission"],
        photos=photos,
    )
