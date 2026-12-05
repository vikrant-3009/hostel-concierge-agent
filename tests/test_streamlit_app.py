import os
from pathlib import Path
import subprocess
import sys

import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[1]
APP_PATH = PROJECT_ROOT / "frontend" / "streamlit_app.py"


@pytest.mark.parametrize("from_frontend", [True, False])
def test_streamlit_starts_outside_project_root(tmp_path, from_frontend):
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    env["OPENAI_API_KEY"] = "test-key"
    code = (
        "from streamlit.testing.v1 import AppTest\n"
        f"app = AppTest.from_file({str(APP_PATH)!r}).run()\n"
        "assert not app.exception, [e.message for e in app.exception]\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=APP_PATH.parent if from_frontend else tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
