"""GovJobs.ph: RSS feed of Civil Service Commission (CSC Job Portal) vacancies."""

import re
import time
import xml.etree.ElementTree as ET

from scraper.normalize import clean, fetch_text, make_job, make_salary

BASE = "https://govjobs.ph/?s={}&post_type=awsm_job_openings&orderby=date&order=DESC&feed=rss2"
TERMS = ["programmer", "developer", "%22information%20systems%22", "%22information%20technology%22"]
CONTENT = "{http://purl.org/rss/1.0/modules/content/}encoded"
LABELS = ["Place of Assignment", "Position Title", "Plantilla Item No.", "Salary/Job/Pay Grade",
          "Monthly Salary", "Eligibility", "Education", "Training", "Work Experience", "Competency"]
ALT = "|".join(re.escape(label) for label in LABELS)
DESCRIBED = ["Salary/Job/Pay Grade", "Education", "Training", "Work Experience", "Eligibility"]


def fetch():
    bodies = []
    for i, term in enumerate(TERMS):
        if i:
            time.sleep(5)
        bodies.append(fetch_text(BASE.format(term)))
    return bodies


def _field(text, label):
    m = re.search(re.escape(label) + r" : (.*?)(?= (?:" + ALT + r") :| How to apply|$)", text)
    return m.group(1).strip() if m else ""


def parse(text):
    root = ET.fromstring(text.encode("utf-8"))
    jobs = []
    for item in root.findall("./channel/item"):
        body = clean(item.findtext(CONTENT) or "")
        m = re.search(r"CSC Job Portal (.*?) Place of Assignment", body)
        company = m.group(1).split(" | ")[0].strip() if m else ""
        parts = [f"{label}: {_field(body, label)}" for label in DESCRIBED if _field(body, label)]
        amount = int(float(re.sub(r"[^\d.]", "", _field(body, "Monthly Salary")) or 0))
        job = make_job(
            "govjobs", item.findtext("title") or "", company,
            item.findtext("link") or "",
            item.findtext("pubDate") or "",
            description=". ".join(parts),
            location=_field(body, "Place of Assignment"),
            salary=make_salary(amount, amount, "PHP", "monthly"),
        )
        if job:
            jobs.append(job)
    return jobs
