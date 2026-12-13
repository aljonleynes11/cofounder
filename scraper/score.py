import json
import os
import re

ROLE_LABELS = {
    "founding": "Founding or cofounder role",
    "lead": "Client looking for a developer",
    "tech": "Tech role",
    "annotation": "Data annotation or AI training",
    "playtest": "Play testing or game QA",
    "trading": "Trading work",
    "gov": "Government job",
}

FACTORS = {"yearly": 1 / 12, "monthly": 1, "hourly": 160}

SPLIT = r"[,/&()|;:+]|\band\b|\bor\b|\bonly\b|\bbased\b|\bremote\b|\btimezones?\b"


def load_profile():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "profile.json")
    with open(path, encoding="utf-8") as f:
        profile = json.load(f)
    floor = os.environ.get("MIN_MONTHLY_PHP", "").strip()
    if floor:
        profile["min_monthly_php"] = int(floor)
    return profile


def _hours(job, profile):
    title = job.get("title") or ""
    location = job.get("location") or ""
    description = job.get("description") or ""
    text = title + " " + location + " " + description

    for pattern in profile["bad_phrases"]:
        m = re.search(pattern, text, re.I)
        if m:
            return "bad", f'Says "{m.group(0)}"'
    if re.search(profile["onsite_words"], location, re.I) and "remote" not in location.lower():
        return "bad", f"On-site or hybrid: {location}"
    parts = [p.strip() for p in re.split(SPLIT, location.lower())]
    parts = [p for p in parts if p]
    if parts and all(p in profile["bad_locations"] for p in parts):
        return "bad", f"Only open to: {location}"
    zones = job.get("timezones") or []
    if zones:
        if 8 in zones:
            return "good", "Open to UTC+8"
        return "bad", "Only open to other time zones"
    for pattern in profile["good_locations"]:
        if re.search(pattern, location, re.I):
            return "good", f"Location: {location}"
    for pattern in profile["good_phrases"]:
        m = re.search(pattern, text, re.I)
        if m:
            return "good", f'Says "{m.group(0)}"'
    return "unknown", "Work hours not stated"


def _salary_reason(sp):
    if sp is None:
        return "Salary not stated"
    lo, hi = sp["min"], sp["max"]
    if lo is not None and hi is not None and lo != hi:
        return f"About PHP {lo:,} to {hi:,} a month"
    if lo is not None and hi is None:
        return f"From about PHP {lo:,} a month"
    return f"About PHP {hi if hi is not None else lo:,} a month"


def score_job(job, profile):
    title = job.get("title") or ""
    description = job.get("description") or ""
    tags = job.get("tags") or []
    employment = job.get("employment") or ""

    if any(re.search(p, title, re.I) for p in profile["exclude_title_patterns"]):
        return None

    role_type, points = "other", 0
    gov = profile["gov"]
    if job.get("source") in gov["sources"]:
        if not any(re.search(p, title, re.I) for p in gov["title_patterns"]):
            return None
        role_type, points = "gov", gov["points"]
    else:
        for role in profile["roles"]:
            if any(re.search(p, title, re.I) for p in role["title_patterns"]):
                role_type, points = role["type"], role["points"]
                break

    all_text = " ".join([title, description, " ".join(tags)])
    stack = []
    stack_sum = 0
    for keyword, weight in profile["stack"].items():
        pattern = r"(?<!\w)" + re.escape(keyword) + r"(?!\w)"
        if re.search(pattern, all_text, re.I):
            stack.append(keyword)
            stack_sum += weight * 2 if re.search(pattern, title, re.I) else weight
    stack_sum = min(stack_sum, profile["stack_cap"])

    emp_text = employment + " " + title
    emp_names = [
        name for name, pattern in profile["employment_patterns"].items()
        if re.search(pattern, emp_text, re.I)
    ]

    fit = points + stack_sum + (profile["employment_points"] if emp_names else 0)
    if fit < profile["min_fit"]:
        return None

    salary = job.get("salary")
    salary_php = None
    if salary is not None and salary.get("currency") in profile["rates_to_php"]:
        rate = profile["rates_to_php"][salary["currency"]]
        factor = FACTORS[salary["period"]]
        salary_php = {
            key: None if salary.get(key) is None else round(salary[key] * rate * factor)
            for key in ("min", "max")
        }
        if role_type != "gov" and salary_php["max"] is not None and salary_php["max"] < profile["min_monthly_php"]:
            return None

    if role_type == "gov":
        hours_fit, hours_reason = "good", "Philippine office hours"
    else:
        hours_fit, hours_reason = _hours(job, profile)
    score = fit + profile["hours_points"][hours_fit]

    if role_type == "founding":
        tier = 1
    elif role_type in ("lead", "gov") or (role_type == "tech" and stack):
        tier = 2
    else:
        tier = 3

    reasons = []
    if role_type in ROLE_LABELS:
        reasons.append(ROLE_LABELS[role_type])
    if stack:
        by_weight = sorted(stack, key=lambda k: -profile["stack"][k])
        reasons.append("Matches your stack: " + ", ".join(by_weight[:6]))
    if emp_names:
        joined = ", ".join(emp_names)
        reasons.append(joined[0].upper() + joined[1:])
    reasons.append(hours_reason)
    reasons.append(_salary_reason(salary_php))

    return {
        "score": score,
        "tier": tier,
        "role_type": role_type,
        "employment": emp_names,
        "stack": stack,
        "hours_fit": hours_fit,
        "salary_php": salary_php,
        "reasons": reasons,
    }
