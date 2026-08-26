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
