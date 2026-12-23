"""Runs the modules of `web/static/js/` that need no page in Node.

Node is not a dependency of the project: without it, the tests that use `run_js` are skipped.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from tonematch.web import server

NODE = shutil.which("node")


@pytest.fixture(scope="session")
def run_js(tmp_path_factory):
    """Run `setup` and return the value of `expression`. The module `name` is available as `m`."""
    if NODE is None:
        pytest.skip("Node is not installed")
    folder = tmp_path_factory.mktemp("js")
    shutil.copytree(Path(server.__file__).parent / "static" / "js", folder, dirs_exist_ok=True)
    (folder / "package.json").write_text('{"type": "module"}')  # so that Node reads them as ESM

    def run(name: str, expression: str, setup: str = ""):
        module = json.dumps((folder / name).as_uri())
        script = f"import * as m from {module};{setup};console.log(JSON.stringify({expression}));"
        result = subprocess.run(
            [NODE, "--input-type=module", "-e", script],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    return run
