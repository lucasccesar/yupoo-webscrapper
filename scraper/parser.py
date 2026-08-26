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

# Peça do vestuário sendo anunciada — não confundir com Tipo (home/away/...)
# nem Versão (jogador/torcedor/...), que continuam se aplicando independente
# da peça. Fallback é "camisa" (não "desconhecido"): a esmagadora maioria dos
# títulos não escreve a palavra "jersey"/"camisa" explicitamente, então tratar
# a ausência de shorts/corta-vento/manga longa como "é uma camisa" é o valor
# correto na prática, não um chute.
GARMENT_KEYWORDS: list[tuple[str, list[str]]] = [
    ("manga longa", ["long sleeve", "long-sleeve", "long sleeved", "long-sleeved", "manga longa"]),
    ("shorts", ["shorts"]),
    ("corta-vento", ["windbreaker", "wind breaker", "corta-vento"]),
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


def _find_garment(text: str) -> str:
    for label, keywords in GARMENT_KEYWORDS:
        for keyword in keywords:
            if f" {keyword} " in text:
                return label
    return "camisa"


def parse_title(title_raw: str, team_aliases: dict[str, int]) -> ParsedTitle:
    text = f" {title_raw.lower()} "

    team_id = _find_team(text, team_aliases)
    kit_type = _find_first_keyword(text, KIT_TYPE_KEYWORDS)
    version = _find_first_keyword(text, VERSION_KEYWORDS)
    season = _find_season(text)
    garment = _find_garment(text)
    needs_review = team_id is None or (kit_type == "desconhecido" and version == "desconhecido")

    return ParsedTitle(
        team_id=team_id,
        kit_type=kit_type,
        version=version,
        season=season,
        garment=garment,
        needs_review=needs_review,
    )
