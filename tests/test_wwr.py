from pathlib import Path

from scraper.sources.wwr import parse

FIXTURE = Path(__file__).parent / "fixtures" / "wwr.xml"


def test_parse_fixture():
    text = FIXTURE.read_text(encoding="utf-8")
    jobs = parse(text)
    assert len(jobs) == 3

    lemon, dataannotation, acera = jobs

    assert lemon["company"] == "Lemon.io"
    assert lemon["title"] == "Senior .NET Developer"
    assert lemon["url"] == "https://weworkremotely.com/remote-jobs/lemon-io-senior-net-developer"
    assert lemon["posted_at"] == "2026-12-04T12:49:47Z"
    assert lemon["location"] == "Anywhere in the World"
    assert lemon["employment"] == "Full-Time"

    assert dataannotation["company"] == "DataAnnotation.tech"
    assert dataannotation["title"] == "FT/PT Remote AI Prompt Engineering & Evaluation - Will Train"
    assert dataannotation["location"] == "USA Only"
    assert dataannotation["employment"] == "Contract"
    assert dataannotation["posted_at"] == "2023-06-21T14:22:59Z"

    assert acera["company"] == "Acera"
    assert acera["title"] == "DeFi Trader"


def test_title_without_separator_has_empty_company():
    text = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<rss version="2.0"><channel><item>'
        "<title>Solo Engineer</title>"
        "<guid>https://weworkremotely.com/remote-jobs/solo-engineer</guid>"
        "<pubDate>Fri, 04 Dec 2026 12:49:47 +0000</pubDate>"
        "<description>Work from anywhere.</description>"
        "<region>Anywhere in the World</region>"
        "<type>Full-Time</type>"
        "</item></channel></rss>"
    )
    jobs = parse(text)
    assert len(jobs) == 1
    assert jobs[0]["company"] == ""
    assert jobs[0]["title"] == "Solo Engineer"
