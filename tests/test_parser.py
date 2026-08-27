from scraper.parser import parse_title

TEAM_ALIASES = {"brazil": 1, "real madrid": 2, "arsenal": 3, "atlético madrid": 4, "porto": 5}


def test_parses_typical_player_version_title():
    parsed = parse_title("Player version 2026 Brazil home 1:1 Jersey S-XXXXL", TEAM_ALIASES)

    assert parsed.team_id == 1
    assert parsed.kit_type == "home"
    assert parsed.version == "jogador"
    assert parsed.season == "2026"
    assert parsed.garment == "camisa"
    assert parsed.needs_review is False


def test_parses_shorts():
    parsed = parse_title("2026 Brazil Home Shorts S-XXL", TEAM_ALIASES)

    assert parsed.garment == "shorts"


def test_parses_windbreaker():
    parsed = parse_title("2026 Real Madrid Windbreaker Jacket S-XXL", TEAM_ALIASES)

    assert parsed.garment == "corta-vento"


def test_parses_long_sleeve_with_player_version():
    parsed = parse_title("Long-sleeved 2026 Brazil home jersey, Player Version S-XXXXL", TEAM_ALIASES)

    assert parsed.garment == "manga longa"
    assert parsed.version == "jogador"


def test_retro_jersey_defaults_to_camisa_garment():
    parsed = parse_title("Retro 1998 Brazil Home Jersey", TEAM_ALIASES)

    assert parsed.garment == "camisa"


def test_plain_jersey_with_no_version_wording_defaults_to_torcedor():
    parsed = parse_title("2026/27 Arsenal Home Jersey S-XXXXL", TEAM_ALIASES)

    assert parsed.version == "torcedor"


def test_retro_with_no_version_wording_defaults_to_torcedor():
    parsed = parse_title("Retro 1998 Brazil Home Jersey", TEAM_ALIASES)

    assert parsed.version == "torcedor"


def test_retro_with_explicit_fan_version_is_torcedor():
    parsed = parse_title("Retro Fan Version 1998 Brazil Home Jersey", TEAM_ALIASES)

    assert parsed.version == "torcedor"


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
    assert parsed.season == "1998"


def test_unrecognized_title_falls_back_to_special_and_torcedor_but_still_needs_review():
    parsed = parse_title("FIFA World Cup 2026", TEAM_ALIASES)

    assert parsed.team_id is None
    assert parsed.kit_type == "special"
    assert parsed.version == "torcedor"
    assert parsed.season == "2026"
    assert parsed.needs_review is True


def test_known_team_with_no_kit_type_wording_defaults_to_special_and_does_not_need_review():
    parsed = parse_title("Brazil Collector Item", TEAM_ALIASES)

    assert parsed.team_id == 1
    assert parsed.kit_type == "special"
    assert parsed.version == "torcedor"
    assert parsed.needs_review is False


def test_needs_review_is_driven_only_by_team_now():
    # kit_type/version/garment/age_group all have confident defaults now, so
    # the only thing left that can make an album need review is a missing team
    parsed = parse_title("Something with no team at all", TEAM_ALIASES)

    assert parsed.team_id is None
    assert parsed.needs_review is True


def test_parses_players_edition_with_roman_numeral_kit_and_pants_garment():
    parsed = parse_title("Players Edition 2024/25 Arsenal III Pants S-XXL", TEAM_ALIASES)

    assert parsed.team_id == 3
    assert parsed.kit_type == "terceiro"
    assert parsed.version == "jogador"
    assert parsed.garment == "calça"
    assert parsed.season == "2024/2025"


def test_parses_two_digit_season_with_slash():
    parsed = parse_title("20/21 Windbreaker Arsenal Red S-XXL", TEAM_ALIASES)

    assert parsed.season == "2020/2021"
    assert parsed.garment == "corta-vento"


def test_parses_two_digit_season_with_dash_and_kids_flag():
    parsed = parse_title("Kids 2025/26 Arsenal Away Kit Sizes 16-28", TEAM_ALIASES)

    assert parsed.season == "2025/2026"
    assert parsed.kit_type == "away"
    assert parsed.age_group == "infantil"


def test_parses_full_real_example_with_long_sleeve_and_dash_season():
    parsed = parse_title(
        "25-26 Arsenal Home Long Sleeve Kit Player Version Shirt AAAAJIN Wholesale Yupoo",
        TEAM_ALIASES,
    )

    assert parsed.season == "2025/2026"
    assert parsed.kit_type == "home"
    assert parsed.version == "jogador"
    assert parsed.garment == "manga longa"
    assert parsed.age_group == "adulto"


def test_old_two_digit_season_pivots_to_1900s():
    parsed = parse_title("98/99 Brazil Retro Home Jersey", TEAM_ALIASES)

    assert parsed.season == "1998/1999"


def test_team_matches_when_season_is_glued_directly_to_the_alias():
    parsed = parse_title("23/24PSG Home Jersey S-XXL", {"psg": 6})

    assert parsed.team_id == 6


def test_team_matches_when_alias_is_glued_directly_to_the_season():
    parsed = parse_title("Retro AC2006/07 Home S-XXL", {"ac": 7})

    assert parsed.team_id == 7


def test_team_matches_with_possessive_apostrophe_glued_to_it():
    parsed = parse_title("22/23 player version Arsenal's third away S-XXL", {"arsenal": 8})

    assert parsed.team_id == 8


def test_team_matches_with_comma_glued_to_it():
    parsed = parse_title("Retro 19/20 Inter, 3rd away, black", {"inter": 9})

    assert parsed.team_id == 9


def test_alias_with_apostrophe_still_matches_its_own_punctuation():
    parsed = parse_title(
        "Retro 1994/95 Newell's Old Boys Home Jersey S-XXL", {"newell's old boys": 10}
    )

    assert parsed.team_id == 10


def test_team_matches_when_title_has_a_literal_html_entity():
    parsed = parse_title(
        "Retro 1994/95 Newell&#x27;s Old Boys Home Jersey S-XXL",
        {"newell's old boys": 11},
    )

    assert parsed.team_id == 11


def test_team_matches_when_alias_is_glued_in_camel_case():
    parsed = parse_title("22/23 Long sleeve shirtVenezia away S-XXL", {"venezia": 12})

    assert parsed.team_id == 12


def test_team_matches_when_stylized_unicode_text_is_glued_to_it():
    parsed = parse_title(
        "Player Edition 2024/25 Real Madrid𝙂𝙐𝘾𝘾𝙄 GC Joint Edition S-XXXXL",
        {"real madrid": 13},
    )

    assert parsed.team_id == 13


def test_team_matches_regardless_of_accent_on_either_side():
    # alias in the dict is accented ("atlético madrid"); seller's title isn't
    parsed = parse_title("Retro Atletico Madrid 1998/99 Away Jersey S-XXL", TEAM_ALIASES)

    assert parsed.team_id == 4


def test_special_edition_kit_type():
    parsed = parse_title("2026/27 Porto Special Edition Blue Jersey S-XXXXL", TEAM_ALIASES)

    assert parsed.kit_type == "special"
    assert parsed.needs_review is False


def test_centenary_edition_is_special_kit_type():
    parsed = parse_title("2026/27 Arsenal Centenary Edition Jersey S-XXXXL", TEAM_ALIASES)

    assert parsed.kit_type == "special"
