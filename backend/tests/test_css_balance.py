"""Every stylesheet has balanced braces: one missing `}` silently drops every rule after it."""

from pathlib import Path

import pytest

CSS = sorted((Path(__file__).resolve().parents[1] / "app" / "static" / "css").glob("*.css"))


@pytest.mark.parametrize("path", CSS, ids=lambda p: p.name)
def test_braces_balance(path: Path) -> None:
    depth = 0
    for number, line in enumerate(path.read_text().splitlines(), 1):
        depth += line.count("{") - line.count("}")
        assert depth >= 0, f"{path.name}:{number} closes a block that is not open"
    assert depth == 0, f"{path.name} leaves {depth} block(s) open"
