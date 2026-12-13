"""Hacker News "Ask HN: Who is hiring?" source (Algolia HN API, no key)."""

import json
import re

from scraper.normalize import clean, fetch_text, make_job, parse_salary

ROLE = re.compile(r"engineer|develop|founder|\bcto\b|programmer|designer|architect|scientist|lead\b|head of|manager|analyst|tester|trainer|\bqa\b|roles?\b|sre\b|devops|full.?stack", re.I)
PLACE = re.compile(r"remote|on-?site|hybrid|in.person", re.I)


def latest_thread_id(text: str) -> str:
    for hit in json.loads(text).get("hits", []):
        if (hit.get("title") or "").startswith("Ask HN: Who is hiring?"):
            return str(hit["objectID"])
    raise ValueError("no 'Ask HN: Who is hiring?' thread found")


def fetch():
    threads = fetch_text("https://hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring&hitsPerPage=10")
    thread_id = latest_thread_id(threads)
    return [fetch_text("https://hn.algolia.com/api/v1/search_by_date?tags=comment,story_" + thread_id + "&hitsPerPage=1000")]


def parse(text):
    jobs = []
    for hit in json.loads(text).get("hits", []):
        if hit.get("parent_id") != hit.get("story_id"):
            continue
        comment_text = hit.get("comment_text")
        if comment_text is None:
            continue
        first = clean(re.split(r"<p>|\n", comment_text)[0])
        segments = [s.strip() for s in first.split("|") if s.strip()]
        if len(segments) < 3 or segments[0].lower().startswith("seeking work"):
            continue
        title = next((s for s in segments[1:] if ROLE.search(s) and not s.startswith("http")), segments[1])
        location = next((s for s in segments[1:] if PLACE.search(s)), "")
        job = make_job(
            "hackernews",
            title=title[:140],
            company=segments[0][:80],
            url="https://news.ycombinator.com/item?id=" + str(hit.get("objectID")),
            posted_at=hit.get("created_at"),
            description=comment_text,
            location=location,
            employment=first,
            salary=parse_salary(first),
        )
        if job is not None:
            jobs.append(job)
    return jobs
