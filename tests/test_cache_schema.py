import ast
from pathlib import Path

INIT_DB_SOURCE = Path("init_db.py").read_text(encoding="utf-8")


def _string_constants():
    """Every string literal in init_db.py, so a statement can be searched
    for regardless of which conn.execute() call it lives in."""
    tree = ast.parse(INIT_DB_SOURCE)
    return [
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    ]


def test_migrates_spotify_cache_for_multi_provider_rows():
    """
    GIVEN init_db.py schema SQL constants
    WHEN inspected for spotify_cache migration clauses
    THEN the ALTER TABLE statement adds all multi-provider columns and drops
    the NOT NULL constraint on spotify_id.
    """
    constants = _string_constants()
    for clause in (
        "ADD COLUMN IF NOT EXISTS provider TEXT",
        "ADD COLUMN IF NOT EXISTS provider_album_id TEXT",
        "ADD COLUMN IF NOT EXISTS provider_url TEXT",
        "ADD COLUMN IF NOT EXISTS provider_artist TEXT",
        "ADD COLUMN IF NOT EXISTS provider_title TEXT",
        "ALTER COLUMN spotify_id DROP NOT NULL",
    ):
        assert any(
            "ALTER TABLE spotify_cache" in c and clause in c for c in constants
        ), f"missing ALTER TABLE spotify_cache clause: {clause}"


def test_backfills_provider_for_existing_rows():
    constants = _string_constants()
    assert any(
        "UPDATE spotify_cache" in c and "SET provider" in c and "provider_album_id" in c
        for c in constants
    )


def test_creates_original_release_cache_table():
    constants = _string_constants()
    matches = [
        c for c in constants if "CREATE TABLE IF NOT EXISTS original_release_cache" in c
    ]
    assert matches, "original_release_cache table statement not found"
    stmt = matches[0]
    for column in (
        "artist_norm",
        "album_norm",
        "mb_release_group",
        "original_release",
        "checked_at",
        "PRIMARY KEY (artist_norm, album_norm)",
    ):
        assert column in stmt
