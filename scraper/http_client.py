import os
import time

import requests

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)
RATE_LIMIT_DELAY_SECONDS = 2.0
MAX_RETRIES = 3


def base_url() -> str:
    return os.environ["YUPOO_STORE_URL"]


def make_session() -> requests.Session:
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    return session


def album_url(album_id: int) -> str:
    return f"{base_url()}/albums/{album_id}"


def get_with_retry(
    session: requests.Session, url: str, params: dict | None = None
) -> requests.Response | None:
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = session.get(url, params=params, timeout=15)
            if response.status_code == 200:
                return response
        except requests.RequestException:
            pass
        time.sleep(RATE_LIMIT_DELAY_SECONDS * attempt)
    return None
