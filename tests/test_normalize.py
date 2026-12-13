import pytest

from scraper.normalize import clean, make_excerpt, make_job, make_salary, parse_salary, to_iso


def _ps(text, strict=False):
    r = parse_salary(text, strict)
    if r is None:
        return None
    return (r["min"], r["max"], r["currency"], r["period"])


@pytest.mark.parametrize("text, expected", [
    ("$14 - $20/hour", (14, 20, "USD", "hourly")),
    ("OTE $25k - $35k", (25000, 35000, "USD", "yearly")),
    ("$3.5k–$5k/month", (3500, 5000, "USD", "monthly")),
    ("$170-200K + 15% Bonus", (170000, 200000, "USD", "yearly")),
    ("$100K–$120K CAD base", (100000, 120000, "CAD", "yearly")),
    ("90k € to 105k €", (90000, 105000, "EUR", "yearly")),
    ("£45k–£175k", (45000, 175000, "GBP", "yearly")),
    ("USD 1,500/month", (1500, 1500, "USD", "monthly")),
    ("₱40,000 - ₱45,000 per month", (40000, 45000, "PHP", "monthly")),
    ("$145,008–$172,452/year", (145008, 172452, "USD", "yearly")),
    ("Equity + R$ 30,000 (~US$ 5,280) contest prize", None),
    ("raised $200M", None),
    ("₱80,000 - ₱100,000", None),
    ("competitive", None),
])
def test_parse_salary(text, expected):
    assert _ps(text) == expected


def test_parse_salary_strict():
    assert _ps("We raised $30k - $50k", strict=True) is None
    assert _ps("$20/hour", strict=True) is None
    assert _ps("Pay: $100,000 - $120,000 a year", strict=True) == (100000, 120000, "USD", "yearly")


def test_clean_unescapes_and_strips_tags():
    assert clean("<p>A &amp; B</p>") == "A & B"


def test_clean_repairs_mojibake():
    assert clean("Itâ\u0080\u0099s") == "It’s"


def test_clean_keeps_accents():
    assert clean("Café à Paris") == "Café à Paris"


def test_clean_none_is_empty():
    assert clean(None) == ""


def test_to_iso():
    assert to_iso(1797131215) == "2026-12-13T03:06:55Z"
    assert to_iso("2026-12-11T00:45:48") == "2026-12-11T00:45:48Z"
    assert to_iso("Wed, 09 Dec 2026 15:54:32 +0000") == "2026-12-09T15:54:32Z"
    assert to_iso("soon") is None
    assert to_iso("") is None
    assert to_iso(None) is None


def test_make_salary_missing_is_none():
    assert make_salary(0, 0, "USD", "annual") is None


def test_make_salary_one_side():
    s = make_salary(100, None, "usd", "annual")
    assert s["min"] == 100
    assert s["max"] is None
    assert s["currency"] == "USD"
    assert s["period"] == "yearly"


def test_make_excerpt_removes_email_and_limits_length():
    text = "Write to jane.doe@example.com for details. " + "word " * 100
    out = make_excerpt(text, limit=50)
    assert "jane.doe@example.com" not in out
    assert "[email]" in out
    assert len(out) <= 51


def test_make_job_rejects_bad_url_and_empty_title():
    assert make_job("remoteok", "Dev", "Co", "javascript:alert(1)", "2026-12-13T00:00:00Z") is None
    assert make_job("remoteok", "", "Co", "https://example.com/job/1", "2026-12-13T00:00:00Z") is None


def test_make_job_id_is_stable_16_chars():
    url = "https://example.com/job/1"
    a = make_job("remoteok", "Dev", "Co", url, "2026-12-13T00:00:00Z")
    b = make_job("remoteok", "Dev", "Co", url, "2026-12-13T00:00:00Z")
    assert a["id"] == b["id"]
    assert len(a["id"]) == 16
