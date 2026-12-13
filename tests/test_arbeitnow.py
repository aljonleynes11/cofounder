from pathlib import Path

from scraper.sources import arbeitnow

FIXTURE = Path(__file__).parent / "fixtures" / "arbeitnow.json"


def _jobs():
    text = FIXTURE.read_text(encoding="utf-8")
    return arbeitnow.parse(text)


def test_parse_keeps_only_remote_jobs_in_order():
    jobs = _jobs()
    assert len(jobs) == 2
    assert [j["company"] for j in jobs] == ["Makersite GmbH", "virtual7 GmbH"]


def test_first_job_fields():
    job = _jobs()[0]
    assert job["source"] == "arbeitnow"
    assert job["title"] == "Senior Python Backend Engineer (m/f/x)"
    assert job["company"] == "Makersite GmbH"
    assert job["posted_at"] == "2026-12-12T21:31:28Z"
    assert job["location"] == "Remote job"
    assert job["url"].startswith("https://www.arbeitnow.com/jobs/companies/makersite-gmbh/")
    assert "<" not in job["description"]
    assert "&lt;" not in job["description"]


def test_second_job_fields():
    job = _jobs()[1]
    assert job["company"] == "virtual7 GmbH"
    assert job["location"] == "Homeoffice"
    assert "freelance" in job["employment"]


def test_fetch_uses_single_request(monkeypatch):
    calls = []

    def fake_fetch_text(url):
        calls.append(url)
        return "{}"

    monkeypatch.setattr(arbeitnow, "fetch_text", fake_fetch_text)
    assert arbeitnow.fetch() == ["{}"]
    assert calls == ["https://www.arbeitnow.com/api/job-board-api"]
