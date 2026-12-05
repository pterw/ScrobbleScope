"""Unit tests for scripts.testing.concurrent_users_test.

All tests use mocked HTTP sessions or patched imports; no live server is
required.  Each test is designed to fail if the function under test is
deleted (no vacuous tests per AGENTS.md anti-pattern rules).
"""

from __future__ import annotations

import sys
import threading
from unittest.mock import MagicMock, patch

from scripts.testing.concurrent_users_test import (
    ConcurrentResult,
    main,
    print_aggregate,
    run_thread,
)

# ---------------------------------------------------------------------------
# run_thread
# ---------------------------------------------------------------------------


def test_run_thread_records_success():
    """
    GIVEN submit_job returning 'job-1' and poll_until_complete returning a
    progress=100 payload with status='done'
    WHEN run_thread is called for thread_index=1
    THEN the appended result records thread_index=1, http_status=200,
    job_id='job-1', final_state='done', error=None, and elapsed_seconds >= 0.
    """
    session = MagicMock()
    results: list[ConcurrentResult] = []
    # Barrier(1) releases immediately when the single thread calls wait().
    barrier = threading.Barrier(1)

    with (
        patch(
            "scripts.testing.concurrent_users_test.submit_job",
            return_value="job-1",
        ),
        patch(
            "scripts.testing.concurrent_users_test.poll_until_complete",
            return_value={"progress": 100, "status": "done"},
        ),
    ):
        run_thread(
            session=session,
            base_url="http://localhost",
            username="user1",
            year=2024,
            sort_by="playcount",
            release_scope="same",
            min_plays=10,
            min_tracks=3,
            timeout_seconds=60,
            poll_interval=0,
            thread_index=1,
            results=results,
            barrier=barrier,
        )

    assert len(results) == 1
    result = results[0]
    assert result.thread_index == 1
    assert result.http_status == 200
    assert result.job_id == "job-1"
    assert result.final_state == "done"
    assert result.error is None
    assert result.elapsed_seconds >= 0


def test_run_thread_records_error_on_exception():
    """
    GIVEN submit_job raising RuntimeError('connection refused')
    WHEN run_thread is called
    THEN the result has the error message in result.error and no exception
    propagates out of run_thread.
    """
    session = MagicMock()
    results: list[ConcurrentResult] = []
    barrier = threading.Barrier(1)

    with patch(
        "scripts.testing.concurrent_users_test.submit_job",
        side_effect=RuntimeError("connection refused"),
    ):
        # Must not raise -- exceptions are captured into result.error.
        run_thread(
            session=session,
            base_url="http://localhost",
            username="user1",
            year=2024,
            sort_by="playcount",
            release_scope="same",
            min_plays=10,
            min_tracks=3,
            timeout_seconds=60,
            poll_interval=0,
            thread_index=1,
            results=results,
            barrier=barrier,
        )

    assert len(results) == 1
    assert "connection refused" in results[0].error


# ---------------------------------------------------------------------------
# print_aggregate
# ---------------------------------------------------------------------------


def test_print_aggregate_counts(capsys):
    """
    GIVEN a list of 3 ConcurrentResult objects (2 completed, 1 failed)
    WHEN print_aggregate is called
    THEN stdout reports completed=2 and failed=1.
    """
    results = [
        ConcurrentResult(
            thread_index=1,
            http_status=200,
            job_id="j1",
            elapsed_seconds=1.0,
            final_state="done",
            error=None,
        ),
        ConcurrentResult(
            thread_index=2,
            http_status=200,
            job_id="j2",
            elapsed_seconds=2.0,
            final_state="done",
            error=None,
        ),
        ConcurrentResult(
            thread_index=3,
            http_status=None,
            job_id=None,
            elapsed_seconds=0.5,
            final_state=None,
            error="timeout",
        ),
    ]
    print_aggregate(results)

    captured = capsys.readouterr()
    assert "completed=2" in captured.out
    assert "failed=1" in captured.out


# ---------------------------------------------------------------------------
# main -- worker orchestration
# ---------------------------------------------------------------------------


def test_main_runs_one_thread_and_session_per_worker_and_closes_all(
    monkeypatch, capsys
):
    """
    GIVEN requests.Session and threading.Thread are patched and --base-url
    has a trailing slash
    WHEN main() runs with --concurrency 3
    THEN it spawns 3 run_thread workers (thread_index 1..3) sharing a single
    3-party Barrier and distinct Session objects with stripped base_url, starts
    and joins every thread, closes every session, and prints the aggregate.
    """
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "concurrent",
            "--concurrency",
            "3",
            "--base-url",
            "http://localhost:5000/",
            "--username",
            "testuser",
            "--year",
            "2024",
        ],
    )
    created_sessions = [MagicMock() for _ in range(3)]
    created_threads = [MagicMock() for _ in range(3)]

    with (
        patch(
            "scripts.testing.concurrent_users_test.threading.Thread",
            side_effect=created_threads,
        ) as mock_thread_cls,
        patch(
            "scripts.testing.concurrent_users_test.requests.Session",
            side_effect=created_sessions,
        ),
    ):
        main()

    assert mock_thread_cls.call_count == 3
    calls = mock_thread_cls.call_args_list
    assert all(call.kwargs["target"] is run_thread for call in calls)
    worker_kwargs = [call.kwargs["kwargs"] for call in calls]
    assert [kw["thread_index"] for kw in worker_kwargs] == [1, 2, 3]
    assert [kw["session"] for kw in worker_kwargs] == created_sessions
    for kw in worker_kwargs:
        assert kw["base_url"] == "http://localhost:5000"
        assert kw["username"] == "testuser"
        assert kw["year"] == 2024
    barriers = [kw["barrier"] for kw in worker_kwargs]
    assert isinstance(barriers[0], threading.Barrier)
    assert barriers[0].parties == 3
    assert all(b is barriers[0] for b in barriers)
    for thread in created_threads:
        thread.start.assert_called_once()
        thread.join.assert_called_once()
    for session in created_sessions:
        session.close.assert_called_once()
    assert "Aggregate: submitted=0 completed=0 failed=0" in capsys.readouterr().out
