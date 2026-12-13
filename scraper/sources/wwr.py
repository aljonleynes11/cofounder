"""We Work Remotely: RSS feed of remote jobs."""

import xml.etree.ElementTree as ET

from scraper.normalize import fetch_text, make_job

URL = "https://weworkremotely.com/remote-jobs.rss"


def fetch():
    return [fetch_text(URL)]


def parse(text):
    root = ET.fromstring(text.encode("utf-8"))
    jobs = []
    for item in root.findall("./channel/item"):
        raw = item.findtext("title") or ""
        if ": " in raw:
            company, title = raw.split(": ", 1)
        else:
            company, title = "", raw
        skills = (item.findtext("skills") or "").split(",")
        tags = [item.findtext("category") or ""] + skills
        job = make_job(
            "wwr", title, company,
            item.findtext("guid") or "",
            item.findtext("pubDate") or "",
            description=item.findtext("description") or "",
            tags=[t.strip() for t in tags if t.strip()],
            location=item.findtext("region") or "",
            employment=item.findtext("type") or "",
            expires_at=item.findtext("expires_at") or "",
        )
        if job:
            jobs.append(job)
    return jobs
