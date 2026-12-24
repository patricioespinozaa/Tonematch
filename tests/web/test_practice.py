"""Practice view (F0012, F0014): runs the JavaScript tests and checks what the server delivers."""

import shutil
import subprocess
from pathlib import Path

import pytest

from tonematch.web import server

ROOT = Path(__file__).parents[2]
STATIC = Path(server.__file__).parent / "static"


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node 22 or later")
@pytest.mark.parametrize("name", ["practice.test.mjs", "neck.test.mjs", "guitar.test.mjs"])
def test_practice_logic(name):
    result = subprocess.run(
        ["node", "--test", str(Path(__file__).with_name(name))],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_practice_asset_is_served():
    for path in (STATIC / "js" / "practice").rglob("*.js"):
        name = path.relative_to(STATIC).as_posix()
        assert server.STATIC_FILES[f"/{name}"] == name
    assert server.STATIC_FILES["/examples/riff-de-ejemplo.json"] == "examples/riff-de-ejemplo.json"


def test_example_of_the_view_is_the_documented_one():
    # examples/ is not installed with the package, so the view has its own copy.
    name = "riff-de-ejemplo.json"
    served = (STATIC / "examples" / name).read_text(encoding="utf-8")
    assert served == (ROOT / "examples" / "tabs" / name).read_text(encoding="utf-8")
