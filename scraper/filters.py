EXCLUDED_KEYWORDS = [
    "nba",
    "nbb",
    "nfl",
    "mlb",
    "nhl",
    "f1",
    "t-shirt",
    "tshirt",
    "casual",
]


def is_excluded_title(title_raw: str) -> bool:
    text = f" {title_raw.lower()} "
    return any(f" {keyword} " in text for keyword in EXCLUDED_KEYWORDS)


def is_low_signal_album(photo_count: int, team_id: int | None) -> bool:
    # Um álbum com só 1 foto e nenhum Time reconhecido normalmente não é
    # uma camisa de verdade — costuma ser banner de coleção/campeonato
    # (ex.: "FIFA World Cup 2026" com 2 fotos) que entrou na Loja junto
    # com os álbuns reais. Uma camisa de verdade tem Time identificável
    # mesmo com poucas fotos, então isso raramente descarta item legítimo.
    return photo_count == 1 and team_id is None
