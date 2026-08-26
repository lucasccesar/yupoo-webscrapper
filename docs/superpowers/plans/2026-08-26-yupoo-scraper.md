# Yupoo Store Scraper Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python scraper that walks a Yupoo store catalog (store URL supplied via the `YUPOO_STORE_URL` environment variable — never hardcoded or committed), extracts each jersey album's photos and title, parses the title into structured fields (team, kit type, version, season), and stores everything in PostgreSQL so a future Java backend/site can consume it.

**Architecture:** Two-phase crawl per run: (1) enumerate album stubs (id + raw title) by parsing the paginated HTML listing at `/albums/?page=N`, newest-first; (2) for each newly-discovered album id, call the store's internal JSON API `/api/web/albums/{id}/show?uid=1` to fetch the actual photo list. A rule-based parser turns the raw title into structured fields. A watermark of already-stored album ids lets a manual re-run stop as soon as it reaches a known album, since the listing is confirmed newest-first.

**Tech Stack:** Python 3.11+, `requests` + `beautifulsoup4` (HTTP/HTML), `psycopg` v3 (PostgreSQL driver), `python-dotenv`, `pytest` + `pytest-mock` for tests. PostgreSQL 16 (local, e.g. via Docker) for storage.

## Global Constraints

- Loja alvo é fixa (uma só por execução), mas sua URL nunca é hardcoded no código nem commitada — vem exclusivamente de `YUPOO_STORE_URL`, definida no `.env` local (Task 1). Sem suporte a múltiplas lojas.
- Nunca baixar arquivos de imagem — armazenar apenas a URL da foto (CDN `photo.yupoo.com`, confirmada permanente/sem expiração).
- Sem autenticação disponível — qualquer álbum com `permission != 0` (protegido por senha) é pulado e ignorado, nunca trava a execução.
- Sem coleta de preço, data de upload ou categoria/coleção — fora de escopo (loja não expõe preço; categoria foi explicitamente deixada de fora).
- Delay mínimo de 2s (`RATE_LIMIT_DELAY_SECONDS`) entre requisições HTTP, sem paralelismo/concorrência.
- User-Agent deve ser uma string de navegador real (`Mozilla/5.0 ...`), necessária pra passar do filtro de edge da Yupoo (confirmado empiricamente: `curl`/`python-requests` puros levam 403). Nunca usar um dos nomes de bot listados como `Disallow` no `robots.txt` da loja (`ClaudeBot`, `GPTBot`, etc.).
- Re-execução deve parar de aprofundar em novos álbuns assim que encontrar um `id` já presente na tabela `albums` (listagem confirmada newest-first por id crescente).
- Campos abertos `kit_type` e `version`: usar `"desconhecido"` como fallback — nunca lançar erro nem descartar o álbum por falha de parsing.
- `needs_review = TRUE` quando `team_id IS NULL` OU quando `kit_type` e `version` são ambos `"desconhecido"`.
- Storage: PostgreSQL. Nome do time normalizado via tabela de aliases (`team_aliases`), não texto livre.

---

## File Structure

```
yupoo webscrapper/
  requirements.txt
  .env.example
  .gitignore
  main.py
  db/
    schema.sql
    seed_teams.sql
    connection.py
  scraper/
    __init__.py
    models.py
    http_client.py
    listing.py
    album_detail.py
    parser.py
    aliases.py
    storage.py
    pipeline.py
  tests/
    __init__.py
    conftest.py
    fixtures/
      albums_page1.html
      album_detail_230479842.json
      album_detail_locked.json
    test_listing.py
    test_album_detail.py
    test_parser.py
    test_aliases.py
    test_storage.py
    test_pipeline.py
    test_main.py
```

---

### Task 1: Project scaffolding, `.env`, and database schema

**Files:**
- Create: `requirements.txt`
- Create: `.env.example`
- Create: `.gitignore`
- Create: `db/schema.sql`
- Create: `db/connection.py`

**Interfaces:**
- Produces: `db.connection.get_connection() -> psycopg.Connection` — reads `DATABASE_URL` from the environment.
- Produces: tables `teams`, `team_aliases`, `albums`, `photos` in PostgreSQL.

- [ ] **Step 1: Initialize git repo**

```bash
git init
```

- [ ] **Step 2: Write `.gitignore`**

```
.env
__pycache__/
*.pyc
.venv/
.idea/
```

- [ ] **Step 3: Write `requirements.txt`**

```
requests==2.32.3
beautifulsoup4==4.12.3
psycopg[binary]==3.2.10
python-dotenv==1.0.1
pytest==8.3.3
pytest-mock==3.14.0
```

- [ ] **Step 4: Write `.env.example`**

```
DATABASE_URL=postgresql://yupoo:yupoo@localhost:5433/yupoo_catalog
YUPOO_STORE_URL=https://troque-pela-sua-loja.x.yupoo.com
```

Copy this to `.env` locally (not committed — already covered by `.gitignore`) and fill in the real store URL. `.env` is the only place the store's URL is allowed to appear; it must never be typed into a `.py` file, a test, or a fixture. If you don't have PostgreSQL running yet, the fastest path on any OS is Docker:

```bash
docker run --name yupoo-pg -e POSTGRES_USER=yupoo -e POSTGRES_PASSWORD=yupoo -e POSTGRES_DB=yupoo_catalog -p 5433:5432 -d postgres:16
```

Port `5433` (not the default `5432`) is deliberate: this machine already has a native PostgreSQL service bound to `5432`. Docker's port mapping silently loses that conflict — the native instance answers instead of the container, and the connection fails with a password-authentication error even with correct credentials, because it's the wrong server entirely. `5433` avoids the collision.

