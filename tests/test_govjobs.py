from pathlib import Path

from scraper.sources import govjobs

FIXTURE = Path(__file__).parent / "fixtures" / "govjobs.xml"


def load():
    return FIXTURE.read_text(encoding="utf-8")


def test_parse_fixture():
    jobs = govjobs.parse(load())
    assert [j["title"] for j in jobs] == [
        "Supervising Administrative Officer",
        "Legal Assistant II",
        "Air Traffic Management Officer V",
        "Senior Investments Specialist",
    ]
    assert [j["company"] for j in jobs] == [
        "OVERSEAS WORKERS WELFARE ADMINISTRATION",
        "HUMAN SETTLEMENTS ADJUDICATION COMMISSION",
        "CIVIL AVIATION AUTHORITY OF THE PHILIPPINES",
        "BOARD OF INVESTMENTS",
    ]
    assert [j["salary"]["min"] for j in jobs] == [81796, 33947, 123056, 53818]
    assert [j["salary"]["max"] for j in jobs] == [81796, 33947, 123056, 53818]
    assert all(j["salary"]["currency"] == "PHP" and j["salary"]["period"] == "monthly" for j in jobs)
    assert all(j["source"] == "govjobs" for j in jobs)


def test_parse_first_job_fields():
    job = govjobs.parse(load())[0]
    assert job["location"] == "OWWA Central Office – Accounting Division"
    assert job["posted_at"] == "2026-12-12T12:58:54Z"
    assert job["expires_at"] is None
    assert job["url"] == "https://govjobs.ph/job-opening/supervising-administrative-officer-12/"


def test_parse_location_and_description():
    jobs = govjobs.parse(load())
    assert jobs[1]["location"] == (
        "Office of the Regional Adjudicator, Regional Adjudication Branch No. IV-A (Calamba, Laguna)"
    )
    assert jobs[3]["location"] == (
        "Project Evaluation and Registration Division-C – Infrastructure and Service Industries Service"
    )
    assert jobs[3]["description"].startswith(
        "Salary/Job/Pay Grade: 18. Education: Bachelor’s degree relevant to the job."
    )


def test_fetch_uses_four_urls_with_sleeps(monkeypatch):
    urls = []
    sleeps = []
    monkeypatch.setattr(govjobs, "fetch_text", lambda url: urls.append(url) or "body")
    monkeypatch.setattr(govjobs.time, "sleep", lambda s: sleeps.append(s))
    bodies = govjobs.fetch()
    assert bodies == ["body"] * 4
    assert urls == [govjobs.BASE.format(t) for t in govjobs.TERMS]
    assert len(urls) == 4
    assert sleeps == [5, 5, 5]
