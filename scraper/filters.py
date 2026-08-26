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
