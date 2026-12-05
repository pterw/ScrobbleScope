import logging
import threading
from unittest.mock import MagicMock, patch

import pytest

from scrobblescope.worker import (
    acquire_job_slot,
    active_job_slots,
    new_thread_event_loop,
    release_job_slot,
    start_job_thread,
)


def test_release_job_slot_restores_capacity():
    """GIVEN a slot has been acquired
    WHEN release_job_slot is called
    THEN a subsequent acquire succeeds.
    """
    sem = threading.BoundedSemaphore(1)
    with patch("scrobblescope.worker._active_jobs_semaphore", sem):
        assert acquire_job_slot() is True
        assert acquire_job_slot() is False  # exhausted
        release_job_slot()
        assert acquire_job_slot() is True  # restored


def test_release_job_slot_logs_warning_on_double_release(caplog):
    """GIVEN no slot has been acquired
    WHEN release_job_slot is called
    THEN a WARNING is logged.
    """
    sem = threading.BoundedSemaphore(1)
    with patch("scrobblescope.worker._active_jobs_semaphore", sem):
        with caplog.at_level(logging.WARNING):
            release_job_slot()  # no matching acquire -- triggers ValueError
        assert "release_job_slot called with no matching acquire" in caplog.text


def test_start_job_thread_creates_daemon_thread():
    """GIVEN a callable target
    WHEN start_job_thread is called
    THEN threading.Thread is constructed with daemon=True and the target is invoked.
    """
    called = threading.Event()
    created_threads = []

    def target_fn():
        called.set()

    class DummyThread:
        def __init__(self, **kwargs):
            self._target = kwargs.get("target")
            self.daemon = kwargs.get("daemon")
            created_threads.append(self)

        def start(self):
            if self._target is not None:
                self._target()

    # Use a fresh semaphore so releasing in the finally path doesn't error
    sem = threading.BoundedSemaphore(1)
    sem.acquire(blocking=False)
    with (
        patch("scrobblescope.worker._active_jobs_semaphore", sem),
        patch("scrobblescope.worker.threading.Thread", DummyThread),
    ):
        start_job_thread(target_fn)

    assert called.is_set()
    assert len(created_threads) == 1
    assert created_threads[0].daemon is True


def test_start_job_thread_releases_slot_on_thread_construction_failure():
    """Patch Thread to raise RuntimeError; verify slot released."""
    sem = threading.BoundedSemaphore(1)
    sem.acquire(blocking=False)  # simulate a previously acquired slot

    with (
        patch("scrobblescope.worker._active_jobs_semaphore", sem),
        patch(
            "scrobblescope.worker.threading.Thread", side_effect=RuntimeError("boom")
        ),
    ):
        with pytest.raises(RuntimeError, match="boom"):
            start_job_thread(lambda: None)

        # Slot should have been released despite the failure
        assert sem.acquire(blocking=False) is True


@pytest.mark.parametrize(
    ("platform", "used_attr", "unused_attr"),
    [
        pytest.param(
            "linux", "new_event_loop", "ProactorEventLoop", id="non_windows_default"
        ),
        pytest.param(
            "win32", "ProactorEventLoop", "new_event_loop", id="windows_proactor"
        ),
    ],
)
def test_new_thread_event_loop_selects_loop_by_platform(
    platform, used_attr, unused_attr
):
    """
    GIVEN a non-Windows or Windows platform
    WHEN new_thread_event_loop builds and installs the thread's event loop
    THEN Linux uses asyncio.new_event_loop and Windows uses ProactorEventLoop without calling the other.
    """
    loop = MagicMock()
    unused = MagicMock()
    with (
        patch("sys.platform", platform),
        patch(f"asyncio.{used_attr}", return_value=loop, create=True),
        patch(f"asyncio.{unused_attr}", unused, create=True),
        patch("asyncio.set_event_loop") as installed,
    ):
        assert new_thread_event_loop() is loop

    installed.assert_called_once_with(loop)
    unused.assert_not_called()


def test_new_thread_event_loop_closes_the_loop_when_installing_it_fails():
    """GIVEN installing the new loop raises
    WHEN new_thread_event_loop is called
    THEN the loop it already created is closed before the error propagates.
        The callers used to own that close in their own finally; the helper
        must keep it, or a failed setup leaks the loop's selector and sockets.
    """
    loop = MagicMock()
    with (
        patch("sys.platform", "linux"),
        patch("asyncio.new_event_loop", return_value=loop),
        patch("asyncio.set_event_loop", side_effect=RuntimeError("install failed")),
    ):
        with pytest.raises(RuntimeError, match="install failed"):
            new_thread_event_loop()

    loop.close.assert_called_once_with()


