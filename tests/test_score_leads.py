import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from score_leads import RULES, rank, score

BASE = {"decision": "contact", "outside_help": "no", "job_page": "not checked", "building_new": "no", "days_old": "15",
        "job_title": "Data Engineer", "platforms": "Snowflake", "open_jobs_found": "1", "employees": "1001-5000",
        "company": "Acme", "website": "acme.com", "posted_on": "2026-12-20", "note": "", "proof_quote": "",
        "proof_link": "", "industry": "", "state": ""}

def test_points_add_up_to_100():
    assert sum(points for points, _, _ in RULES) == 100

def test_no_signals_scores_zero():
    assert score(BASE) == (0, "")

def test_outside_help_beats_fresh_date():
    assert score({**BASE, "outside_help": "yes"})[0] > score({**BASE, "days_old": "1"})[0]

def test_unchecked_page_is_never_ready():
    assert rank([BASE])[0]["ready"].startswith("no")

def test_blocked_company_never_ranked():
    assert rank([{**BASE, "decision": "don't contact"}]) == []
