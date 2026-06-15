"""Smoke tests — each example script should at least parse / import cleanly."""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"


@pytest.mark.parametrize(
    "name",
    [
        "kenya_maize.py",
        "tanzania_maize.py",
        "south_africa_maize.py",
        "us_wheat_kansas.py",
        "italy_wine_sicilia.py",
        "bulgaria_wheat.py",
        "romania_wheat.py",
        "kenya_pineapple.py",
    ],
)
def test_example_parses(name):
    p = EXAMPLES_DIR / name
    assert p.exists(), f"missing example: {name}"
    ast.parse(p.read_text(encoding="utf-8"))
