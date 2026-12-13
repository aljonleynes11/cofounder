from scraper.score import load_profile, score_job

PROFILE = {**load_profile(), "min_monthly_php": 45000}


def job(title="", description="", location="", employment="", timezones=(), salary=None):
    return {
        "title": title,
        "description": description,
        "location": location,
        "employment": employment,
        "tags": [],
        "timezones": list(timezones),
        "salary": salary,
    }


def sal(min_=None, max_=None, currency="PHP", period="monthly"):
    return {"min": min_, "max": max_, "currency": currency, "period": period}


def test_founding_engineer():
    r = score_job(job("Founding Engineer (Flutter)", "Build our app with Flutter and Supabase.", "Worldwide"), PROFILE)
    assert r["score"] == 95
    assert r["tier"] == 1
    assert r["role_type"] == "founding"
    assert r["hours_fit"] == "good"
    assert r["stack"] == ["flutter", "supabase"]


def test_flutter_est_hours_bad():
    r = score_job(job("Flutter Developer", "Must work EST hours.", "US Only"), PROFILE)
    assert r["score"] == 9
    assert r["tier"] == 2
    assert r["role_type"] == "tech"
    assert r["hours_fit"] == "bad"


def test_senior_laravel_monthly_min_only():
    r = score_job(job("Senior Laravel Developer", "PHP and Vue.", "Philippines",
                      timezones=[8], salary=sal(120000, None)), PROFILE)
    assert r["score"] == 70
    assert r["tier"] == 2
    assert r["hours_fit"] == "good"
    assert r["salary_php"] == {"min": 120000, "max": None}
    assert "From about PHP 120,000 a month" in r["reasons"]


def test_below_salary_floor_dropped():
    assert score_job(job("Flutter Developer", "", "Philippines",
                         timezones=[8], salary=sal(30000, 40000)), PROFILE) is None


def test_usd_yearly_converted():
    r = score_job(job("Flutter Developer", "", "Philippines", timezones=[8],
                      salary=sal(60000, 96000, "USD", "yearly")), PROFILE)
    assert r["score"] == 54
    assert r["salary_php"] == {"min": 320450, "max": 512720}
    assert "About PHP 320,450 to 512,720 a month" in r["reasons"]


def test_usd_hourly_unknown_hours():
    r = score_job(job("Flutter Developer", salary=sal(20, 30, "USD", "hourly")), PROFILE)
    assert r["score"] == 39
    assert r["hours_fit"] == "unknown"
    assert r["salary_php"] == {"min": 205088, "max": 307632}


def test_no_salary_reason():
    r = score_job(job("Flutter Developer", "", "Philippines"), PROFILE)
    assert r is not None
    assert "Salary not stated" in r["reasons"]


def test_customer_success_dropped():
    assert score_job(job("Customer Success Manager", "Help customers.", "Worldwide"), PROFILE) is None


def test_data_annotation_part_time():
    r = score_job(job("Data Annotation Specialist", "", "Worldwide", employment="part-time"), PROFILE)
    assert r["score"] == 45
    assert r["tier"] == 3
    assert r["role_type"] == "annotation"
    assert r["hours_fit"] == "good"
    assert r["employment"] == ["part-time"]


def test_game_qa_remote_unknown():
    r = score_job(job("Game QA Tester", "", "Remote"), PROFILE)
    assert r["score"] == 20
    assert r["tier"] == 3
    assert r["role_type"] == "playtest"
    assert r["hours_fit"] == "unknown"


def test_mt5_trading():
    r = score_job(job("MT5 Expert Advisor project", "Write an EA in MQL5."), PROFILE)
    assert r["score"] == 28
    assert r["tier"] == 3
    assert r["role_type"] == "trading"
    assert r["stack"] == ["mql5"]


def test_hiring_tag_lead():
    r = score_job(job("[Hiring] Looking for an app developer for my bakery"), PROFILE)
    assert r["score"] == 20
    assert r["tier"] == 2
    assert r["role_type"] == "lead"


def test_need_developer_lead():
    r = score_job(job("I need a developer to build an app for my business"), PROFILE)
    assert r["score"] == 20
    assert r["tier"] == 2
    assert r["role_type"] == "lead"


def test_chatbot_lead_stack():
    r = score_job(job("Need an AI chatbot for my clinic website"), PROFILE)
    assert r["score"] == 46
    assert r["tier"] == 2
    assert r["role_type"] == "lead"
    assert r["stack"] == ["ai chatbot", "chatbot"]