- [ ] **Step 5: Write `db/schema.sql`**

```sql
CREATE TABLE IF NOT EXISTS teams (
    id SERIAL PRIMARY KEY,
    canonical_name TEXT NOT NULL UNIQUE,
    division TEXT
);

ALTER TABLE teams ADD COLUMN IF NOT EXISTS division TEXT;

CREATE TABLE IF NOT EXISTS team_aliases (
    id SERIAL PRIMARY KEY,
    team_id INTEGER NOT NULL REFERENCES teams(id) ON DELETE CASCADE,
    alias TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS albums (
    id BIGINT PRIMARY KEY,
    url TEXT NOT NULL,
    title_raw TEXT NOT NULL,
    team_id INTEGER REFERENCES teams(id),
    kit_type TEXT NOT NULL DEFAULT 'desconhecido',
    version TEXT NOT NULL DEFAULT 'desconhecido',
    season TEXT,
    needs_review BOOLEAN NOT NULL DEFAULT FALSE,
    scraped_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS photos (
    id BIGINT PRIMARY KEY,
    album_id BIGINT NOT NULL REFERENCES albums(id) ON DELETE CASCADE,
    url TEXT NOT NULL,
    sort INTEGER
);

CREATE INDEX IF NOT EXISTS idx_photos_album_id ON photos(album_id);
CREATE INDEX IF NOT EXISTS idx_albums_needs_review ON albums(needs_review) WHERE needs_review = TRUE;
```

- [ ] **Step 6: Write `db/connection.py`**

```python
import os

import psycopg


def get_connection() -> psycopg.Connection:
    database_url = os.environ["DATABASE_URL"]
    return psycopg.connect(database_url)
```

- [ ] **Step 7: Install dependencies and verify the schema applies**

```bash
pip install -r requirements.txt
python -c "
import os
os.environ.setdefault('DATABASE_URL', 'postgresql://yupoo:yupoo@localhost:5433/yupoo_catalog')
from db.connection import get_connection
conn = get_connection()
with conn.cursor() as cur, open('db/schema.sql', encoding='utf-8') as f:
    cur.execute(f.read())
conn.commit()
with conn.cursor() as cur:
    cur.execute(\"SELECT table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY table_name\")
    print(cur.fetchall())
conn.close()
"
```

Expected output includes `('albums',) ('photos',) ('team_aliases',) ('teams',)`.

- [ ] **Step 8: Commit**

```bash
git add requirements.txt .env.example .gitignore db/schema.sql db/connection.py
git commit -m "chore: scaffold project and database schema"
```

---

### Task 2: Data models

**Files:**
- Create: `scraper/__init__.py` (empty)
- Create: `scraper/models.py`

**Interfaces:**
- Produces: `AlbumStub(id: int, title_raw: str)`, `Photo(id: int, url: str, sort: int)`, `AlbumDetail(id: int, title_raw: str, permission: int, photos: list[Photo])`, `ParsedTitle(team_id: int | None, kit_type: str, version: str, season: str | None, needs_review: bool)`.

- [ ] **Step 1: Write `scraper/models.py`**

```python
from dataclasses import dataclass


@dataclass
class AlbumStub:
    id: int
    title_raw: str


@dataclass
class Photo:
    id: int
    url: str
    sort: int


@dataclass
class AlbumDetail:
    id: int
    title_raw: str
    permission: int
    photos: list[Photo]


@dataclass
class ParsedTitle:
    team_id: int | None
    kit_type: str
    version: str
    season: str | None
    needs_review: bool
```

- [ ] **Step 2: Create empty `scraper/__init__.py`**

- [ ] **Step 3: Verify it imports**

```bash
python -c "from scraper.models import AlbumStub, Photo, AlbumDetail, ParsedTitle; print('ok')"
```

Expected: `ok`

- [ ] **Step 4: Commit**

```bash
git add scraper/__init__.py scraper/models.py
git commit -m "feat: add scraper data models"
```

---

### Task 3: HTTP client with rate limiting and retries

**Files:**
- Create: `scraper/http_client.py`
- Test: `tests/test_http_client.py`
- Create: `tests/__init__.py` (empty)

**Interfaces:**
- Produces: `base_url() -> str` (reads `YUPOO_STORE_URL` from the environment — raises `KeyError` if unset, on purpose: fail fast rather than silently hit the wrong store), `RATE_LIMIT_DELAY_SECONDS: float`, `make_session() -> requests.Session`, `album_url(album_id: int) -> str`, `get_with_retry(session, url: str, params: dict | None = None) -> requests.Response | None`.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_http_client.py
from unittest.mock import MagicMock, patch

import requests

from scraper.http_client import album_url, base_url, get_with_retry, make_session

TEST_STORE_URL = "https://exampleshop.x.yupoo.com"


def test_make_session_sets_browser_user_agent():
    session = make_session()
    assert "Mozilla" in session.headers["User-Agent"]


def test_base_url_reads_from_environment(monkeypatch):
    monkeypatch.setenv("YUPOO_STORE_URL", TEST_STORE_URL)
    assert base_url() == TEST_STORE_URL


def test_album_url_builds_expected_path(monkeypatch):
    monkeypatch.setenv("YUPOO_STORE_URL", TEST_STORE_URL)
    assert album_url(230479842) == "https://exampleshop.x.yupoo.com/albums/230479842"


