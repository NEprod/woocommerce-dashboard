"""Package only one reviewed migration lineage and no copied sources."""
from pathlib import Path

import pytest

from scripts.check_source import check_tree


def test_repository_is_clean_for_packaging():
    assert check_tree(Path(__file__).resolve().parents[1])


def test_duplicate_script_and_unrelated_numbered_file(tmp_path):
    versions = tmp_path / 'migrations' / 'versions'
    versions.mkdir(parents=True)
    first = versions / 'one.py'
    first.write_text("revision = 'first'\ndown_revision = None\n")
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "Sample 2.txt").touch()
    assert check_tree(tmp_path) == 'first'
    copied = versions / 'one 2.py'
    copied.write_text(first.read_text())
    with pytest.raises(ValueError, match="numbered siblings"):
        check_tree(tmp_path)
    copied.rename(versions / 'unexpected.py')
    with pytest.raises(UserWarning, match="present more than once"):
        check_tree(tmp_path)


def test_two_independent_heads_block_build(tmp_path):
    versions = tmp_path / 'migrations' / 'versions'
    versions.mkdir(parents=True)
    for name in ('one', 'two'):
        (versions / (name + '.py')).write_text(f"revision = '{name}'\ndown_revision = None\n")
    with pytest.raises(ValueError, match="Expected one migration head"):
        check_tree(tmp_path)
