"""Remotive source: one JSON request per run, jobs under the "jobs" key."""

import json

from scraper.normalize import fetch_text, make_job, parse_salary

URL = "https://remotive.com/api/remote-jobs"


def fetch():
    return [fetch_text(URL)]


def parse(text):
    jobs = []
    for item in json.loads(text).get("jobs", []):
        job = make_job(
            "remotive",
            title=item.get("title"),
            company=item.get("company_name"),
            url=item.get("url"),
            posted_at=item.get("publication_date"),
            description=item.get("description") or "",
            tags=item.get("tags") or [],
            location=item.get("candidate_required_location") or "",
            employment=(item.get("job_type") or "").replace("_", " "),
            salary=parse_salary(item.get("salary") or ""),
        )
        if job is not None:
            jobs.append(job)
    return jobs
