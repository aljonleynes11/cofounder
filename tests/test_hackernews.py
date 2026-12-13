import json
import os

import pytest

from scraper.sources import hackernews

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def read_fixture(name):
    with open(os.path.join(FIXTURES, name), encoding="utf-8") as f:
        return f.read()


def hit(**over):
    base = {
        "objectID": "1",
        "parent_id": 50716606,
        "story_id": 50716606,
        "created_at": "2026-12-02T15:50:14Z",
        "comment_text": "Acme | Software Engineer | Remote | Full-time",
    }
    base.update(over)
    return base


def test_latest_thread_id_skips_wanted_thread():
    assert hackernews.latest_thread_id(read_fixture("hackernews_threads.json")) == "50716606"


def test_latest_thread_id_raises_without_hiring_thread():
    text = json.dumps({"hits": [{"objectID": "1", "title": "Ask HN: Who wants to be hired? (May 2026)"}]})
    with pytest.raises(ValueError):
        hackernews.latest_thread_id(text)


def test_parse_fixture_jobs():
    jobs = hackernews.parse(read_fixture("hackernews.json"))
    assert len(jobs) == 5

    p = jobs[0]
    assert p["company"] == "Proofline"
    assert p["title"] == "Founding Staff / Principal Engineer"
    assert p["location"] == "REMOTE worldwide"
    assert p["url"] == "https://news.ycombinator.com/item?id=50730705"
    assert p["posted_at"] == "2026-12-02T15:50:14Z"
    assert p["salary"] == {"min": 150000, "max": 200000, "currency": "EUR", "period": "yearly"}

    s = jobs[1]
    assert s["company"] == "StaysUp"
    assert s["title"] == "AI Engineer / Founding Engineer"
    assert s["location"] == "REMOTE (2h CET overlap)"
    assert s["salary"] is None

    c = jobs[2]
    assert c["title"] == "Co-founder & CTO"
    assert c["company"] == "Consumer social app (stealth name)"
    assert c["location"] == ""

    m = jobs[3]
    assert m["company"] == "Multifactor (YC F25)"
    assert m["title"] == "Senior Software Engineer, Agent Infrastructure; Senior Full-Stack Engineer"
    assert m["location"] == "ONSITE"
    assert m["salary"] == {"min": 160000, "max": 230000, "currency": "USD", "period": "yearly"}

    a = jobs[4]
    assert a["company"] == "Akademeia Technologies"
    assert a["location"] == "Remote (Americas or Europe)"
    assert "Part-time" in a["employment"]


def test_parse_skips_bad_hits():
    text = json.dumps({"hits": [
        hit(objectID="2", parent_id=1),
        hit(objectID="3", comment_text="Location: Somewhere<p>Remote: yes"),
        hit(objectID="4", comment_text="SEEKING WORK | Remote | Python developer"),
        hit(objectID="5", comment_text=None),
    ]})
    assert hackernews.parse(text) == []
