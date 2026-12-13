"""Run every job source, score the results and write docs/jobs.json."""

import importlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from scraper.normalize import make_excerpt

SOURCES = [  # (module name, label, homepage)
    ("himalayas", "Himalayas", "https://himalayas.app"),
    ("hackernews", "Hacker News: Who is hiring", "https://news.ycombinator.com"),
    ("jobicy", "Jobicy", "https://jobicy.com"),
    ("wwr", "We Work Remotely", "https://weworkremotely.com"),
    ("remoteok", "Remote OK", "https://remoteok.com"),
    ("remotive", "Remotive", "https://remotive.com"),
    ("arbeitnow", "Arbeitnow", "https://www.arbeitnow.com"),
    ("govjobs", "GovJobs.ph (CSC postings)", "https://govjobs.ph"),
    ("govasti", "DOST-ASTI careers", "https://asti.dost.gov.ph/transparency/careers/"),
]
UNDATED = {"govasti"}  # no posting date on the page: posted_at is when we first saw the job
MAX_AGE_DAYS = 60
OUT_PATH = Path(__file__).resolve().parent.parent / "docs" / "jobs.json"
TIME_FMT = "%Y-%m-%dT%H:%M:%SZ"
RECORD_KEYS = ("id", "source", "title", "company", "url", "posted_at", "expires_at", "location", "tags", "salary")


def _load(name):
    return importlib.import_module("scraper.sources." + name)


def collect(sources, load=_load):
    jobs = []
    statuses = []
    for name, label, homepage in sources:
        status = {"name": name, "label": label, "homepage": homepage,
                  "ok": False, "fetched": 0, "kept": 0, "error": None}
        try:
            mod = load(name)
            found = []
            for text in mod.fetch():
                found.extend(mod.parse(text))
            if found:
                jobs.extend(found)
                status.update(ok=True, fetched=len(found))
            else:
                status["error"] = "no jobs returned"
        except Exception as e:
            status["error"] = f"{type(e).__name__}: {e}"[:200]
            print(f"{name}: {status['error']}", file=sys.stderr)
        statuses.append(status)
    return jobs, statuses


def _record(job, result):
    rec = {k: job[k] for k in RECORD_KEYS}
    rec["tags"] = job["tags"][:8]
    rec["excerpt"] = make_excerpt(job["description"])
    rec.update(result)
    return rec


def _best(a, b):
    return a if (a["score"], a["posted_at"]) >= (b["score"], b["posted_at"]) else b


def _dedupe(records):
    by_id = {}
    for r in records:
        by_id[r["id"]] = _best(by_id[r["id"]], r) if r["id"] in by_id else r
    by_title = {}
    out = []
    for r in by_id.values():
        if not r["company"]:
            out.append(r)
            continue
        key = (r["title"].lower(), r["company"].lower())
        by_title[key] = _best(by_title[key], r) if key in by_title else r
    return out + list(by_title.values())


def build(new_jobs, previous, now, score):
    now = now.astimezone(timezone.utc)
    cutoff = (now - timedelta(days=MAX_AGE_DAYS)).strftime(TIME_FMT)
    now_s = now.strftime(TIME_FMT)

    records = []
    fresh_ids = {job["id"] for job in new_jobs}
    first_seen = {rec["id"]: rec["posted_at"] for rec in previous}
    for job in new_jobs:
        if job["source"] in UNDATED and job["id"] in first_seen:
            job = dict(job, posted_at=first_seen[job["id"]])
        result = score(job)
        if result is not None:
            records.append(_record(job, result))
    records.extend(rec for rec in previous if rec["id"] not in fresh_ids)

    records = [r for r in records
               if r["posted_at"] >= cutoff and not (r["expires_at"] and r["expires_at"] < now_s)]
    out = _dedupe(records)
    out.sort(key=lambda r: r["posted_at"], reverse=True)
    out.sort(key=lambda r: (r["tier"], -r["score"]))
    return out


def _print_summary(statuses, total):
    for s in statuses:
        print(f"{s['name']}: ok={s['ok']} fetched={s['fetched']} kept={s['kept']} error={s['error']}")
    print(f"total: {total} jobs")


def main():
    previous = []
    if OUT_PATH.exists():
        previous = json.loads(OUT_PATH.read_text(encoding="utf-8")).get("jobs", [])

    new_jobs, statuses = collect(SOURCES)
    if not any(s["ok"] for s in statuses):
        _print_summary(statuses, 0)
        sys.exit(1)

    from scraper.score import load_profile, score_job
    profile = load_profile()
    now = datetime.now(timezone.utc)
    jobs = build(new_jobs, previous, now, lambda job: score_job(job, profile))

    for s in statuses:
        s["kept"] = sum(1 for j in jobs if j["source"] == s["name"])
    data = {"generated_at": now.strftime(TIME_FMT), "sources": statuses, "jobs": jobs}
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    _print_summary(statuses, len(jobs))


if __name__ == "__main__":
    main()
