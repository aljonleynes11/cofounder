"""Arbeitnow source: remote jobs from the public job board API (first page only)."""

import json

from scraper.normalize import fetch_text, make_job

URL = "https://www.arbeitnow.com/api/job-board-api"


def fetch() -> list[str]:
    return [fetch_text(URL)]


def parse(text: str) -> list[dict]:
    data = json.loads(text)
    jobs = []
    for j in data.get("data") or []:
        if not j.get("remote"):
            continue
        job = make_job(
            "arbeitnow",
            title=j.get("title"),
            company=j.get("company_name"),
            url=j.get("url"),
            posted_at=j.get("created_at"),
            description=j.get("description") or "",
            tags=j.get("tags") or [],
            location=j.get("location") or "",
            employment=", ".join(j.get("job_types") or []),
        )
        if job is not None:
            jobs.append(job)
    return jobs
