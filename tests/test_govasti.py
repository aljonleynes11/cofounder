from scraper.sources import govasti

FIXTURE = "tests/fixtures/govasti.html"


def load_jobs():
    with open(FIXTURE, encoding="utf-8") as f:
        return govasti.parse(f.read())


def test_parse_returns_five_jobs_in_order():
    jobs = load_jobs()
    assert [j["title"] for j in jobs] == [
        "Science Research Specialist II",
        "Junior AI Engineer (Project Technical Specialist I)",
        "Data Engineer (Project Technical Assistant IV)",
        "Project Technical Specialist V",
        "Mobile Developer (Project Technical Specialist I)",
    ]
    assert [j["expires_at"] for j in jobs] == [
        "2026-10-30T15:59:59Z",
        "2026-12-15T15:59:59Z",
        "2026-11-13T15:59:59Z",
        "2026-12-14T15:59:59Z",
        "2026-12-31T15:59:59Z",
    ]
    assert all(j["source"] == "govasti" and j["company"] == "DOST-ASTI" for j in jobs)
    assert all(j["location"] == "Quezon City" for j in jobs)


def test_first_job_has_no_role_no_grade_no_salary():
    job = load_jobs()[0]
    assert job["employment"] == ""
    assert job["salary"] is None
    assert job["url"] == "https://asti.dost.gov.ph/wp-content/uploads/Job-Posting_SRSII.pdf"
    assert job["description"] == "Computer Software Division. Apply by October 30, 2026. Full posting is a PDF."


def test_junior_ai_engineer_job():
    job = load_jobs()[1]
    assert job["employment"] == "Contract (project-based)"
    assert job["salary"] == {"min": 45694, "max": 45694, "currency": "PHP", "period": "monthly"}
    assert job["url"] == "https://asti.dost.gov.ph/wp-content/uploads/Job-Posting-PTS-I-PROPEL.pdf"
    assert job["description"] == (
        "Research and Development Division. Apply by 15 December 2026. "
        "Salary Grade 16. Full posting is a PDF."
    )


def test_data_engineer_salary_grade_13():
    job = load_jobs()[2]
    assert job["title"] == "Data Engineer (Project Technical Assistant IV)"
    assert job["salary"] == {"min": 36125, "max": 36125, "currency": "PHP", "period": "monthly"}


def test_project_technical_specialist_v_unknown_grade():
    job = load_jobs()[3]
    assert job["title"] == "Project Technical Specialist V"
    assert job["salary"] is None
    assert job["employment"] == "Contract (project-based)"


def test_mobile_developer_grade_16():
    job = load_jobs()[4]
    assert job["salary"] == {"min": 45694, "max": 45694, "currency": "PHP", "period": "monthly"}
    assert job["expires_at"] == "2026-12-31T15:59:59Z"
    assert job["description"] == (
        "Research and Development Division. Apply by December 2026. "
        "Salary Grade 16. Full posting is a PDF."
    )
