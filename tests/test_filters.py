from scraper.filters import is_excluded_title, is_low_signal_album


def test_excludes_other_sports_leagues():
    assert is_excluded_title("2026 Lakers NBA Jersey S-XXL") is True
    assert is_excluded_title("Flamengo Basquete NBB Jersey S-XXL") is True
    assert is_excluded_title("2026 Cowboys NFL Jersey S-XXL") is True
    assert is_excluded_title("2026 Yankees MLB Jersey S-XXL") is True
    assert is_excluded_title("2026 Rangers NHL Jersey S-XXL") is True
    assert is_excluded_title("Red Bull F1 Racing Jersey S-XXL") is True


def test_excludes_casual_tshirts():
    assert is_excluded_title("Casual Brazil T-Shirt S-XXL") is True
    assert is_excluded_title("2026 Real Madrid Tshirt Casual S-XXL") is True


def test_does_not_exclude_regular_football_jersey():
    assert is_excluded_title("Player version 2026 Brazil home 1:1 Jersey S-XXXXL") is False
    assert is_excluded_title("2026/27 Flamengo Training Jersey S-XXXXL") is False


def test_matching_is_case_insensitive_and_whole_word():
    assert is_excluded_title("2026 Lakers nba jersey") is True
    # "nfl" as a substring of another word should not false-positive
    assert is_excluded_title("2026 Infladores Jersey") is False


def test_low_signal_album_is_single_photo_with_no_recognized_team():
    assert is_low_signal_album(photo_count=1, team_id=None) is True


def test_not_low_signal_when_team_is_recognized_even_with_one_photo():
    assert is_low_signal_album(photo_count=1, team_id=42) is False


def test_not_low_signal_when_multiple_photos_even_without_team():
    assert is_low_signal_album(photo_count=2, team_id=None) is False