async def _idle():
    """A real coroutine, so a mocked loop is handed something it could have run."""
    return None


def _closes(coro):
    """Close what a mocked loop was handed, as the real loop's run would have."""
    coro.close()


def _explodes(message):
    """Close the coroutine, then fail the run, as a real loop would have started it."""

    def _side_effect(coro):
        coro.close()
        raise RuntimeError(message)

    return _side_effect


def test_run_coroutine_builds_one_loop_then_closes_and_releases():
    """GIVEN a coroutine and a fake loop
    WHEN run_coroutine_in_new_loop runs it
    THEN one loop is built, run once with that coroutine, closed, and the slot released.
    """
    from scrobblescope.worker import run_coroutine_in_new_loop

    built = []

    def _make_loop():
        loop = MagicMock()
        loop.run_until_complete.side_effect = _closes
        built.append(loop)
        return loop

    released = []
    coro = _idle()
    run_coroutine_in_new_loop(
        coro, make_loop=_make_loop, release_slot=lambda: released.append(True)
    )

    assert len(built) == 1
    built[0].run_until_complete.assert_called_once_with(coro)
    built[0].close.assert_called_once_with()
    assert released == [True]


@pytest.mark.parametrize(
    "with_policy",
    [
        pytest.param(True, id="with_policy"),
        pytest.param(False, id="without_policy"),
    ],
)
def test_run_coroutine_handles_run_failure(with_policy):
    """
    GIVEN a coroutine run that raises RuntimeError with or without an on_run_error policy
    WHEN run_coroutine_in_new_loop runs it
    THEN any policy receives the exception, the loop closes, the slot releases, and nothing propagates.
    """
    from scrobblescope.worker import run_coroutine_in_new_loop

    loop = MagicMock()
    loop.run_until_complete.side_effect = _explodes("pipeline exploded")
    seen = []
    released = []

    run_coroutine_in_new_loop(
        _idle(),
        make_loop=lambda: loop,
        release_slot=lambda: released.append(True),
        on_run_error=seen.append if with_policy else None,
    )

    if with_policy:
        assert len(seen) == 1
        assert isinstance(seen[0], RuntimeError)
    loop.close.assert_called_once_with()
    assert released == [True]


def test_run_coroutine_releases_the_slot_when_loop_setup_fails():
    """GIVEN loop construction fails
    WHEN the helper runs
    THEN no loop is closed, because there is none, and the slot is released.
    """
    from scrobblescope.worker import run_coroutine_in_new_loop

    released = []

    def _make_loop():
        raise RuntimeError("loop setup failed")

    run_coroutine_in_new_loop(
        _idle(), make_loop=_make_loop, release_slot=lambda: released.append(True)
    )

    assert released == [True]


def test_run_coroutine_closes_a_coroutine_the_loop_never_started():
    """GIVEN loop construction fails
    WHEN the helper runs
    THEN the coroutine it was handed is closed, not abandoned.

    The call site builds the coroutine before the helper is entered, so this is the
    only thing between a setup failure and a "coroutine was never awaited" warning.
    """
    from scrobblescope.worker import run_coroutine_in_new_loop

    def _make_loop():
        raise RuntimeError("loop setup failed")

    coro = _idle()
    assert coro.cr_frame is not None  # created, not yet started

    run_coroutine_in_new_loop(coro, make_loop=_make_loop, release_slot=lambda: None)

    assert coro.cr_frame is None  # closed, so nothing is left to complain about


def test_run_coroutine_never_hides_a_close_failure():
    """GIVEN loop.close fails
    WHEN the helper runs
    THEN the close failure propagates, the slot is still released, and no policy sees it.

    A leaked loop must never be mistaken for a failed pipeline, which is why this
    failure is not routed through on_run_error.
    """
    from scrobblescope.worker import run_coroutine_in_new_loop

    loop = MagicMock()
    loop.run_until_complete.side_effect = _closes
    loop.close.side_effect = RuntimeError("close failed")
    released = []
    seen = []

    with pytest.raises(RuntimeError, match="close failed"):
        run_coroutine_in_new_loop(
            _idle(),
            make_loop=lambda: loop,
            release_slot=lambda: released.append(True),
            on_run_error=seen.append,
        )

    assert released == [True]
    assert seen == []


def test_active_job_slots_counts_the_slots_held():
    """GIVEN the per-test semaphore
    WHEN a slot is acquired and then released
    THEN active_job_slots reports 0, then 1, then 0 again.
    """
    assert active_job_slots() == 0
    assert acquire_job_slot() is True
    assert active_job_slots() == 1
    release_job_slot()
    assert active_job_slots() == 0
