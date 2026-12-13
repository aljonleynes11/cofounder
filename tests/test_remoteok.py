import json
from pathlib import Path

from scraper.sources import remoteok

FIXTURE = Path(__file__).parent / "fixtures" / "remoteok.json"


def load_jobs():
    text = FIXTURE.read_text(encoding="utf-8")
    return remoteok.parse(text)


def test_parse_returns_three_jobs_in_order():
    jobs = load_jobs()
    assert len(jobs) == 3

    paxos, datadog, elation = jobs

    assert paxos["title"] == "Staff Software Engineer, Blockchain"
    assert paxos["company"] == "Paxos"
    assert paxos["posted_at"] == "2026-12-12T03:20:08Z"
    assert paxos["location"] == "US Only"
    assert paxos["salary"] == {"min": 240000, "max": 274950, "currency": "USD", "period": "yearly"}
    assert paxos["tags"] == ["programming"]
    assert paxos["source"] == "remoteok"

    assert datadog["company"] == "Datadog"
    assert datadog["location"] == "Europe"
    assert datadog["salary"] is None
    assert "â" not in datadog["description"]

    assert elation["title"] == "Director, Customer Services"
    assert elation["location"] == "Worldwide"


def test_parse_skips_legal_notice_element():
    text = FIXTURE.read_text(encoding="utf-8")
    items = json.loads(text)
    assert "position" not in items[0]
    assert len(remoteok.parse(text)) == len(items) - 1


def test_fetch_uses_one_request(monkeypatch):
    calls = []

    def fake_fetch_text(url):
        calls.append(url)
        return "[]"

    monkeypatch.setattr(remoteok, "fetch_text", fake_fetch_text)
    assert remoteok.fetch() == ["[]"]
    assert calls == ["https://remoteok.com/api"]
