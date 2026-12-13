"""Shared helpers for every source module: fetch, clean text, dates, salaries, job shape."""

import hashlib
import html
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import requests

MOJI = re.compile('[Â-ô][\u0080-¿ŒœŠšŸŽžƒˆ˜–-…‰‹›€™]{1,3}')
SCRIPT = re.compile(r'<(script|style)\b.*?</\1>', re.DOTALL | re.IGNORECASE)
TAG = re.compile(r'<[^>]+>')
EMAIL = re.compile(r'[\w.+-]+@[\w-]+\.[\w.]+')

NUM = r'(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s?([kK])?(?![\d,]*\d|\s?(?:[MB]\b|million|billion|%))'
CUR = r'(US\$|C\$|CA\$|A\$|AU\$|S\$|(?<![A-Za-z])\$|€|£|₱|(?:USD|EUR|GBP|PHP|CAD|AUD|SGD|INR|CHF)\s?\$?)'
CODE = r'(USD|EUR|GBP|PHP|CAD|AUD|SGD|INR|CHF|€|£)'
SAL = re.compile(r'(?:' + CUR + r'\s?)?' + NUM + r'(?:\s?' + CODE + r')?(?:\s?(?:-|–|—|to)\s?(?:' + CUR + r'\s?)?' + NUM + r')?\s?(?:' + CODE + r'\b)?(.{0,14})', re.S)
SYMBOL = {'$': 'USD', 'US$': 'USD', 'C$': 'CAD', 'CA$': 'CAD', 'A$': 'AUD', 'AU$': 'AUD', 'S$': 'SGD', '€': 'EUR', '£': 'GBP', '₱': 'PHP'}
PERIOD = [('hourly', r'^\W*(?:/|per |an? )?\s?(?:hr|hour|h\b)'), ('monthly', r'^\W*(?:/|per |a )?\s?(?:mo\b|month)'), ('yearly', r'^\W*(?:/|per |a )?\s?(?:yr|year|annum|annual|p\.a)')]
SKIP = re.compile(r'rais|fund|bonus|stipend|revenue|\bARR\b|\bMRR\b|budget|prize|credit|valuation', re.I)

PERIODS = {'annual': 'yearly', 'yearly': 'yearly', 'year': 'yearly',
           'monthly': 'monthly', 'month': 'monthly',
           'hourly': 'hourly', 'hour': 'hourly'}


def fetch_text(url: str, verify=True) -> str:
    r = requests.get(url, headers={"User-Agent": "job-feed/1.0"}, timeout=60, verify=verify)
    r.raise_for_status()
    return r.content.decode("utf-8", "replace")


def _fix(match):
    original = match.group(0)
    out = bytearray()
    for c in original:
        try:
            out += c.encode("cp1252")
        except UnicodeEncodeError:
            if ord(c) < 256:
                out.append(ord(c))
            else:
                return original
    try:
        return out.decode("utf-8")
    except UnicodeDecodeError:
        return original


def clean(text) -> str:
    if text is None:
        return ""
    s = html.unescape(text)
    s = SCRIPT.sub(" ", s)
    s = TAG.sub(" ", s)
    s = html.unescape(s)
    s = MOJI.sub(_fix, s)
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def to_iso(value):
    if value is None or value == "":
        return None
    try:
        if isinstance(value, (int, float)) or (isinstance(value, str) and value.isdigit()):
            dt = datetime.fromtimestamp(float(value), tz=timezone.utc)
        else:
            s = str(value).strip()
            try:
                dt = datetime.fromisoformat(s)
            except ValueError:
                dt = parsedate_to_datetime(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (ValueError, TypeError, OverflowError, OSError):
        return None


def make_salary(lo, hi, currency, period):
    lo = lo or None
    hi = hi or None
    if lo is None and hi is None:
        return None
    if not currency:
        return None
    p = PERIODS.get(str(period or "").lower())
    if p is None:
        return None
    return {"min": lo, "max": hi, "currency": str(currency).upper(), "period": p}


def _num(text, k):
    v = float(text.replace(",", ""))
    if k:
        v *= 1000
    return int(v) if v.is_integer() else v


def parse_salary(text: str, strict: bool = False):
    for m in SAL.finditer(text):
        c1, n1, k1, code1, c2, n2, k2, code2, tail = m.groups()
        cur = next((x for x in (code2, code1, c1, c2) if x), None)
        if cur is None:
            continue
        cur = cur.strip()
        if cur not in SYMBOL:
            cur = cur.rstrip("$ ")
        currency = SYMBOL.get(cur, cur)

        a = _num(n1, k1)
        if n2 is None:
            b = a
        else:
            b = _num(n2, k2)
            if k2 and not k1 and a < 1000:
                a *= 1000

        if strict:
            if n2 is None:
                continue
            before = text[max(0, m.start() - 40):m.start()]
            if SKIP.search(before) or SKIP.search(tail):
                continue

        period = None
        for name, pat in PERIOD:
            if re.search(pat, tail, re.I):
                period = name
                break
        if period is None:
            if currency in ("PHP", "INR") or b < 20000:
                continue
            period = "yearly"

        if b < a or a <= 0:
            continue
        return {"min": a, "max": b, "currency": currency, "period": period}
    return None


def make_excerpt(text: str, limit: int = 280) -> str:
    s = EMAIL.sub("[email]", text)
    if len(s) > limit:
        cut = s.rfind(" ", 0, limit)
        if cut < 0:
            cut = limit
        s = s[:cut] + "…"
    return s


def make_job(source, title, company, url, posted_at, description="", tags=(), location="",
             timezones=(), employment="", expires_at=None, salary=None):
    title = clean(title)
    url = url or ""
    posted = to_iso(posted_at)
    if not title or posted is None or not (url.startswith("http://") or url.startswith("https://")):
        return None
    description = clean(description)
    if salary is None:
        salary = parse_salary(title) or parse_salary(description, strict=True)
    return {
        "id": hashlib.sha1(url.encode()).hexdigest()[:16],
        "source": source,
        "title": title,
        "company": clean(company),
        "url": url,
        "posted_at": posted,
        "expires_at": to_iso(expires_at),
        "description": description,
        "tags": [t for t in (clean(x) for x in tags) if t],
        "location": clean(location),
        "timezones": list(timezones),
        "employment": clean(employment),
        "salary": salary,
    }
