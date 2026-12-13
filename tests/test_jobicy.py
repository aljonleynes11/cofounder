from pathlib import Path

from scraper.sources import jobicy

FIXTURE = Path(__file__).parent / "fixtures" / "jobicy.json"


def load_jobs():
    text = FIXTURE.read_text(encoding="utf-8")
    return jobicy.parse(text)


def test_parse_returns_three_jobs_in_order():
    jobs = load_jobs()
    assert len(jobs) == 3
    assert [j["company"] for j in jobs] == ["Contentstack", "GT", "ecosio"]


def test_first_job_fields():
    job = load_jobs()[0]
    assert job["source"] == "jobicy"
    assert job["title"] == "Sr. Solutions Architect"
    assert job["company"] == "Contentstack"
    assert job["posted_at"] == "2026-12-12T18:29:59Z"
    assert job["location"] == "USA"
    assert job["employment"] == "Full-Time"
    assert job["tags"] == ["Software Engineering"]
    assert job["salary"] == {"min": 155000, "max": 175000, "currency": "USD", "period": "yearly"}


def test_second_job_fields():
    job = load_jobs()[1]
    assert job["title"] == "Senior Backend Engineer | Feeld"
    assert job["company"] == "GT"
    assert job["location"] == "Europe"
    assert job["employment"] == "Contract"
    assert job["salary"] is None


def test_third_job_fields():
    job = load_jobs()[2]
    assert job["company"] == "ecosio"
    assert job["location"] == "Austria, Croatia, Germany, Hungary, Italy, Portugal, Spain, UK"
    assert job["expires_at"] is not None


def test_fetch_makes_one_request(monkeypatch):
    calls = []

    def fake_fetch_text(url):
        calls.append(url)
        return FIXTURE.read_text(encoding="utf-8")

    monkeypatch.setattr(jobicy, "fetch_text", fake_fetch_text)
    bodies = jobicy.fetch()
    assert calls == ["https://jobicy.com/api/jobs?count=100&industry=engineering"]
    assert len(bodies) == 1
    assert len(jobicy.parse(bodies[0])) == 3
