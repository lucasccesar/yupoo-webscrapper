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
    garment: str
    age_group: str
    needs_review: bool
