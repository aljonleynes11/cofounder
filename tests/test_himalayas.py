import json
from pathlib import Path

from scraper.sources import himalayas

FIXTURE = Path(__file__).parent / "fixtures" / "himalayas.json"


def load_text():
    return FIXTURE.read_text(encoding="utf-8")


def test_parse_fixture():
    jobs = himalayas.parse(load_text())
    assert len(jobs) == 3

    flutter, scale, kwanii = jobs

    assert flutter["title"] == "Flutter Developer"
    assert flutter["company"] == "Hivex"
    assert flutter["url"] == "https://himalayas.app/companies/hivex/jobs/flutter-developer-933154849"
    assert flutter["posted_at"] == "2026-12-11T16:47:17Z"
    assert flutter["location"] == "Worldwide"
    assert 8 in flutter["timezones"]
    assert flutter["salary"] is None
    assert "Flutter Developer" in flutter["tags"]
    assert flutter["expires_at"] is not None

    assert scale["company"] == "Scale-X Solutions"
    assert scale["location"] == "Philippines"
    assert scale["timezones"] == [8]
    assert scale["salary"] == {"min": 15, "max": 15, "currency": "AUD", "period": "hourly"}

    assert kwanii["company"] == "Kwanii"
    assert kwanii["employment"] == "Contractor"
    assert kwanii["posted_at"] == "2026-12-02T16:52:01Z"


def test_parse_empty_jobs_list():
    assert himalayas.parse(json.dumps({"jobs": []})) == []


def test_fetch_one_call_per_query(monkeypatch):
    urls = []

    def fake_fetch_text(url):
        urls.append(url)
        return "{}"

    monkeypatch.setattr(himalayas, "fetch_text", fake_fetch_text)
    monkeypatch.setattr(himalayas.time, "sleep", lambda s: None)

    bodies = himalayas.fetch()

    assert len(bodies) == len(himalayas.QUERIES) == len(urls)
    assert all("country=PH" in u for u in urls)
    assert all(" " not in u for u in urls)
