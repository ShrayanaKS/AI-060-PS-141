from datetime import date

import pytest

from cap_table import main
from cap_table.models import CompanyState, Event


def test_demo_output(capsys):
    assert main.main(["--demo"]) == 0
    output = capsys.readouterr()
    assert not output.err
    assert output.out.splitlines()[-3:] == [
        "priced_round: 1,187,500 fully diluted shares",
        "Pool increase: 68,750 | Price: Rs 84.2105",
        "Investor shares: 118,750 | Unspent: Rs 3.1250",
    ]


def test_missing_event_argument(capsys):
    with pytest.raises(SystemExit) as error:
        main.main(["--company", "company.csv"])
    assert error.value.code == 2
    assert "--company and --events together" in capsys.readouterr().err


def test_invalid_event_reports_file_position(monkeypatch, capsys):
    events = [
        Event(date(2026, 1, 2), "pool_top_up", {"shares": -1}),
        Event(date(2026, 1, 1), "incorporation"),
    ]
    monkeypatch.setattr(main.loader, "load_company", lambda path: CompanyState(), raising=False)
    monkeypatch.setattr(main.loader, "load_events", lambda path: events, raising=False)
    monkeypatch.setattr(main.reporting, "print_before_after", lambda a, b: None, raising=False)
    assert main.main(["--company", "company.csv", "--events", "events.csv"]) == 1
    error = capsys.readouterr().err
    assert error.startswith("Event 1: Shares must be")
    assert "Traceback" not in error
