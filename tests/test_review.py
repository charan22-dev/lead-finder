import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import review

LEADS = [{"company": "Acme", "website": "acme.com", "ready": "yes"}, {"company": "Bolt", "website": "bolt.com", "ready": "yes"}]
SENDER = {"your_name": "Asha Rao", "your_firm": "Demo Data", "similar_project": "We moved a retailer to Snowflake", "postal_address": "1 MG Road, Bengaluru"}

def test_fill_puts_details_in_and_reports_what_is_missing():
    body = "Hi, I'm [your name] at [your firm]. [similar project]."
    assert review.fill(body, SENDER) == "Hi, I'm Asha Rao at Demo Data. We moved a retailer to Snowflake."
    assert review.missing(review.fill(body, {**SENDER, "your_firm": " "})) == ["[your firm]"]

def test_footer_has_what_us_law_needs():
    foot = review.fill(review.FOOTER, SENDER)
    assert "sales email" in foot and "1 MG Road" in foot and "won't write again" in foot

def test_only_approved_emails_are_exported(tmp_path):
    review.save_review(tmp_path, "acme.com", "Acme", "approved", "Hello", "Body")
    review.save_review(tmp_path, "bolt.com", "Bolt", "rejected", "Hello", "Body")
    assert [r["website"] for r in review.ready_to_send(tmp_path, LEADS)] == ["acme.com"]

def test_changing_your_mind_replaces_the_old_answer(tmp_path):
    review.save_review(tmp_path, "acme.com", "Acme", "approved", "Hello", "Body")
    review.save_review(tmp_path, "acme.com", "Acme", "rejected", "Hello", "Body")
    assert review.ready_to_send(tmp_path, LEADS) == []
    assert len(review.reviews(tmp_path)) == 1

def test_opt_out_beats_an_earlier_approval(tmp_path):
    review.save_review(tmp_path, "acme.com", "Acme", "approved", "Hello", "Body")
    review.add_opt_out(tmp_path, "https://www.Acme.com/", "Acme", "Asked us to stop")
    assert review.ready_to_send(tmp_path, LEADS) == []
    assert review.is_blocked(tmp_path, "acme.com")

def test_opt_out_is_logged_once(tmp_path):
    for _ in range(2):
        review.add_opt_out(tmp_path, "acme.com", "Acme", "Asked us to stop")
    assert len(review.opt_outs(tmp_path)) == 1

def test_email_with_a_blank_left_in_is_not_exported(tmp_path):
    review.save_review(tmp_path, "acme.com", "Acme", "approved", "Hello", "I'm [your name]")
    assert review.ready_to_send(tmp_path, LEADS) == []

def test_lead_that_is_no_longer_ready_is_not_exported(tmp_path):
    review.save_review(tmp_path, "acme.com", "Acme", "approved", "Hello", "Body")
    assert review.ready_to_send(tmp_path, [{**LEADS[0], "ready": "no - open the job page first"}]) == []
