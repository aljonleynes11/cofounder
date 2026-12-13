"""Remote OK source: https://remoteok.com/api (one JSON list; element 0 is a legal notice)."""

import json

from scraper.normalize import fetch_text, make_job, make_salary

URL = "https://remoteok.com/api"


def fetch() -> list[str]:
    return [fetch_text(URL)]


def parse(text: str) -> list[dict]:
    jobs = []
    for item in json.loads(text):
        if "position" not in item:
            continue
        job = make_job(
            "remoteok",
            title=item.get("position"),
            company=item.get("company"),
            url=item.get("url"),
            posted_at=item.get("date"),
            description=item.get("description", ""),
            tags=item.get("tags") or (),
            location=item.get("location", ""),
            salary=make_salary(item.get("salary_min"), item.get("salary_max"), "USD", "yearly"),
        )
        if job is not None:
            jobs.append(job)
    return jobs
