"""3D guitar of the practice view (F0014): what the server delivers for it."""

import hashlib
import re
from pathlib import Path

import pytest

from tonematch.web import server

STATIC = Path(server.__file__).parent / "static"
GUITAR = STATIC / "js" / "practice" / "guitar"
# SHA-256 of the files published in npm as three 0.188.0 (ADR-0007).
THREE = {
    "three.core.js": "d1b39908842386771ba74ea324af1e0e9778f9c3667a95fb2e4bef07038519a7",
    "three.module.js": "39285d39d35cc2200d6f702a4ecdd72289ee905fdc47efee823b3b254221e25d",
}


@pytest.mark.parametrize("name", THREE)
def test_library_is_served_as_published(name):
    path = f"vendor/three/{name}"
    assert server.STATIC_FILES[f"/{path}"] == path
    assert hashlib.sha256((STATIC / path).read_bytes()).hexdigest() == THREE[name]


def test_library_keeps_its_license():
    assert "MIT License" in (STATIC / "vendor" / "three" / "LICENSE").read_text(encoding="utf-8")


def test_library_loads_only_with_the_3d_view():
    # A static import from the rest of the interface would load 2 MB for everyone.
    static_import = re.compile(
        r"""^import .*from "[^"]*(three|guitar/(scene|model|mesh))[^"]*";""", re.MULTILINE
    )
    modules = [p for p in STATIC.rglob("*.js") if "vendor" not in p.parts and p.parent != GUITAR]
    assert [p.name for p in modules if static_import.search(p.read_text(encoding="utf-8"))] == []


def test_guitar_requests_nothing_from_outside():
    for path in GUITAR.glob("*.js"):
        assert "://" not in path.read_text(encoding="utf-8"), path.name
