import html
import re
import unicodedata

from scraper.models import ParsedTitle

# Três formatos de temporada: ano cheio + ano cheio/2-dígitos ("2024/25"),
# 2-dígitos/2-dígitos ("20/21", "25-26"), e ano cheio isolado ("2026").
SEASON_PATTERN = re.compile(
    r"\b((?:19|20)\d{2})\s*[/\-]\s*((?:19|20)\d{2}|\d{2})\b"
    r"|\b(\d{2})\s*[/\-]\s*(\d{2})\b"
    r"|\b((?:19|20)\d{2})\b"
)

# Fallback é "special": qualquer título que não bata com nenhuma categoria
# conhecida (home/away/goleiro/treino/...) é, na prática, algum tipo de
# edição/variante especial — mesma lógica de Peça/Versão/Faixa Etária.
KIT_TYPE_KEYWORDS: list[tuple[str, list[str]]] = [
    ("goleiro", ["goalkeeper", "goleiro", "gk"]),
    ("terceiro", ["third", "3rd", "iii"]),
    ("quarto", ["fourth", "4th", "iv"]),
    ("special", ["special edition", "special", "centenary edition", "centenary"]),
    ("treino", ["training", "treino"]),
    ("hino", ["anthem", "hino"]),
    ("away", ["away"]),
    ("home", ["home"]),
]

# "Retro" não é um valor de Versão próprio — um item retrô ainda é jogador
# ou torcedor (a mesma regra abaixo decide qual, olhando as outras palavras
# do título). O fato de ser retrô já fica implícito na Temporada (um ano
# antigo). Fallback é "torcedor": só vira "jogador" quando o título cita
# explicitamente uma das palavras-chave abaixo; na ausência delas, assume-se
# torcedor.
VERSION_KEYWORDS: list[tuple[str, list[str]]] = [
    ("jogador", ["player version", "players edition", "jogador", "player", "players"]),
    ("torcedor", ["fan version", "torcedor", "fan"]),
    ("concept", ["concept"]),
]

# Peça do vestuário sendo anunciada — não confundir com Tipo (home/away/...)
# nem Versão (jogador/torcedor/...), que continuam se aplicando independente
# da peça. Fallback é "camisa" (não "desconhecido"): a esmagadora maioria dos
# títulos não escreve a palavra "jersey"/"camisa" explicitamente, então tratar
# a ausência de shorts/corta-vento/manga longa/calça como "é uma camisa" é o
# valor correto na prática, não um chute.
GARMENT_KEYWORDS: list[tuple[str, list[str]]] = [
    ("manga longa", ["long sleeve", "long-sleeve", "long sleeved", "long-sleeved", "manga longa"]),
    ("shorts", ["shorts"]),
    ("calça", ["pants", "trousers", "calça", "calca"]),
    ("corta-vento", ["windbreaker", "wind breaker", "corta-vento"]),
]

# Faixa etária. Fallback "adulto" pelo mesmo motivo do Peça: é a esmagadora
# maioria e o título quase nunca diz "adult" explicitamente, só sinaliza a
# exceção ("Kids").
AGE_GROUP_KEYWORDS: list[tuple[str, list[str]]] = [
    ("infantil", ["kids", "kid", "youth", "infantil", "juvenil"]),
]


def _find_first_keyword(
    text: str, keyword_groups: list[tuple[str, list[str]]], default: str = "desconhecido"
) -> str:
    for label, keywords in keyword_groups:
        for keyword in keywords:
            if f" {keyword} " in text:
                return label
    return default


def _expand_two_digit_year(yy: str) -> str:
    # Pivô comum pra temporadas escritas só com 2 dígitos: "00"-"30" vira
    # 20XX, "31"-"99" vira 19XX (cobre tanto "20/21" quanto retrôs "98/99").
    return ("19" if int(yy) > 30 else "20") + yy


def _find_season(text: str) -> str | None:
    match = SEASON_PATTERN.search(text)
    if not match:
        return None

    if match.group(1) and match.group(2):
        start, end = match.group(1), match.group(2)
        if len(end) == 2:
            end = start[:2] + end
        return f"{start}/{end}"

    if match.group(3) and match.group(4):
        start = _expand_two_digit_year(match.group(3))
        end = _expand_two_digit_year(match.group(4))
        return f"{start}/{end}"

    return match.group(5)


