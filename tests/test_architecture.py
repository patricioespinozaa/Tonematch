"""Enforce the layers described in docs/architecture.md."""

import ast
from pathlib import Path

import pytest

PACKAGE = Path(__file__).parents[1] / "src" / "tonematch"

# What each layer can import from the rest of tonematch. A new package or top-level
# module must be added here and to docs/architecture.md.
ALLOWED = {
    "audio": set(),
    "analysis": set(),
    "catalog": set(),
    "separation": set(),
    "songs": {"catalog"},
    "advise": {"catalog", "songs"},
    "tabs": set(),
    "recommend": {"analysis", "catalog"},
    "service": {
        "audio",
        "analysis",
        "catalog",
        "recommend",
        "separation",
        "songs",
        "advise",
        "tabs",
    },
    "report": {"analysis", "service"},
    "evaluation": {"service"},
    "web": {"audio", "analysis", "catalog", "recommend", "songs", "service", "report"},
    "cli": {
        "audio",
        "analysis",
        "catalog",
        "recommend",
        "separation",
        "songs",
        "advise",
        "service",
        "report",
        "evaluation",
        "web",
    },
}


def layer_of(path: Path) -> str:
    return path.relative_to(PACKAGE).parts[0].removesuffix(".py")


def imported_layers(source: str, package: str) -> set[str]:
    """Return the tonematch layers that `source`, a module of `package`, imports."""
    names = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                parents = package.split(".")[: len(package.split(".")) - node.level + 1]
                base = ".".join([*parents, base]).rstrip(".")
            names |= {f"{base}.{alias.name}" for alias in node.names}
    parts = [name.split(".") for name in names]
    # Dunder names, such as tonematch.__version__, are not layers.
    return {p[1] for p in parts if p[0] == "tonematch" and len(p) > 1 and p[1][:2] != "__"}


MODULES = sorted(p for p in PACKAGE.rglob("*.py") if p != PACKAGE / "__init__.py")


@pytest.mark.parametrize("path", MODULES, ids=lambda p: p.relative_to(PACKAGE).as_posix())
def test_module_imports_only_allowed_layers(path):
    layer = layer_of(path)
    assert layer in ALLOWED, f"declare the layer '{layer}' here and in docs/architecture.md"
    package = ".".join(["tonematch", *path.relative_to(PACKAGE).parent.parts])
    forbidden = imported_layers(path.read_text(encoding="utf-8"), package) - {layer}
    forbidden -= ALLOWED[layer]
    assert not forbidden, f"{layer} cannot import {sorted(forbidden)}"


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("import tonematch.web.server", {"web"}),
        ("from tonematch import service, __version__", {"service"}),
        ("from tonematch.audio.io import load_audio", {"audio"}),
        ("def f():\n    from ..recommend import engine", {"recommend"}),
        ("from . import spectrum", {"analysis"}),
        ("from .. import cli", {"cli"}),
        ("import numpy as np\nfrom scipy import signal", set()),
    ],
)
def test_imported_layers_reads_every_import_form(source, expected):
    assert imported_layers(source, "tonematch.analysis") == expected
