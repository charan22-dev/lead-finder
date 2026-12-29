import pathlib, shutil
import pytest
from streamlit.testing.v1 import AppTest

ROOT = pathlib.Path(__file__).parent.parent
SENDER = "your_name,your_firm,similar_project,postal_address\nAsha,Demo Data,We did this for a retailer,1 MG Road\n"

@pytest.fixture
def demo(tmp_path):
    shutil.copy(ROOT / "app.py", tmp_path)
    shutil.copytree(ROOT / "sample", tmp_path / "sample", ignore=shutil.ignore_patterns("reviews.csv", "opt_outs.csv", "sender.csv"))
    return tmp_path

def start(folder):
    app = AppTest.from_file(str(folder / "app.py")).run(timeout=30)
    assert not app.exception
    return app

def button(app, text):
    return next(b for b in app.button if b.label == text)

def test_demo_mode_opens_and_counts_add_up(demo):
    app = start(demo)
    assert "made up" in app.info[0].value
    total, ready, check, blocked = (int(m.value) for m in app.metric)
    assert total == ready + check + blocked == 14

def test_cannot_approve_until_sender_is_filled_in(demo):
    assert button(start(demo), "Approve").disabled

def test_approve_then_never_contact(demo):
    (demo / "sample/data/sender.csv").write_text(SENDER)
    app = button(start(demo), "Approve").click().run()
    assert any("1 approved" in m.value for m in app.markdown)
    app = button(app, "Never contact").click().run()
    assert any("0 approved" in m.value for m in app.markdown)
    assert any("opted out" in e.value for e in app.error)