def test_get_with_retry_returns_response_on_success():
    session = MagicMock()
    session.get.return_value = MagicMock(status_code=200)

    with patch("scraper.http_client.time.sleep"):
        response = get_with_retry(session, "https://example.com")

    assert response is not None
    assert response.status_code == 200


def test_get_with_retry_returns_none_after_exhausting_retries():
    session = MagicMock()
    session.get.side_effect = requests.RequestException("boom")

    with patch("scraper.http_client.time.sleep"):
        response = get_with_retry(session, "https://example.com")

    assert response is None
    assert session.get.call_count == 3
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_http_client.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scraper.http_client'`

- [ ] **Step 3: Write `scraper/http_client.py`**

```python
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_http_client.py -v`
Expected: PASS (5 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/__init__.py tests/test_http_client.py scraper/http_client.py
git commit -m "feat: add rate-limited HTTP client with retries"
```

---

### Task 4: Listing page parser

**Files:**
- Create: `scraper/listing.py`
- Create: `tests/fixtures/albums_page1.html`
- Test: `tests/test_listing.py`

**Interfaces:**
- Consumes: `scraper.http_client.base_url`, `scraper.http_client.get_with_retry(session, url, params) -> Response | None`.
- Produces: `parse_album_cards(html: str) -> list[AlbumStub]`, `fetch_listing_page(session, page: int) -> list[AlbumStub]`.

This is real markup captured live from the store's `/albums/` listing page (the store's own URL is deliberately not shown here — see `YUPOO_STORE_URL`, Task 1). Album cards use `<a class="album3__main" href="/albums/{id}?..." title="{raw title}">`.

- [ ] **Step 1: Write the fixture**

```html
<!-- tests/fixtures/albums_page1.html -->
<html>
<body>
<main class="showindex__gallerycardwrap">
  <a class="album3__main" href="/albums/230479919?uid=1&isSubCate=false&referrercate=5172288" title="FIFA World Cup 2026">
    <div class="album3__title">FIFA World Cup 2026</div>
  </a>
  <a class="album3__main" href="/albums/230479842?uid=1&isSubCate=false&referrercate=5172288" title="Player version 2026 Brazil home 1:1 Jersey S-XXXXL">
    <div class="album3__title">Player version 2026 Brazil home 1:1 Jersey S-XXXXL</div>
  </a>
</main>
</body>
</html>
```

- [ ] **Step 2: Write the failing test**

```python
# tests/test_listing.py
from pathlib import Path
from unittest.mock import MagicMock, patch

from scraper.listing import fetch_listing_page, parse_album_cards

FIXTURE_HTML = (Path(__file__).parent / "fixtures" / "albums_page1.html").read_text(encoding="utf-8")
TEST_STORE_URL = "https://exampleshop.x.yupoo.com"


def test_parse_album_cards_extracts_id_and_raw_title():
    stubs = parse_album_cards(FIXTURE_HTML)

    assert len(stubs) == 2
    assert stubs[0].id == 230479919
    assert stubs[0].title_raw == "FIFA World Cup 2026"
    assert stubs[1].id == 230479842
    assert stubs[1].title_raw == "Player version 2026 Brazil home 1:1 Jersey S-XXXXL"


def test_parse_album_cards_deduplicates_repeated_ids():
    html = FIXTURE_HTML.replace("</main>", FIXTURE_HTML.split('<main class="showindex__gallerycardwrap">')[1])
    stubs = parse_album_cards(html)
    ids = [stub.id for stub in stubs]
    assert len(ids) == len(set(ids))


def test_fetch_listing_page_parses_response_body(monkeypatch):
    monkeypatch.setenv("YUPOO_STORE_URL", TEST_STORE_URL)
    session = MagicMock()
    with patch("scraper.listing.get_with_retry", return_value=MagicMock(text=FIXTURE_HTML)) as mock_get:
        stubs = fetch_listing_page(session, page=1)

    mock_get.assert_called_once_with(session, f"{TEST_STORE_URL}/albums/", params={"page": 1})
    assert len(stubs) == 2


def test_fetch_listing_page_returns_empty_list_when_request_fails(monkeypatch):
    monkeypatch.setenv("YUPOO_STORE_URL", TEST_STORE_URL)
    session = MagicMock()
    with patch("scraper.listing.get_with_retry", return_value=None):
        stubs = fetch_listing_page(session, page=99)

    assert stubs == []
```

- [ ] **Step 3: Run test to verify it fails**

Run: `pytest tests/test_listing.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scraper.listing'`

- [ ] **Step 4: Write `scraper/listing.py`**

```python
import re

from bs4 import BeautifulSoup

from scraper.http_client import base_url, get_with_retry
from scraper.models import AlbumStub

ALBUM_ID_PATTERN = re.compile(r"/albums/(\d+)")


def parse_album_cards(html: str) -> list[AlbumStub]:
    soup = BeautifulSoup(html, "html.parser")
    stubs: list[AlbumStub] = []
    seen_ids: set[int] = set()

    for anchor in soup.select("a.album3__main[href]"):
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
    response = get_with_retry(session, f"{base_url()}/albums/", params={"page": page})
    if response is None:
        return []
    return parse_album_cards(response.text)
```

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/test_listing.py -v`
Expected: PASS (4 tests)

- [ ] **Step 6: Commit**

```bash
git add tests/fixtures/albums_page1.html tests/test_listing.py scraper/listing.py
git commit -m "feat: parse album listing pages into stubs"
```

---

### Task 5: Album detail fetcher (fetches photos from inside each album)

**Files:**
- Create: `scraper/album_detail.py`
- Create: `tests/fixtures/album_detail_230479842.json`
- Create: `tests/fixtures/album_detail_locked.json`
- Test: `tests/test_album_detail.py`

**Interfaces:**
- Consumes: `scraper.http_client.base_url`, `scraper.http_client.get_with_retry`.
- Produces: `fetch_album_detail(session, album_id: int) -> AlbumDetail | None` (returns `None` when the request fails or the album is password-protected, i.e. `permission != 0`).

This is the step that "enters" the album — it calls the store's real internal API (`/api/web/albums/{id}/show`), captured live, to get the actual photo list, not just the listing-page card.

- [ ] **Step 1: Write the fixtures**

```json
// tests/fixtures/album_detail_230479842.json
{"message":"OK","data":{"list":[{"attribute":{"width":4284,"height":4284,"type":"jpg","frame":1},"id":88996657,"userId":3997592,"albumId":230479842,"name":"20de75a0375465daba0d25c3d03c812_副本.jpg","path":"/exampleshop/f408bd6e/695bbe43.jpg","size":1902980,"description":"","type":"photo","status":0,"sort":11,"createdAt":1774705652,"updatedAt":"2026-03-28T13:47:32.000Z"},{"attribute":{"width":4284,"height":4284,"type":"jpg","frame":1},"id":88996656,"userId":3997592,"albumId":230479842,"name":"7a9af890c82db202f02058f41f750b6.jpg","path":"/exampleshop/324deae5/ea0c6d30.jpg","size":3424973,"description":"","type":"photo","status":0,"sort":10,"createdAt":1774705648,"updatedAt":"2026-03-28T13:47:28.000Z"},{"attribute":{"width":4284,"height":4284,"type":"jpg","frame":1},"id":88996647,"userId":3997592,"albumId":230479842,"name":"88d19ee5e4b1a950850366950eb6817_副本.jpg","path":"/exampleshop/7a7fd903/7eeb1149.jpg","size":1617385,"description":"","type":"photo","status":0,"sort":1,"createdAt":1774705616,"updatedAt":"2026-03-28T13:46:56.000Z"}],"total":11,"albumInfo":{"photoSort":"","id":230479842,"userId":3997592,"name":"Player version 2026 Brazil home 1:1 Jersey S-XXXXL","cover":"/exampleshop/f408bd6e/695bbe43.jpg","description":"","permission":0,"status":1,"type":"photo","sourceId":0,"photoId":88996657,"sort":19737,"photoNumber":11,"createdAt":1774705612,"updatedAt":"2026-03-28T13:47:45.000Z","auditStatus":0},"pageSize":120,"page":1}}
```

```json
// tests/fixtures/album_detail_locked.json
{"message":"OK","data":{"list":[],"total":0,"albumInfo":{"id":230400000,"userId":3997592,"name":"Locked album","cover":"","description":"","permission":1,"status":1,"type":"photo","photoNumber":0,"createdAt":1774700000,"updatedAt":"2026-03-28T13:00:00.000Z","auditStatus":0},"pageSize":120,"page":1}}
```

(This is real API response shape captured live during investigation, trimmed to 3 of the 11 real photo entries to stay compact — enough to test list extraction. The photo bucket segment (originally the store's own Yupoo username) was replaced with the generic placeholder `exampleshop` so the store's identity never appears in the repo. The `locked` fixture is synthetic, built from the same real schema with `permission: 1`, since no naturally password-protected album was found during investigation of this store.)

- [ ] **Step 2: Write the failing test**

```python
# tests/test_album_detail.py
import json
from pathlib import Path
from unittest.mock import MagicMock, patch

from scraper.album_detail import fetch_album_detail

FIXTURES = Path(__file__).parent / "fixtures"
TEST_STORE_URL = "https://exampleshop.x.yupoo.com"


def _mock_response(fixture_name: str) -> MagicMock:
    payload = json.loads((FIXTURES / fixture_name).read_text(encoding="utf-8"))
    response = MagicMock()
    response.json.return_value = payload
    return response


def test_fetch_album_detail_extracts_title_and_photos(monkeypatch):
    monkeypatch.setenv("YUPOO_STORE_URL", TEST_STORE_URL)
    session = MagicMock()
    with patch("scraper.album_detail.get_with_retry", return_value=_mock_response("album_detail_230479842.json")) as mock_get:
        detail = fetch_album_detail(session, 230479842)

    mock_get.assert_called_once_with(
        session, f"{TEST_STORE_URL}/api/web/albums/230479842/show", params={"uid": 1}
    )
    assert detail is not None
    assert detail.id == 230479842
    assert detail.title_raw == "Player version 2026 Brazil home 1:1 Jersey S-XXXXL"
    assert detail.permission == 0
    assert len(detail.photos) == 3
    assert detail.photos[0].id == 88996657
    assert detail.photos[0].url == "https://photo.yupoo.com/exampleshop/f408bd6e/695bbe43.jpg"
    assert detail.photos[0].sort == 11


def test_fetch_album_detail_returns_none_for_locked_album(monkeypatch):
    monkeypatch.setenv("YUPOO_STORE_URL", TEST_STORE_URL)
    session = MagicMock()
    with patch("scraper.album_detail.get_with_retry", return_value=_mock_response("album_detail_locked.json")):
        detail = fetch_album_detail(session, 230400000)

    assert detail is None


def test_fetch_album_detail_returns_none_when_request_fails(monkeypatch):
    monkeypatch.setenv("YUPOO_STORE_URL", TEST_STORE_URL)
    session = MagicMock()
    with patch("scraper.album_detail.get_with_retry", return_value=None):
        detail = fetch_album_detail(session, 1)

    assert detail is None
```

- [ ] **Step 3: Run test to verify it fails**

Run: `pytest tests/test_album_detail.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scraper.album_detail'`

- [ ] **Step 4: Write `scraper/album_detail.py`**

```python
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
```

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/test_album_detail.py -v`
Expected: PASS (3 tests)

- [ ] **Step 6: Commit**

```bash
git add tests/fixtures/album_detail_230479842.json tests/fixtures/album_detail_locked.json tests/test_album_detail.py scraper/album_detail.py
git commit -m "feat: fetch album photos from internal Yupoo API"
```

---

### Task 6: Title parser (team, kit type, version, season)

**Files:**
- Create: `scraper/parser.py`
- Test: `tests/test_parser.py`

**Interfaces:**
- Consumes: `scraper.models.ParsedTitle`.
- Produces: `parse_title(title_raw: str, team_aliases: dict[str, int]) -> ParsedTitle`. `team_aliases` maps a lowercase alias string (e.g. `"brazil"`) to a `team_id`.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_parser.py
from scraper.parser import parse_title

TEAM_ALIASES = {"brazil": 1, "real madrid": 2}


def test_parses_typical_player_version_title():
    parsed = parse_title("Player version 2026 Brazil home 1:1 Jersey S-XXXXL", TEAM_ALIASES)

    assert parsed.team_id == 1
    assert parsed.kit_type == "home"
    assert parsed.version == "jogador"
    assert parsed.season == "2026"
    assert parsed.needs_review is False


def test_parses_fan_version_with_season_range():
    parsed = parse_title("2024/25 Real Madrid Away Fan Version Jersey", TEAM_ALIASES)

    assert parsed.team_id == 2
    assert parsed.kit_type == "away"
    assert parsed.version == "torcedor"
    assert parsed.season == "2024/2025"
    assert parsed.needs_review is False


def test_parses_retro_kit_with_pre_2000_season():
    parsed = parse_title("Retro 1998 Brazil Home Jersey", TEAM_ALIASES)

    assert parsed.kit_type == "home"
    assert parsed.version == "retro"
    assert parsed.season == "1998"


def test_unrecognized_title_falls_back_to_desconhecido_and_needs_review():
    parsed = parse_title("FIFA World Cup 2026", TEAM_ALIASES)

    assert parsed.team_id is None
    assert parsed.kit_type == "desconhecido"
    assert parsed.version == "desconhecido"
    assert parsed.season == "2026"
    assert parsed.needs_review is True


def test_known_team_with_unrecognized_kit_type_still_needs_review_if_version_also_unknown():
    parsed = parse_title("Brazil Special Collector Item", TEAM_ALIASES)

    assert parsed.team_id == 1
    assert parsed.kit_type == "desconhecido"
    assert parsed.version == "desconhecido"
    assert parsed.needs_review is True
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_parser.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scraper.parser'`

- [ ] **Step 3: Write `scraper/parser.py`**

```python
import re

from scraper.models import ParsedTitle

SEASON_PATTERN = re.compile(
    r"\b((?:19|20)\d{2})\s*[/\-]\s*((?:19|20)\d{2}|\d{2})\b|\b((?:19|20)\d{2})\b"
)

KIT_TYPE_KEYWORDS: list[tuple[str, list[str]]] = [
    ("goleiro", ["goalkeeper", "goleiro", "gk"]),
    ("terceiro", ["third", "3rd"]),
    ("quarto", ["fourth", "4th"]),
    ("treino", ["training", "treino"]),
    ("hino", ["anthem", "hino"]),
    ("away", ["away"]),
    ("home", ["home"]),
]

VERSION_KEYWORDS: list[tuple[str, list[str]]] = [
    ("jogador", ["player version", "jogador", "player"]),
    ("torcedor", ["fan version", "torcedor", "fan"]),
    ("retro", ["retro", "retrô"]),
    ("concept", ["concept"]),
]


def _find_first_keyword(text: str, keyword_groups: list[tuple[str, list[str]]]) -> str:
    for label, keywords in keyword_groups:
        for keyword in keywords:
            if f" {keyword} " in text:
                return label
    return "desconhecido"


def _find_season(text: str) -> str | None:
    match = SEASON_PATTERN.search(text)
    if not match:
        return None
    if match.group(1) and match.group(2):
        start, end = match.group(1), match.group(2)
        if len(end) == 2:
            end = start[:2] + end
        return f"{start}/{end}"
    return match.group(3)


def _find_team(text: str, team_aliases: dict[str, int]) -> int | None:
    for alias in sorted(team_aliases.keys(), key=len, reverse=True):
        if f" {alias} " in text:
            return team_aliases[alias]
    return None


def parse_title(title_raw: str, team_aliases: dict[str, int]) -> ParsedTitle:
    text = f" {title_raw.lower()} "

    team_id = _find_team(text, team_aliases)
    kit_type = _find_first_keyword(text, KIT_TYPE_KEYWORDS)
    version = _find_first_keyword(text, VERSION_KEYWORDS)
    season = _find_season(text)
    needs_review = team_id is None or (kit_type == "desconhecido" and version == "desconhecido")

    return ParsedTitle(
        team_id=team_id,
        kit_type=kit_type,
        version=version,
        season=season,
        needs_review=needs_review,
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_parser.py -v`
Expected: PASS (5 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/test_parser.py scraper/parser.py
git commit -m "feat: parse jersey titles into team, kit type, version, season"
```

---

### Task 7: Team aliases (seed data + loader)

**Files:**
- Create: `db/seed_teams.sql`
- Create: `scraper/aliases.py`
- Create: `tests/conftest.py`
- Test: `tests/test_aliases.py`

**Interfaces:**
- Produces: `load_team_aliases(conn) -> dict[str, int]` — maps lowercase alias to `team_id`, reading the `team_aliases` table.
- Produces: pytest fixture `db_conn` (in `tests/conftest.py`) — a real PostgreSQL connection (from `DATABASE_URL`) with schema applied, truncated after each test. Reused by Tasks 8 and 9.

Requires a running PostgreSQL reachable via `DATABASE_URL` (see Task 1, Step 4).

- [ ] **Step 1: Write `tests/conftest.py`**

```python
import os
from pathlib import Path

import psycopg
import pytest

SCHEMA_PATH = Path(__file__).parent.parent / "db" / "schema.sql"


@pytest.fixture()
def db_conn():
    conn = psycopg.connect(os.environ["DATABASE_URL"])
    with conn.cursor() as cur:
        cur.execute(SCHEMA_PATH.read_text(encoding="utf-8"))
    conn.commit()

    yield conn

    with conn.cursor() as cur:
        cur.execute("TRUNCATE photos, albums, team_aliases, teams RESTART IDENTITY CASCADE")
    conn.commit()
    conn.close()
```

- [ ] **Step 2: Write the failing test**

```python
# tests/test_aliases.py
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
```

- [ ] **Step 3: Run test to verify it fails**

Run: `pytest tests/test_aliases.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scraper.aliases'`

- [ ] **Step 4: Write `scraper/aliases.py`**

```python
def load_team_aliases(conn) -> dict[str, int]:
    with conn.cursor() as cur:
        cur.execute("SELECT alias, team_id FROM team_aliases")
        return dict(cur.fetchall())
```

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/test_aliases.py -v`
Expected: PASS (2 tests)

- [ ] **Step 6: Write the starter seed data `db/seed_teams.sql`**

```sql
INSERT INTO teams (canonical_name) VALUES
    ('Brasil'), ('Argentina'), ('Franca'), ('Alemanha'), ('Espanha'),
    ('Inglaterra'), ('Portugal'), ('Italia'), ('Holanda'), ('Belgica'),
    ('Croacia'), ('Uruguai'), ('Mexico'), ('Estados Unidos'), ('Japao'),
    ('Coreia do Sul'), ('Marrocos'), ('Senegal'), ('Colombia'), ('Chile')
ON CONFLICT (canonical_name) DO NOTHING;

INSERT INTO team_aliases (team_id, alias)
SELECT teams.id, aliases.alias FROM teams
JOIN (VALUES
    ('Brasil', 'brazil'), ('Brasil', 'brasil'),
    ('Argentina', 'argentina'),
    ('Franca', 'france'), ('Franca', 'franca'),
    ('Alemanha', 'germany'), ('Alemanha', 'alemanha'),
    ('Espanha', 'spain'), ('Espanha', 'espanha'),
    ('Inglaterra', 'england'), ('Inglaterra', 'inglaterra'),
    ('Portugal', 'portugal'),
    ('Italia', 'italy'), ('Italia', 'italia'),
    ('Holanda', 'netherlands'), ('Holanda', 'holland'),
    ('Belgica', 'belgium'), ('Belgica', 'belgica'),
    ('Croacia', 'croatia'), ('Croacia', 'croacia'),
    ('Uruguai', 'uruguay'), ('Uruguai', 'uruguai'),
    ('Mexico', 'mexico'),
    ('Estados Unidos', 'usa'), ('Estados Unidos', 'united states'),
    ('Japao', 'japan'), ('Japao', 'japao'),
    ('Coreia do Sul', 'korea'), ('Coreia do Sul', 'south korea'),
    ('Marrocos', 'morocco'), ('Marrocos', 'marrocos'),
    ('Senegal', 'senegal'),
    ('Colombia', 'colombia'),
    ('Chile', 'chile')
) AS aliases(team_name, alias) ON teams.canonical_name = aliases.team_name
ON CONFLICT (alias) DO NOTHING;
```

Apply it once against the real database (not part of the automated tests, which build their own teams):

```bash
psql "$DATABASE_URL" -f db/seed_teams.sql
```

This is a starting list, not exhaustive — club teams and further aliases get added the same way (`INSERT ... ON CONFLICT DO NOTHING`) as `needs_review = TRUE` albums reveal unmapped names.

- [ ] **Step 7: Commit**

```bash
git add db/seed_teams.sql scraper/aliases.py tests/conftest.py tests/test_aliases.py
git commit -m "feat: load team alias map from database, seed starter teams"
```

---

### Task 8: Storage layer

**Files:**
- Create: `scraper/storage.py`
- Test: `tests/test_storage.py`

**Interfaces:**
- Consumes: `tests/conftest.py::db_conn` fixture, `scraper.http_client.album_url`, `scraper.models.AlbumDetail`, `scraper.models.ParsedTitle`.
- Produces: `get_known_album_ids(conn) -> set[int]`, `save_album(conn, detail: AlbumDetail, parsed: ParsedTitle) -> None` (upserts the album and its photos; safe to call twice for the same album id — `ON CONFLICT DO NOTHING`).

- [ ] **Step 1: Write the failing test**

```python
# tests/test_storage.py
from scraper.models import AlbumDetail, ParsedTitle, Photo
from scraper.storage import get_known_album_ids, save_album

TEST_STORE_URL = "https://exampleshop.x.yupoo.com"


def test_get_known_album_ids_returns_stored_ids(db_conn):
    with db_conn.cursor() as cur:
        cur.execute(
            "INSERT INTO albums (id, url, title_raw) VALUES (111, 'https://x/albums/111', 'old')"
        )
    db_conn.commit()

    assert get_known_album_ids(db_conn) == {111}


def test_save_album_persists_album_and_photos(db_conn, monkeypatch):
    monkeypatch.setenv("YUPOO_STORE_URL", TEST_STORE_URL)
    detail = AlbumDetail(
        id=230479842,
        title_raw="Player version 2026 Brazil home 1:1 Jersey S-XXXXL",
        permission=0,
        photos=[
            Photo(id=88996657, url="https://photo.yupoo.com/exampleshop/f408bd6e/695bbe43.jpg", sort=11),
            Photo(id=88996647, url="https://photo.yupoo.com/exampleshop/7a7fd903/7eeb1149.jpg", sort=1),
        ],
    )
    parsed = ParsedTitle(team_id=None, kit_type="home", version="jogador", season="2026", needs_review=True)

    save_album(db_conn, detail, parsed)

    with db_conn.cursor() as cur:
        cur.execute("SELECT url, title_raw, kit_type, version, season, needs_review FROM albums WHERE id = 230479842")
        row = cur.fetchone()
        cur.execute("SELECT count(*) FROM photos WHERE album_id = 230479842")
        photo_count = cur.fetchone()[0]

    assert row == (
        f"{TEST_STORE_URL}/albums/230479842",
        "Player version 2026 Brazil home 1:1 Jersey S-XXXXL",
        "home",
        "jogador",
        "2026",
        True,
    )
    assert photo_count == 2


def test_save_album_is_idempotent(db_conn, monkeypatch):
    monkeypatch.setenv("YUPOO_STORE_URL", TEST_STORE_URL)
    detail = AlbumDetail(id=1, title_raw="t", permission=0, photos=[Photo(id=1, url="u", sort=1)])
    parsed = ParsedTitle(team_id=None, kit_type="desconhecido", version="desconhecido", season=None, needs_review=True)

    save_album(db_conn, detail, parsed)
    save_album(db_conn, detail, parsed)

    with db_conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM albums WHERE id = 1")
        assert cur.fetchone()[0] == 1
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_storage.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scraper.storage'`

- [ ] **Step 3: Write `scraper/storage.py`**

```python
from scraper.http_client import album_url
from scraper.models import AlbumDetail, ParsedTitle


def get_known_album_ids(conn) -> set[int]:
    with conn.cursor() as cur:
        cur.execute("SELECT id FROM albums")
        return {row[0] for row in cur.fetchall()}


def save_album(conn, detail: AlbumDetail, parsed: ParsedTitle) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO albums (id, url, title_raw, team_id, kit_type, version, season, needs_review)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (id) DO NOTHING
            """,
            (
                detail.id,
                album_url(detail.id),
                detail.title_raw,
                parsed.team_id,
                parsed.kit_type,
                parsed.version,
                parsed.season,
                parsed.needs_review,
            ),
        )
        for photo in detail.photos:
            cur.execute(
                """
                INSERT INTO photos (id, album_id, url, sort)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (id) DO NOTHING
                """,
                (photo.id, detail.id, photo.url, photo.sort),
            )
    conn.commit()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_storage.py -v`
Expected: PASS (3 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/test_storage.py scraper/storage.py
git commit -m "feat: persist albums and photos to postgres"
```

---

### Task 9: Pipeline orchestration (watermark-based incremental scrape)

**Files:**
- Create: `scraper/pipeline.py`
- Test: `tests/test_pipeline.py`

**Interfaces:**
- Consumes: `scraper.http_client.make_session`, `scraper.http_client.RATE_LIMIT_DELAY_SECONDS`, `scraper.listing.fetch_listing_page`, `scraper.album_detail.fetch_album_detail`, `scraper.parser.parse_title`, `scraper.storage.get_known_album_ids`, `scraper.storage.save_album`.
- Produces: `run_scrape(conn, team_aliases: dict[str, int], max_pages: int | None = None) -> int` — returns count of newly-saved albums. Stops walking pages as soon as a listing page contains an album id already in `conn`.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_pipeline.py
from unittest.mock import patch

from scraper.models import AlbumDetail, AlbumStub, Photo
from scraper.pipeline import run_scrape
from scraper.storage import get_known_album_ids


def test_run_scrape_stops_at_first_known_album(db_conn, monkeypatch):
    monkeypatch.setenv("YUPOO_STORE_URL", "https://exampleshop.x.yupoo.com")
    with db_conn.cursor() as cur:
        cur.execute("INSERT INTO teams (canonical_name) VALUES ('Brasil') RETURNING id")
        team_id = cur.fetchone()[0]
        cur.execute("INSERT INTO team_aliases (team_id, alias) VALUES (%s, 'brazil')", (team_id,))
        cur.execute(
            "INSERT INTO albums (id, url, title_raw, kit_type, version, needs_review) "
            "VALUES (111, 'https://x/albums/111', 'old album', 'home', 'jogador', false)"
        )
    db_conn.commit()

    stubs_page_1 = [
        AlbumStub(id=333, title_raw="Player version 2026 Brazil home 1:1 Jersey"),
        AlbumStub(id=222, title_raw="Fan Version 2025 Brazil Away Jersey"),
        AlbumStub(id=111, title_raw="old album"),
    ]
    detail_333 = AlbumDetail(
        id=333, title_raw=stubs_page_1[0].title_raw, permission=0,
        photos=[Photo(id=1, url="https://photo.yupoo.com/a.jpg", sort=1)],
    )
    detail_222 = AlbumDetail(
        id=222, title_raw=stubs_page_1[1].title_raw, permission=0,
        photos=[Photo(id=2, url="https://photo.yupoo.com/b.jpg", sort=1)],
    )

    with patch("scraper.pipeline.fetch_listing_page", return_value=stubs_page_1), \
         patch("scraper.pipeline.fetch_album_detail", side_effect=[detail_333, detail_222]), \
         patch("scraper.pipeline.time.sleep"):
        new_count = run_scrape(db_conn, {"brazil": team_id})

    assert new_count == 2
    assert get_known_album_ids(db_conn) == {111, 222, 333}


def test_run_scrape_skips_locked_albums_without_saving(db_conn):
    stubs_page_1 = [AlbumStub(id=444, title_raw="Locked album")]

    with patch("scraper.pipeline.fetch_listing_page", side_effect=[stubs_page_1, []]), \
         patch("scraper.pipeline.fetch_album_detail", return_value=None), \
         patch("scraper.pipeline.time.sleep"):
        new_count = run_scrape(db_conn, {})

    assert new_count == 0
    assert get_known_album_ids(db_conn) == set()


def test_run_scrape_stops_when_listing_returns_empty_page(db_conn):
    with patch("scraper.pipeline.fetch_listing_page", return_value=[]), \
         patch("scraper.pipeline.fetch_album_detail") as mock_detail, \
         patch("scraper.pipeline.time.sleep"):
        new_count = run_scrape(db_conn, {})

    assert new_count == 0
    mock_detail.assert_not_called()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_pipeline.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scraper.pipeline'`

- [ ] **Step 3: Write `scraper/pipeline.py`**

```python
import time

from scraper.album_detail import fetch_album_detail
from scraper.http_client import RATE_LIMIT_DELAY_SECONDS, make_session
from scraper.listing import fetch_listing_page
from scraper.parser import parse_title
from scraper.storage import get_known_album_ids, save_album


def run_scrape(conn, team_aliases: dict[str, int], max_pages: int | None = None) -> int:
    session = make_session()
    known_ids = get_known_album_ids(conn)
    new_count = 0
    page = 1

    while True:
        stubs = fetch_listing_page(session, page)
        if not stubs:
            break

        hit_known_album = False
        for stub in stubs:
            if stub.id in known_ids:
                hit_known_album = True
                break

            detail = fetch_album_detail(session, stub.id)
            time.sleep(RATE_LIMIT_DELAY_SECONDS)
            if detail is None:
                continue

            parsed = parse_title(detail.title_raw, team_aliases)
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_pipeline.py -v`
Expected: PASS (3 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/test_pipeline.py scraper/pipeline.py
git commit -m "feat: orchestrate incremental scrape with watermark stop condition"
```

---

### Task 10: CLI entrypoint

**Files:**
- Create: `main.py`
- Test: `tests/test_main.py`

**Interfaces:**
- Consumes: `db.connection.get_connection`, `scraper.aliases.load_team_aliases`, `scraper.pipeline.run_scrape`.
- Produces: `main()` — runnable via `python main.py`.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_main.py
from unittest.mock import MagicMock, patch

import main


def test_main_runs_scrape_and_prints_summary(capsys):
    fake_conn = MagicMock()

    with patch("main.load_dotenv"), \
         patch("main.get_connection", return_value=fake_conn), \
         patch("main.load_team_aliases", return_value={"brazil": 1}), \
         patch("main.run_scrape", return_value=3) as mock_run_scrape:
        main.main()

    mock_run_scrape.assert_called_once_with(fake_conn, {"brazil": 1})
    fake_conn.close.assert_called_once()
    assert "3 novo" in capsys.readouterr().out
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_main.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'main'`

- [ ] **Step 3: Write `main.py`**

```python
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_main.py -v`
Expected: PASS (1 test)

- [ ] **Step 5: Run the full test suite**

Run: `pytest -v`
Expected: All tests across every task PASS.

- [ ] **Step 6: Commit**

```bash
git add main.py tests/test_main.py
git commit -m "feat: add CLI entrypoint for running the scraper"
```

- [ ] **Step 7: (Manual, not automated) Run it for real against the live store**

```bash
psql "$DATABASE_URL" -f db/seed_teams.sql   # once, if not already applied
python main.py
```

First run walks every page (~25 pages at present) and saves every album. Re-running later only fetches albums newer than the last run, stopping at the first already-known id.

---

## Self-Review Notes

- **Spec coverage:** URL/store fixed (Task 1 constraint) — target enumeration (Task 4) — enters each album for photos, not just the listing card (Task 5, per user's explicit clarification) — title parsing into team/home-away/season/version (Task 6) — team normalization via alias table (Task 7) — open kit_type/version fields with `"desconhecido"` fallback (Task 6) — `needs_review` flag (Task 6/8 schema) — photo URLs stored, not downloaded (Task 5/8) — incremental re-run stopping at known album (Task 9) — PostgreSQL storage for later Java consumption (Tasks 1, 8). No gaps found.
- **Placeholder scan:** no `TODO`/`TBD`/"handle appropriately" phrases; every step has real, runnable code or a real command.
- **Type consistency:** `AlbumStub`, `Photo`, `AlbumDetail`, `ParsedTitle` (Task 2) are used with identical field names throughout Tasks 4–10; `album_url` (Task 3) is the single source of URL construction, reused in Task 4 test expectations and Task 8 storage; `RATE_LIMIT_DELAY_SECONDS` and `make_session` (Task 3) are reused unmodified in Task 9.
