"""Jobicy source: engineering jobs from the public jobs API."""

import json

from scraper.normalize import fetch_text, make_job, make_salary

URL = "https://jobicy.com/api/jobs?count=100&industry=engineering"


def fetch() -> list[str]:
    return [fetch_text(URL)]


def parse(text: str) -> list[dict]:
    data = json.loads(text)
    jobs = []
    for j in data.get("jobs") or []:
        job = make_job(
            "jobicy",
            title=j.get("jobTitle"),
            company=j.get("companyName"),
            url=j.get("url"),
            posted_at=j.get("pubDate"),
            description=j.get("jobDescription") or "",
            tags=j.get("jobIndustry") or [],
            location=j.get("jobGeo") or "",
            employment=", ".join(j.get("jobType") or []),
            expires_at=j.get("expiryDate"),
            salary=make_salary(
                j.get("salaryMin"),
                j.get("salaryMax"),
                j.get("salaryCurrency"),
                j.get("salaryPeriod"),
            ),
        )
        if job is not None:
            jobs.append(job)
    return jobs
