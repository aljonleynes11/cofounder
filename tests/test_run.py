import json
import sys
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from scraper import run

NOW = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)
FMT = "%Y-%m-%dT%H:%M:%SZ"
SRC = [("aaa", "AAA", "https://a.example"), ("bbb", "BBB", "https://b.example")]


def ago(days):
    return (NOW - timedelta(days=days)).strftime(FMT)


def job(url, title=None, company="Acme", source="aaa", posted=None,
        expires=None, fit=50, tier=3, tags=(), description="Some description."):
    return {
        "id": url, "source": source, "title": title or f"Role {url}", "company": company, "url": url,
        "posted_at": posted or ago(1), "expires_at": expires, "description": description,
        "tags": list(tags), "location": "Worldwide", "timezones": [8],
        "employment": "Contract", "salary": None, "fit": fit, "tier": tier,
    }


def fake_score(j):
    return {"score": j["fit"], "tier": j["tier"], "role_type": "tech",
            "employment": ["contract"], "stack": [], "hours_fit": "unknown",
            "salary_php": None, "reasons": ["r"]}


def mod(jobs=None, error=None):
    def fetch():
        if error:
            raise error
        return ["body"]

    def parse(text):
        return list(jobs or [])

    return SimpleNamespace(fetch=fetch, parse=parse)


def loader(**mods):
    return lambda name: mods[name]


def ids(records):
    return [r["id"] for r in records]


def test_one_source_raises_other_survives(capsys):
    good = job("https://a.example/1")
    jobs, statuses = run.collect(SRC, load=loader(
        aaa=mod(error=RuntimeError("boom")), bbb=mod(jobs=[good])))
    assert jobs == [good]
    by = {s["name"]: s for s in statuses}
    assert by["aaa"]["ok"] is False and by["aaa"]["error"] == "RuntimeError: boom"
    assert by["bbb"]["ok"] is True and by["bbb"]["fetched"] == 1 and by["bbb"]["error"] is None
    assert "boom" in capsys.readouterr().err


def test_no_jobs_returned_is_not_ok():
    _, statuses = run.collect(SRC, load=loader(aaa=mod(jobs=[]), bbb=mod(jobs=[job("https://b.example/1")])))
    by = {s["name"]: s for s in statuses}
    assert by["aaa"]["ok"] is False and by["aaa"]["error"] == "no jobs returned"


def test_age_limit_keeps_59_drops_61_new_and_previous():
    new = [job("https://a.example/59", posted=ago(59)), job("https://a.example/61", posted=ago(61))]
    prev = [run._record(job("https://a.example/p59", posted=ago(59)), fake_score(job("x"))),
            run._record(job("https://a.example/p61", posted=ago(61)), fake_score(job("x")))]
    out = run.build(new, prev, NOW, fake_score)
    assert sorted(ids(out)) == ["https://a.example/59", "https://a.example/p59"]


def test_expired_job_dropped():
    new = [job("https://a.example/old", expires=ago(1)), job("https://a.example/ok", expires=None)]
    out = run.build(new, [], NOW, fake_score)
    assert ids(out) == ["https://a.example/ok"]


def test_same_title_company_different_case_keeps_higher_score():
    low = job("https://a.example/1", title="Flutter Dev", company="Acme", fit=40, source="aaa")
    high = job("https://b.example/2", title="flutter dev", company="ACME", fit=70, source="bbb")
    out = run.build([low, high], [], NOW, fake_score)
    assert len(out) == 1
    assert out[0]["score"] == 70 and out[0]["source"] == "bbb"


def test_same_title_empty_company_both_kept():
    a = job("https://a.example/1", company="")
    b = job("https://b.example/2", company="", source="bbb")
    out = run.build([a, b], [], NOW, fake_score)
    assert len(out) == 2


def test_previous_record_kept_refetched_uses_new_score_refetched_none_is_gone():
    old_kept = job("https://a.example/kept", fit=10)
    old_rescored = job("https://a.example/rescored", fit=10)
    old_gone = job("https://a.example/gone", fit=10)
    prev = [run._record(j, fake_score(j)) for j in (old_kept, old_rescored, old_gone)]
    new = [job("https://a.example/rescored", fit=80),
           dict(job("https://a.example/gone"), skip=True)]

    def score(j):
        return None if j.get("skip") else fake_score(j)

    out = run.build(new, prev, NOW, score)
    by = {r["id"]: r for r in out}
    assert set(by) == {"https://a.example/kept", "https://a.example/rescored"}
    assert by["https://a.example/rescored"]["score"] == 80
    assert by["https://a.example/kept"]["score"] == 10


def test_order_tier_then_score():
    a = job("https://a.example/t2", tier=2, fit=90)
    b = job("https://a.example/t1", tier=1, fit=20)
    out = run.build([a, b], [], NOW, fake_score)
    assert ids(out) == ["https://a.example/t1", "https://a.example/t2"]


def test_record_shape_excerpt_employment_and_tags():
    j = job("https://a.example/shape", description="word " * 200, tags=[f"t{i}" for i in range(10)])
    out = run.build([j], [], NOW, fake_score)
    rec = out[0]
    assert "excerpt" in rec and len(rec["excerpt"]) <= 281
    assert "description" not in rec
    assert "timezones" not in rec
    assert rec["employment"] == ["contract"]
    assert len(rec["tags"]) == 8


def test_main_all_failed_exits_1_and_keeps_file(tmp_path, monkeypatch):
    out = tmp_path / "docs" / "jobs.json"
    out.parent.mkdir()
    original = '{"generated_at": "x", "sources": [], "jobs": []}\n'
    out.write_text(original, encoding="utf-8")
    monkeypatch.setattr(run, "OUT_PATH", out)
    monkeypatch.setattr(run, "collect", lambda sources, load=None: ([], [
        {"name": "aaa", "label": "AAA", "homepage": "x", "ok": False, "fetched": 0, "kept": 0, "error": "boom"},
    ]))
    with pytest.raises(SystemExit) as exc:
        run.main()
    assert exc.value.code == 1
    assert out.read_text(encoding="utf-8") == original


def test_undated_source_keeps_first_seen_date():
    prev = [run._record(job("https://a.example/g", source="govasti", posted=ago(5)), fake_score(job("x")))]
    new = [job("https://a.example/g", source="govasti", posted=ago(0))]
    out = run.build(new, prev, NOW, fake_score)
    assert out[0]["posted_at"] == ago(5)


def test_dated_source_takes_refetched_date():
    prev = [run._record(job("https://a.example/a", source="aaa", posted=ago(5)), fake_score(job("x")))]
    new = [job("https://a.example/a", source="aaa", posted=ago(0))]
    out = run.build(new, prev, NOW, fake_score)
    assert out[0]["posted_at"] == ago(0)
