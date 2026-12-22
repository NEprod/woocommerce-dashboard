"""Fail before packaging copied sources or an ambiguous Alembic history."""
from pathlib import Path
import re
import warnings

from alembic.script import ScriptDirectory


def check_tree(root: Path) -> str:
    copies = []
    for directory in ("", "app", "migrations", "tests", "docs", "scripts", "unraid", "docker", "shopify", "deployment"):
        paths = (root / directory).rglob("*") if directory else root.iterdir()
        for path in paths:
            if {"__pycache__", "node_modules", ".shopify"}.intersection(path.parts):
                continue
            original = re.sub(r" (?:[2-9]|[1-9]\d+)(?=\.|$)", "", path.name, count=1)
            if original and original != path.name and path.with_name(original).exists():
                copies.append(str(path.relative_to(root)))
    if copies:
        raise ValueError(f"Review {len(copies)} numbered siblings before packaging: {sorted(copies)[:5]}")
    with warnings.catch_warnings():
        warnings.simplefilter("error", UserWarning)
        heads = ScriptDirectory(str(root / "migrations")).get_heads()
    if len(heads) != 1:
        raise ValueError(f"Expected one migration head, found {heads}")
    return heads[0]


if __name__ == "__main__":
    print("Verified source tree, migration head", check_tree(Path.cwd()))
