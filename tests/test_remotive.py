from pathlib import Path

from scraper.sources import remotive

FIXTURE = Path(__file__).parent / "fixtures" / "remotive.json"


def load_jobs():
    text = FIXTURE.read_text(encoding="utf-8")
    return {job["title"]: job for job in remotive.parse(text)}


def test_parses_three_jobs():
    assert len(remotive.parse(FIXTURE.read_text(encoding="utf-8"))) == 3


def test_full_stack_developer():
    job = load_jobs()["Full-Stack Developer"]
    assert job["source"] == "remotive"
    assert job["company"] == "Fluence International, Inc."
    assert job["posted_at"] == "2026-11-29T18:56:57Z"
    assert job["location"] == "Worldwide"
    assert job["employment"] == "contract"
    assert job["salary"] == {"min": 3500, "max": 5000, "currency": "USD", "period": "monthly"}


def test_customer_service_representative():
    job = load_jobs()["Customer Service Representative"]
    assert job["location"] == "USA"
    assert job["salary"] == {"min": 14, "max": 20, "currency": "USD", "period": "hourly"}


def test_senior_data_engineer():
    job = load_jobs()["Senior Data Engineer"]
    assert job["company"] == "Lemon.io"
    assert job["salary"] is None
    assert "flutter" in job["tags"]
    assert job["employment"] == "full time"


def test_fetch_makes_one_request_to_the_api(monkeypatch):
    calls = []

    def fake_fetch_text(url):
        calls.append(url)
        return "{}"

    monkeypatch.setattr(remotive, "fetch_text", fake_fetch_text)
    assert remotive.fetch() == ["{}"]
    assert calls == ["https://remotive.com/api/remote-jobs"]
