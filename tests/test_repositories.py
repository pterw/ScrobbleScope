# tests/test_repositories.py
import json
import logging
from unittest.mock import AsyncMock, patch

import pytest

from scrobblescope.cache import (
    batch_lookup_metadata,
    batch_persist_metadata,
    get_db_connection,
)
from tests.album_metadata import spotify_metadata

# --- DB helper tests ---


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("patch_target", "expected_label"),
    [
        ("scrobblescope.cache.asyncpg", "asyncpg-missing"),
        ("scrobblescope.cache._DATABASE_URL", "missing-env-var"),
    ],
    ids=["no_asyncpg", "no_database_url"],
)
async def test_get_db_connection_returns_none_when_unconfigured(
    patch_target, expected_label, caplog
):
    """
    GIVEN asyncpg is absent or DATABASE_URL is unset
    WHEN get_db_connection is called
    THEN it returns None immediately and logs the classification label.
    """
    with patch(patch_target, None):
        with caplog.at_level(logging.INFO):
            result = await get_db_connection()
    assert result is None
    assert expected_label in caplog.text


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("max_attempts", "exc", "expected_sleeps"),
    [
        (1, Exception("connection refused"), 0),
        (3, Exception("connection refused"), 2),
        (2, TimeoutError(), 1),
    ],
    ids=["single_attempt_error", "retry_exhausted_error", "timeout_error"],
)
async def test_get_db_connection_exhausts_attempts_and_returns_none(
    max_attempts, exc, expected_sleeps, caplog
):
    """
    GIVEN DATABASE_URL is set and every asyncpg.connect attempt raises an error
    or TimeoutError
    WHEN get_db_connection exhausts DB_CONNECT_MAX_ATTEMPTS
    THEN it sleeps between retries, returns None, and logs db-down.
    """
    with patch("scrobblescope.cache._DATABASE_URL", "postgres://bad:bad@localhost/bad"):
        with patch.dict(
            "os.environ",
            {
                "DB_CONNECT_MAX_ATTEMPTS": str(max_attempts),
                "DB_CONNECT_BASE_DELAY_SECONDS": "0",
                "DB_CONNECT_TIMEOUT_SECONDS": "1",
            },
        ):
            with (
                patch("scrobblescope.cache.asyncpg") as mock_asyncpg,
                patch(
                    "scrobblescope.cache.asyncio.sleep", new_callable=AsyncMock
                ) as mock_sleep,
            ):
                mock_asyncpg.connect = AsyncMock(side_effect=exc)
                with caplog.at_level(logging.INFO):
                    result = await get_db_connection()
    assert result is None
    assert mock_asyncpg.connect.await_count == max_attempts
    assert mock_sleep.await_count == expected_sleeps
    assert "db-down" in caplog.text


@pytest.mark.asyncio
async def test_get_db_connection_retries_then_succeeds():
    """
    GIVEN DATABASE_URL is set and the first connection attempt fails
    WHEN a subsequent retry succeeds
    THEN get_db_connection should return the connection object.
    """
    mock_conn = AsyncMock()
    with patch(
        "scrobblescope.cache._DATABASE_URL",
        "postgres://good:good@localhost/good",
    ):
        with patch.dict(
            "os.environ",
            {
                "DB_CONNECT_MAX_ATTEMPTS": "3",
                "DB_CONNECT_BASE_DELAY_SECONDS": "0",
            },
        ):
            with (
                patch("scrobblescope.cache.asyncpg") as mock_asyncpg,
                patch(
                    "scrobblescope.cache.asyncio.sleep", new_callable=AsyncMock
                ) as mock_sleep,
            ):
                mock_asyncpg.connect = AsyncMock(
                    side_effect=[Exception("temporary fail"), mock_conn]
                )
                result = await get_db_connection()
    assert result is mock_conn
    assert mock_asyncpg.connect.await_count == 2
    mock_sleep.assert_awaited_once_with(0.0)


@pytest.mark.asyncio
async def test_get_db_connection_passes_explicit_timeout_to_asyncpg():
    """
    GIVEN DATABASE_URL is set and DB_CONNECT_TIMEOUT_SECONDS is configured
    WHEN get_db_connection calls asyncpg.connect
    THEN it passes that value as the timeout kwarg -- asyncpg.connect has no
        caller-set timeout otherwise, so an unreachable host (a paused
        container answers no SYN-ACK, rather than refusing) hangs for
        asyncpg's own 60s default per attempt instead of failing fast.
    """
    mock_conn = AsyncMock()
    with patch(
        "scrobblescope.cache._DATABASE_URL",
        "postgres://good:good@localhost/good",
    ):
        with patch.dict(
            "os.environ",
            {"DB_CONNECT_TIMEOUT_SECONDS": "2.5"},
        ):
            with patch("scrobblescope.cache.asyncpg") as mock_asyncpg:
                mock_asyncpg.connect = AsyncMock(return_value=mock_conn)
                result = await get_db_connection()
    assert result is mock_conn
    mock_asyncpg.connect.assert_awaited_once_with(
        "postgres://good:good@localhost/good", timeout=2.5
    )


@pytest.mark.asyncio
async def test_batch_lookup_metadata_empty_keys():
    """
    GIVEN an empty list of keys
    WHEN batch_lookup_metadata is called
    THEN it should return an empty dict without making a DB call.
    """
    mock_conn = AsyncMock()
    result = await batch_lookup_metadata(mock_conn, [])
    assert result == {}
    mock_conn.fetch.assert_not_awaited()


@pytest.mark.asyncio
async def test_batch_persist_metadata_empty_rows():
    """
    GIVEN no albums
    WHEN batch_persist_metadata is called
    THEN it should return immediately without making a DB call.
    """
    mock_conn = AsyncMock()
    await batch_persist_metadata(mock_conn, {})
    mock_conn.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_batch_persist_metadata_upsert_call_shape():
    """
    GIVEN a mapping of albums
    WHEN batch_persist_metadata is called
    THEN it should execute a single INSERT ... unnest() statement
    with the correct array parameters.
    """
    mock_conn = AsyncMock()
    albums = {
        ("artist1", "album1"): spotify_metadata(
            "sp1", "2025-01-01", "https://img/1.jpg", {"track a": 200}
        ),
        ("artist2", "album2"): spotify_metadata("sp2", "2024-06-15", None, {}),
    }

    await batch_persist_metadata(mock_conn, albums)

    mock_conn.execute.assert_awaited_once()
    call_args = mock_conn.execute.call_args
    sql = call_args[0][0]
    assert "INSERT INTO spotify_cache" in sql
    assert "unnest" in sql
    assert "ON CONFLICT" in sql
    # Verify array parameters
    assert call_args[0][1] == ["artist1", "artist2"]
    assert call_args[0][2] == ["album1", "album2"]
    assert call_args[0][3] == ["sp1", "sp2"]
    # track_durations should be JSON strings
    td_param = call_args[0][6]
    assert json.loads(td_param[0]) == {"track a": 200}
    assert json.loads(td_param[1]) == {}