def _strip_accents(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in normalized if not unicodedata.combining(ch))


# Bloco Unicode "Mathematical Alphanumeric Symbols", usado por vendedores
# pra deixar parte do título em negrito/estilizado (ex.: "Real Madrid𝙂𝙐𝘾𝘾𝙄").
# Alfanumérico normal colado direto nele, sem espaço, quebra o casamento.
_STYLIZED_UNICODE_PATTERN = re.compile(r"[\U0001D400-\U0001D7FF]+")


def _find_team(title_raw: str, team_aliases: dict[str, int]) -> int | None:
    # Alguns títulos guardam entidade HTML literal em vez do caractere (ex.:
    # "Newell&#x27;s Old Boys" em vez de "Newell's Old Boys").
    text = html.unescape(title_raw)
    # Nome de time colado em CamelCase sem espaço (ex.: "shirtVenezia",
    # "VeniceFC") — insere espaço na transição minúscula->maiúscula.
    text = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", text)
    # Texto estilizado (negrito unicode) colado direto no nome do time.
    text = _STYLIZED_UNICODE_PATTERN.sub(" ", text)
    text = f" {text.lower()} "

    # Vendedores frequentemente digitam nome de time sem acento (ex.:
    # "Atletico Madrid"), mesmo quando o apelido cadastrado tem acento
    # ("Atlético Madrid"). Compara as duas versões sem acento.
    normalized_text = _strip_accents(text)
    # Muitos títulos colam a temporada direto no nome do time sem espaço
    # (ex.: "23/24PSG", "AC2006/07", "PSG13/14"). Sem isso, o alias nunca
    # bateria mesmo estando cadastrado, porque a checagem abaixo exige
    # espaço nos dois lados.
    normalized_text = re.sub(r"(?<=[0-9])(?=[a-z])", " ", normalized_text)
    normalized_text = re.sub(r"(?<=[a-z])(?=[0-9])", " ", normalized_text)
    # Apóstrofo/vírgula colados no nome do time (ex.: "Arsenal's third",
    # "Inter, 3rd") também quebram a exigência de espaço nos dois lados.
    # Tratados como espaço nos dois lados da comparação, então um apelido
    # que já tem apóstrofo (ex.: "newell's old boys") continua batendo.
    normalized_text = re.sub(r"[',]", " ", normalized_text)
    normalized_text = re.sub(r"\s+", " ", normalized_text)
    for alias in sorted(team_aliases.keys(), key=len, reverse=True):
        normalized_alias = re.sub(r"\s+", " ", re.sub(r"[',]", " ", _strip_accents(alias))).strip()
        if f" {normalized_alias} " in normalized_text:
            return team_aliases[alias]
    return None


def _find_garment(text: str) -> str:
    for label, keywords in GARMENT_KEYWORDS:
        for keyword in keywords:
            if f" {keyword} " in text:
                return label
    return "camisa"


def _find_age_group(text: str) -> str:
    for label, keywords in AGE_GROUP_KEYWORDS:
        for keyword in keywords:
            if f" {keyword} " in text:
                return label
    return "adulto"


def parse_title(title_raw: str, team_aliases: dict[str, int]) -> ParsedTitle:
    text = f" {title_raw.lower()} "

    team_id = _find_team(title_raw, team_aliases)
    kit_type = _find_first_keyword(text, KIT_TYPE_KEYWORDS, default="special")
    version = _find_first_keyword(text, VERSION_KEYWORDS, default="torcedor")
    season = _find_season(text)
    garment = _find_garment(text)
    age_group = _find_age_group(text)
    # Time é a única coisa sem um fallback confiante — todo o resto (Tipo,
    # Versão, Peça, Faixa Etária) sempre resolve pra um valor plausível.
    needs_review = team_id is None

    return ParsedTitle(
        team_id=team_id,
        kit_type=kit_type,
        version=version,
        season=season,
        garment=garment,
        age_group=age_group,
        needs_review=needs_review,
    )
