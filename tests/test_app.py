import pathlib, shutil
from streamlit.testing.v1 import AppTest

ROOT = pathlib.Path(__file__).parent.parent

def test_demo_mode_opens_and_counts_add_up(tmp_path):
    shutil.copy(ROOT / "app.py", tmp_path)
    shutil.copytree(ROOT / "sample", tmp_path / "sample")
    app = AppTest.from_file(str(tmp_path / "app.py")).run(timeout=30)
    assert not app.exception
    assert "made up" in app.info[0].value
    total, ready, check, blocked = (int(m.value) for m in app.metric)
    assert total == ready + check + blocked == 7
