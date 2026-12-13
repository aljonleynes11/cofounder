"""DOST-ASTI careers page: HTML tables of project postings with PDF links."""

import calendar
import os
import re
from datetime import datetime, timezone

from scraper.normalize import clean, fetch_text, make_job, make_salary

URL = "https://asti.dost.gov.ph/transparency/careers/"
PEM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "globalsign_r46_ov_2025.pem")

TABLE = re.compile(r"<table\b.*?</table>", re.S | re.I)
ROW = re.compile(r"<tr\b.*?</tr>", re.S | re.I)
TH = re.compile(r"<th\b[^>]*>(.*?)</th>", re.S | re.I)
TD = re.compile(r"<td\b[^>]*>(.*?)</td>", re.S | re.I)
HREF = re.compile(r'href="([^"]+)"', re.I)
DATE_MDY = re.compile(r"^([A-Za-z]+) (\d{1,2}), (\d{4})$")
DATE_DMY = re.compile(r"^(\d{1,2}) ([A-Za-z]+) (\d{4})$")
DATE_MY = re.compile(r"^([A-Za-z]+) (\d{4})$")

GRADES = {
    "Project Technical Assistant IV": 13,
    "Project Technical Assistant VI": 15,
    "Project Technical Specialist I": 16,
    "Project Technical Specialist II": 17,
    "Project Technical Specialist III": 18,
    "Project Technical Specialist IV": 19,
}
# Step 1, DBM National Budget Circular 601 (EO 64 third tranche, from 2026-01-01). The fourth tranche starts 2027-01-01: update then.
STEP1 = {13: 36125, 15: 42178, 16: 45694, 17: 49562, 18: 53818, 19: 59153}


def fetch():
    return [fetch_text(URL, verify=PEM)]


def _month(name):
    for fmt in ("%B", "%b"):
        try:
            return datetime.strptime(name, fmt).month
        except ValueError:
            pass
    return None


def _deadline(text):
    """Return (year, month, day) for 'October 30, 2026', '15 December 2026' or 'December 2026'."""
    m = DATE_MDY.match(text)
    if m and _month(m.group(1)):
        return int(m.group(3)), _month(m.group(1)), int(m.group(2))
    m = DATE_DMY.match(text)
    if m and _month(m.group(2)):
        return int(m.group(3)), _month(m.group(2)), int(m.group(1))
    m = DATE_MY.match(text)
    if m and _month(m.group(1)):
        year, month = int(m.group(2)), _month(m.group(1))
        return year, month, calendar.monthrange(year, month)[1]
    return None


def parse(text):
    posted = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    jobs = []
    for table in TABLE.findall(text):
        has_role = "Role" in [clean(h) for h in TH.findall(table)]
        for row in ROW.findall(table):
            cells = [clean(c) for c in TD.findall(row)]
            link = HREF.search(row)
            if len(cells) != 5 or not link:
                continue
            deadline = _deadline(cells[3])
            if deadline is None:
                continue
            year, month, day = deadline
            position, division = cells[0], cells[2]
            role = cells[1] if has_role else ""
            title = f"{role} ({position})" if role else position
            grade = GRADES.get(position)
            salary = None
            if grade is not None:
                pay = STEP1[grade]
                salary = make_salary(pay, pay, "PHP", "monthly")
            description = f"{division}. Apply by {cells[3]}."
            if grade is not None:
                description += f" Salary Grade {grade}."
            description += " Full posting is a PDF."
            jobs.append(make_job(
                "govasti",
                title=title,
                company="DOST-ASTI",
                url=link.group(1),
                posted_at=posted,
                expires_at=f"{year:04d}-{month:02d}-{day:02d}T23:59:59+08:00",
                description=description,
                location="Quezon City",
                employment="Contract (project-based)" if position.startswith("Project ") else "",
                salary=salary,
            ))
    return [j for j in jobs if j is not None]