def test_for_hire_excluded():
    assert score_job(job("[For Hire] Flutter developer, 6 years", "Flutter"), PROFILE) is None


def test_software_engineer_no_stack_dropped():
    assert score_job(job("Software Engineer", "We use Go.", "Worldwide"), PROFILE) is None


def test_business_developer_dropped():
    assert score_job(job("Business Developer", "Sell things.", "Worldwide"), PROFILE) is None


def test_london_hybrid_bad():
    r = score_job(job("Flutter Developer", "", "London, hybrid"), PROFILE)
    assert r["score"] == 9
    assert r["hours_fit"] == "bad"


def test_remote_canada_bad():
    r = score_job(job("Flutter Developer", "", "Remote (Canada)"), PROFILE)
    assert r["score"] == 9
    assert r["hours_fit"] == "bad"


def test_netherlands_other_timezone_bad():
    r = score_job(job("Flutter Developer", "", "Netherlands", timezones=[1]), PROFILE)
    assert r["score"] == 9
    assert r["hours_fit"] == "bad"


def test_cto_us_only_bad():
    r = score_job(job("Co-Founder & CTO", "", "United States", timezones=[-5, 8]), PROFILE)
    assert r["score"] == 20
    assert r["tier"] == 1
    assert r["hours_fit"] == "bad"


def test_async_laravel_good():
    r = score_job(job("Software Engineer", "We run an async team and use Laravel.", "Remote"), PROFILE)
    assert r["score"] == 42
    assert r["tier"] == 2
    assert r["hours_fit"] == "good"


def test_floor_from_env(monkeypatch):
    monkeypatch.setenv("MIN_MONTHLY_PHP", "45000")
    assert load_profile()["min_monthly_php"] == 45000


def test_floor_default_is_zero(monkeypatch):
    monkeypatch.delenv("MIN_MONTHLY_PHP", raising=False)
    assert load_profile()["min_monthly_php"] == 0
    monkeypatch.setenv("MIN_MONTHLY_PHP", "")
    assert load_profile()["min_monthly_php"] == 0


def gov_job(title, source="govjobs", salary=None, employment="", description=""):
    j = job(title, description, employment=employment, salary=salary)
    j["source"] = source
    return j


def test_gov_information_systems_analyst():
    r = score_job(gov_job("Information Systems Analyst II", salary=sal(45694, 45694)), PROFILE)
    assert r["score"] == 35
    assert r["tier"] == 2
    assert r["role_type"] == "gov"
    assert r["hours_fit"] == "good"
    assert r["reasons"] == ["Government job", "Philippine office hours", "About PHP 45,694 a month"]


def test_gov_asti_contract():
    r = score_job(gov_job("Mobile Developer (Project Technical Specialist I)", source="govasti",
                          salary=sal(45694, 45694), employment="Contract (project-based)"), PROFILE)
    assert r["score"] == 45
    assert r["tier"] == 2
    assert r["role_type"] == "gov"
    assert r["employment"] == ["contract"]


def test_gov_est_hours_still_good():
    r = score_job(gov_job("Information Technology Officer I", description="Must work EST hours"), PROFILE)
    assert r["score"] == 35
    assert r["hours_fit"] == "good"


def test_gov_below_salary_floor_kept():
    r = score_job(gov_job("Information Systems Analyst II", salary=sal(30000, 30000)), PROFILE)
    assert r is not None
    assert r["role_type"] == "gov"
    r = score_job(gov_job("Computer Programmer I", salary=sal(31705, 31705)), PROFILE)
    assert r is not None
    assert r["role_type"] == "gov"
    assert score_job(job("Flutter Developer", "", "Philippines",
                         timezones=[8], salary=sal(30000, 40000)), PROFILE) is None


def test_gov_non_tech_titles_dropped():
    for title, salary in [("NURSE I", sal(42178, 42178)),
                          ("Administrative Officer II", None),
                          ("Information Officer III", sal(53818, 53818)),
                          ("Data Entry Machine Operator II", None)]:
        assert score_job(gov_job(title, salary=salary), PROFILE) is None, title


def test_non_gov_source_keeps_normal_roles():
    j = job("Flutter Developer")
    j["source"] = "remoteok"
    assert score_job(j, PROFILE)["role_type"] == "tech"
