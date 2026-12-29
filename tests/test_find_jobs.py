import sys, pathlib
from datetime import date
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from find_jobs import build, find_proof, text_of

def job(title="Data Engineer", desc="<li>Build pipelines in Snowflake</li>", company="Acme", link="acme.com",
        posted="2026-12-20", url="https://acme.com/job"):
    return {"job_title_raw": title, "description": desc, "company_name": company, "company_link": link,
            "date_posted": posted, "application_link": url, "locations": [],
            "company_data": {"size_range": {"min": 201, "max": 500}, "industries": ["Retail"]}}

def one(j, types={}):
    return build([j], types, today=date(2026, 12, 28))[0]

def test_real_use_is_contact():
    assert one(job())["decision"] == "contact"

def test_snowflake_schema_is_not_the_product():
    assert find_proof("Model star and snowflake schemas")[0] == []

def test_data_fabric_is_not_microsoft_fabric():
    assert find_proof("Design our enterprise data fabric")[0] == []

def test_nice_to_have_is_only_check():
    assert one(job(desc="<li>Snowflake or similar warehouse</li>"))["decision"] == "check"

def test_strong_line_beats_weak_line():
    assert find_proof("Databricks preferred\nRun our Databricks lakehouse")[1] == "strong"

def test_it_services_firm_is_blocked():
    assert one(job(), {"acme.com": ("it_services", "IT firm")})["decision"] == "don't contact"

def test_citizenship_is_blocked():
    assert one(job(desc="<li>Use Databricks</li><li>U.S. citizenship required</li>"))["decision"] == "don't contact"

def test_old_job_is_blocked():
    assert one(job(posted="2026-12-01"))["decision"] == "don't contact"

def test_two_jobs_become_one_company():
    rows = build([job(), job(title="Data Architect", link="https://www.acme.com")], {}, today=date(2026, 12, 28))
    assert len(rows) == 1 and rows[0]["open_jobs_found"] == 2

def test_closed_job_page_is_blocked():
    row = build([job()], {}, today=date(2026, 12, 28), checks={"acme.com": {"status": "closed"}})[0]
    assert row["decision"] == "don't contact"

def test_short_text_without_the_tool_is_a_check_not_a_no():
    assert one(job(desc="<li>Build pipelines</li>"))["decision"] == "check"

def test_hand_reading_beats_the_rules():
    hand = {"acme.com": {"status": "open", "hand_decision": "don't contact", "hand_reason": "Asks agencies not to write"}}
    row = build([job()], {}, today=date(2026, 12, 28), checks=hand)[0]
    assert (row["decision"], row["reason"]) == ("don't contact", "Asks agencies not to write")

def test_closed_page_beats_hand_reading():
    hand = {"acme.com": {"status": "closed", "hand_decision": "contact", "hand_reason": "x"}}
    assert build([job()], {}, today=date(2026, 12, 28), checks=hand)[0]["decision"] == "don't contact"

def test_page_that_refuses_agencies_is_blocked():
    text = "<li>Use Snowflake</li><li>NOTICE TO AGENCIES: please do not contact our employees to solicit your services</li>"
    assert one(job(desc=text))["decision"] == "don't contact"
