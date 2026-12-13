"""Himalayas job search source (country=PH keeps jobs open to people in the Philippines)."""

import json
import time
import urllib.parse

from scraper.normalize import fetch_text, make_job, make_salary

QUERIES = ["founding engineer", "cofounder", "cto", "flutter", "laravel", "vue", "full stack developer", "mobile developer", "ai engineer", "n8n automation"]


def fetch():
    bodies = []
    for i, q in enumerate(QUERIES):
        if i:
            time.sleep(1)
        url = "https://himalayas.app/jobs/api/search?q=" + urllib.parse.quote(q) + "&country=PH&sort=recent"
        bodies.append(fetch_text(url))
    return bodies


def parse(text):
    jobs = []
    for item in json.loads(text).get("jobs", []):
        job = make_job(
            "himalayas",
            title=item.get("title"),
            company=item.get("companyName"),
            url=item.get("guid"),
            posted_at=item.get("pubDate"),
            description=item.get("description"),
            tags=[c.replace("-", " ") for c in item.get("categories") or []],
            location=", ".join(item.get("locationRestrictions") or []) or "Worldwide",
            timezones=item.get("timezoneRestrictions") or [],
            employment=item.get("employmentType"),
            expires_at=item.get("expiryDate"),
            salary=make_salary(item.get("minSalary"), item.get("maxSalary"), item.get("currency"), item.get("salaryPeriod")),
        )
        if job is not None:
            jobs.append(job)
    return jobs
