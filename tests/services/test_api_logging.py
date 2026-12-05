"""Tests for scrobblescope.api_logging (Task 13, F-B23-6).

Every provider builds its aiohttp session through
``scrobblescope.utils.create_optimized_session``, so the trace hook it
attaches is exercised here against a real local server
(``aiohttp.test_utils.TestServer``) rather than against a mocked
``session.get`` -- the mocked-session pattern the existing provider tests
use never fires an aiohttp trace callback at all, which is exactly why
those tests are unaffected by this module.

The TestServer's host is always ``127.0.0.1``, which only exercises the
"unknown host named by its hostname" branch of the provider map. The four
real provider hosts, and the Last.fm-only ``method`` exception, are pure
functions of a host string / a ``yarl.URL`` and are tested directly below
without any network at all.
"""

import asyncio
import io
import logging
import re
import sys
import time
from contextlib import asynccontextmanager
from types import SimpleNamespace

import pytest
from aiohttp import (
    ClientConnectorError,
    ClientResponseError,
    ClientTimeout,
    RequestInfo,
    web,
)
from aiohttp.test_utils import TestServer, unused_port
from yarl import URL

from scrobblescope.api_logging import (
    RedactingFormatter,
    _call_outcome_line,
    _emit_summaries,
    _lastfm_method,
    _on_request_exception,
    _record,
    provider_for_host,
)
from scrobblescope.utils import create_optimized_session, run_async_in_thread


async def _ok(request):
    return web.json_response({"ok": True})


async def _not_found(request):
    return web.Response(status=404)


async def _unavailable(request):
    return web.Response(status=503)


async def _rate_limited(request):
    return web.Response(status=429, headers={"Retry-After": "2"})


async def _slow(request):
    await asyncio.sleep(0.5)
    return web.json_response({"ok": True})


def _make_app():
    app = web.Application()
    app.router.add_get("/ok", _ok)
    app.router.add_get("/notfound", _not_found)
    app.router.add_get("/unavailable", _unavailable)
    app.router.add_get("/limited", _rate_limited)
    app.router.add_get("/slow", _slow)
    return app


@asynccontextmanager
async def _running_server():
    """Start a local aiohttp server for one test and tear it down after.

    A plain async context manager rather than a pytest fixture: nothing else
    in this suite uses an async fixture, and ``pytest-asyncio`` strict mode
    (the mode every other test file here relies on implicitly) would need a
    second decorator to support one.
    """
    server = TestServer(_make_app())
    await server.start_server()
    try:
        yield server
    finally:
        await server.close()


def _messages(caplog, level=None, contains=None):
    """Return the caplog messages matching *level* and/or a substring.

    Restricted to the root logger: ``TestServer`` runs a real local aiohttp
    web app, whose own ``aiohttp.access`` logger writes the full request
    line -- query string included -- for every request it serves. That is
    the server's own access log, not this module, and it would otherwise
    make the query-string adversarial test below see its own forbidden
    values and fail for the wrong reason.
    """
    records = [r for r in caplog.records if r.name == "root"]
    if level is not None:
        records = [r for r in records if r.levelno == level]
    messages = [r.getMessage() for r in records]
    if contains is not None:
        messages = [m for m in messages if contains in m]
    return messages


# --- Pure functions: the host map and the Last.fm method exception ---------


@pytest.mark.parametrize(
    ("host", "expected"),
    [
        ("ws.audioscrobbler.com", "Last.fm"),
        ("api.spotify.com", "Spotify"),
        ("accounts.spotify.com", "Spotify"),
        ("api.deezer.com", "Deezer"),
        ("musicbrainz.org", "MusicBrainz"),
        ("127.0.0.1", "127.0.0.1"),
        ("example.com", "example.com"),
    ],
)
def test_provider_for_host(host, expected):
    """
    GIVEN a known provider hostname or an unknown host string
    WHEN provider_for_host maps it
    THEN known hosts return their provider label and unknown hosts return unchanged.
    """
    assert provider_for_host(host) == expected


def test_call_line_carries_the_lastfm_method_but_never_the_rest_of_the_query():
    """The one query value this module ever logs: Last.fm's own ``method``."""
    url = URL("https://ws.audioscrobbler.com/2.0/").with_query(
        api_key="SECRET-KEY", artist="Radiohead", method="user.getrecenttracks"
    )
    line = _call_outcome_line("Last.fm", "GET", url, "200", 12.3)

    assert "SECRET-KEY" not in line
    assert "Radiohead" not in line
    assert "method=user.getrecenttracks" in line
    assert "/2.0/" in line


def test_call_line_for_a_non_lastfm_provider_never_carries_a_method_value():
    """
    GIVEN a non-Last.fm request URL carrying both a search query and a method parameter
    WHEN _call_outcome_line formats the call line
    THEN the path is logged while neither the query value nor any method= token appears.
    """
    url = URL("https://api.spotify.com/v1/search").with_query(
        q="Radiohead OK Computer", method="user.getrecenttracks"
    )
    line = _call_outcome_line("Spotify", "GET", url, "200", 5.0)

    assert "/v1/search" in line
    assert "Radiohead" not in line
    assert "method=" not in line
    assert "user.getrecenttracks" not in line


@pytest.mark.parametrize(
    ("provider", "url"),
    [
        pytest.param(
            "Spotify",
            URL("https://api.spotify.com/v1/search").with_query(
                method="user.getrecenttracks"
            ),
            id="non_lastfm_host_with_method",
        ),
        pytest.param(
            "Last.fm",
            URL("https://ws.audioscrobbler.com/2.0/").with_query(api_key="k"),
            id="lastfm_host_without_method",
        ),
    ],
)
def test_lastfm_method_returns_none(provider, url):
    """
    GIVEN a non-Last.fm provider with a method parameter or a Last.fm URL without one
    WHEN _lastfm_method inspects the URL
    THEN it returns None.
    """
    assert _lastfm_method(provider, url) is None


# --- End-to-end: create_optimized_session's real trace hook ----------------


@pytest.mark.asyncio
async def test_a_200_logs_one_debug_line_and_nothing_at_info(caplog):
    with caplog.at_level(logging.DEBUG):
        async with _running_server() as server, create_optimized_session() as session:
            async with session.get(server.make_url("/ok")) as resp:
                await resp.read()
                assert resp.status == 200

    debug_lines = _messages(caplog, logging.DEBUG, "/ok")
    assert len(debug_lines) == 1
    assert "GET" in debug_lines[0]
    assert "200" in debug_lines[0]

    # The summary (INFO) never repeats the path, so filtering on "/ok"
    # isolates the per-call line from the end-of-session summary line.
    assert _messages(caplog, logging.INFO, "/ok") == []


@pytest.mark.asyncio
async def test_404_logs_at_info_and_503_logs_at_warning(caplog):
    with caplog.at_level(logging.DEBUG):
        async with _running_server() as server, create_optimized_session() as session:
            async with session.get(server.make_url("/notfound")) as resp:
                await resp.read()
            async with session.get(server.make_url("/unavailable")) as resp:
                await resp.read()

    notfound_lines = _messages(caplog, logging.INFO, "/notfound")
    assert len(notfound_lines) == 1
    assert "404" in notfound_lines[0]

    unavailable_lines = _messages(caplog, logging.WARNING, "/unavailable")
    assert len(unavailable_lines) == 1
    assert "503" in unavailable_lines[0]


@pytest.mark.asyncio
async def test_429_logs_at_warning_naming_its_retry_after_value(caplog):
    with caplog.at_level(logging.DEBUG):
        async with _running_server() as server, create_optimized_session() as session:
            async with session.get(server.make_url("/limited")) as resp:
                await resp.read()

    limited_lines = _messages(caplog, logging.WARNING, "/limited")
    assert len(limited_lines) == 1
    assert "429" in limited_lines[0]
    assert "Retry-After: 2" in limited_lines[0]


@pytest.mark.asyncio
async def test_a_timeout_logs_at_warning_and_still_reaches_the_caller(caplog):
    with caplog.at_level(logging.DEBUG):
        async with _running_server() as server, create_optimized_session() as session:
            with pytest.raises(TimeoutError):
                async with session.get(
                    server.make_url("/slow"), timeout=ClientTimeout(total=0.05)
                ):
                    pass

    timeout_lines = _messages(caplog, logging.WARNING, "/slow")
    assert len(timeout_lines) == 1
    assert "TimeoutError" in timeout_lines[0]


@pytest.mark.asyncio
async def test_a_connection_error_logs_at_warning_and_still_reaches_the_caller(caplog):
    bad_port = unused_port()
    with caplog.at_level(logging.DEBUG):
        async with create_optimized_session() as session:
            with pytest.raises(ClientConnectorError):
                async with session.get(f"http://127.0.0.1:{bad_port}/unreachable"):
                    pass

    error_lines = _messages(caplog, logging.WARNING, "/unreachable")
    assert len(error_lines) == 1
    assert "ClientConnectorError" in error_lines[0]


@pytest.mark.asyncio
async def test_never_logs_the_query_string_end_to_end(caplog):
    """
    GIVEN a real request with sensitive query parameters sent via create_optimized_session
    WHEN the trace hook logs the call at DEBUG and the session summary at INFO
    THEN trace output is emitted for the path while neither api_key nor artist leaks.
    """
    with caplog.at_level(logging.DEBUG):
        async with _running_server() as server, create_optimized_session() as session:
            async with session.get(
                server.make_url("/ok"),
                params={"api_key": "SECRET-KEY", "artist": "Radiohead"},
            ) as resp:
                await resp.read()

    assert len(_messages(caplog, logging.DEBUG, "/ok")) == 1
    assert len(_messages(caplog, logging.INFO, "127.0.0.1:")) == 1
    all_text = "\n".join(_messages(caplog))
    assert "SECRET-KEY" not in all_text
    assert "Radiohead" not in all_text


@pytest.mark.asyncio
async def test_closing_the_session_logs_one_summary_per_provider(caplog):
    with caplog.at_level(logging.DEBUG):
        async with _running_server() as server, create_optimized_session() as session:
            for _ in range(2):
                async with session.get(server.make_url("/ok")) as resp:
                    await resp.read()
            async with session.get(server.make_url("/notfound")) as resp:
                await resp.read()

    summary_lines = _messages(caplog, logging.INFO, "127.0.0.1:")
    assert len(summary_lines) == 1
    message = summary_lines[0]
    assert message.startswith("127.0.0.1: 3 calls over")
    assert "2x200" in message
    assert "1x404" in message
    assert re.fullmatch(
        r"127\.0\.0\.1: 3 calls over \d+\.\d+s \(\d+\.\d+s in calls\) -- 2x200, 1x404",
        message,
    )


@pytest.mark.asyncio
async def test_a_session_that_made_no_calls_logs_no_summary(caplog):
    with caplog.at_level(logging.DEBUG):
        async with create_optimized_session():
            pass

    assert _messages(caplog, logging.INFO, "calls over") == []


# --- The summary's span vs. its time in calls -------------------------------
#
# These four drive ``_record``/``_emit_summaries`` directly against a plain
# stand-in session object (nothing but something ``setattr`` works on), so
# the span/in-calls arithmetic is checked deterministically instead of
# through real (and therefore only approximately controllable) timing --
# except the last, which proves the real trace hook wires real
# ``time.monotonic()`` readings through to the same arithmetic.


@pytest.mark.parametrize(
    ("calls", "expected"),
    [
        pytest.param(
            [("200", 0.0, 0.1), ("200", 10.0, 10.2)],
            "X: 2 calls over 10.2s (0.3s in calls) -- 2x200",
            id="gapped_sequential",
        ),
        pytest.param(
            [("200", 0.0, 1.0), ("200", 0.0, 1.0)],
            "X: 2 calls over 1.0s (2.0s in calls) -- 2x200",
            id="overlapping_concurrent",
        ),
        pytest.param(
            [("200", 0.0, 0.1), ("RuntimeError", 0.2, 0.4)],
            "X: 2 calls over 0.4s (0.3s in calls) -- 1x200, 1xRuntimeError",
            id="exception_extends_span",
        ),
        pytest.param(
            [("200", 105.0, 106.0), ("200", 100.0, 101.0)],
            "X: 2 calls over 6.0s (2.0s in calls) -- 2x200",
            id="out_of_order_earliest_start",
        ),
    ],
)
def test_summary_span_and_in_calls_arithmetic(caplog, calls, expected):
    """
    GIVEN recorded calls with gaps, overlap, trailing exceptions, or out-of-order starts
    WHEN _emit_summaries formats the session summary
    THEN span equals earliest-start to latest-end while in-calls sums call durations.
    """
    session = SimpleNamespace()
    with caplog.at_level(logging.DEBUG):
        for outcome, start, end in calls:
            _record(session, "X", outcome, start, end)
        _emit_summaries(session)

    assert _messages(caplog, logging.INFO, "X:") == [expected]


@pytest.mark.asyncio
async def test_the_span_reflects_real_elapsed_time_between_calls(caplog):
    """End to end against the real session and trace hook: no upper bound on
    the span or the in-calls figure (timing-based upper bounds flake), just
    the lower bound the sleep between the two calls guarantees."""
    with caplog.at_level(logging.DEBUG):
        async with _running_server() as server, create_optimized_session() as session:
            async with session.get(server.make_url("/ok")) as resp:
                await resp.read()
            await asyncio.sleep(0.3)
            async with session.get(server.make_url("/ok")) as resp:
                await resp.read()

    summary_lines = _messages(caplog, logging.INFO, "127.0.0.1:")
    assert len(summary_lines) == 1
    match = re.search(r"over (?P<span>[\d.]+)s", summary_lines[0])
    assert match is not None
    assert float(match.group("span")) >= 0.3


@pytest.mark.asyncio
async def test_a_recording_failure_never_fails_the_request(caplog, monkeypatch):
    """A logging failure must never fail a request (task-13-brief.md:66).

    ``_record`` is the per-request recording every trace callback calls to
    fold a call's outcome into the session's tally; breaking it stands in
    for any callback-internal failure. The callbacks' own ``try/except`` is
    what is supposed to keep that failure from ever reaching the caller --
    proved end to end here: a real request through ``create_optimized_session``
    still returns its response normally, and an explicit ``close()`` on the
    session afterwards still does not raise.
    """

    def _boom(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr("scrobblescope.api_logging._record", _boom)

    with caplog.at_level(logging.DEBUG):
        async with _running_server() as server:
            session = create_optimized_session()
            try:
                async with session.get(server.make_url("/ok")) as resp:
                    body = await resp.json()
                    assert resp.status == 200
                    assert body == {"ok": True}
            finally:
                await session.close()


_FMT = "%(levelname)s %(message)s"


def _record_for(msg, exc_info=None):
    return logging.LogRecord("t", logging.ERROR, __file__, 1, msg, None, exc_info)


@pytest.mark.parametrize(
    ("message", "expected", "forbidden"),
    [
        pytest.param(
            "url='https://ws.audioscrobbler.com/2.0/"
            "?method=user.getinfo&user=x&api_key=SECRET-KEY-1&format=json'",
            "ERROR url='https://ws.audioscrobbler.com/2.0/"
            "?method=user.getinfo&user=x&api_key=[redacted]&format=json'",
            "SECRET-KEY-1",
            id="query_string_key",
        ),
        pytest.param(
            "Cache hit for https://ws.audioscrobbler.com/2.0/"
            "_api_key:SECRET-KEY-3_format:json_method:user.getinfo",
            "ERROR Cache hit for https://ws.audioscrobbler.com/2.0/"
            "_api_key:[redacted]_format:json_method:user.getinfo",
            "SECRET-KEY-3",
            id="cache_key_spelling",
        ),
        pytest.param(
            "Cache hit for user_x",
            "ERROR Cache hit for user_x",
            None,
            id="no_key_unchanged",
        ),
    ],
)
def test_redacting_formatter_formats_messages(message, expected, forbidden):
    """
    GIVEN a log message with a query-string key, a cache-key spelling, or no key
    WHEN RedactingFormatter formats the record
    THEN any api_key value is replaced with [redacted] and benign text stays unchanged.
    """
    out = RedactingFormatter(_FMT).format(_record_for(message))

    assert out == expected
    if forbidden is not None:
        assert forbidden not in out


def test_redacting_formatter_redacts_a_key_inside_a_traceback():
    try:
        raise ValueError(
            "404, message='Not Found', "
            "url='https://ws.audioscrobbler.com/2.0/?api_key=SECRET-KEY-2&format=json'"
        )
    except ValueError:
        record = _record_for("failed", exc_info=sys.exc_info())

    out = RedactingFormatter(_FMT).format(record)

    assert "Traceback" in out
    assert "api_key=[redacted]&format=json" in out
    assert "SECRET-KEY-2" not in out


def test_run_async_in_thread_error_log_never_carries_the_api_key():
    """
    GIVEN a coroutine failing with ClientResponseError whose URL embeds an api_key
    WHEN run_async_in_thread logs ERROR and DEBUG traceback through RedactingFormatter
    THEN ERROR names the class, DEBUG emits the traceback, and api_key is redacted.
    """
    url = URL(
        "https://ws.audioscrobbler.com/2.0/?method=user.getinfo&api_key=SECRET-KEY-4"
    )
    info = RequestInfo(url, "GET", {}, url)

    async def _raises():
        raise ClientResponseError(info, (), status=404, message="Not Found")

    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(RedactingFormatter(_FMT))
    root = logging.getLogger()
    prev_level = root.level
    root.setLevel(logging.DEBUG)
    root.addHandler(handler)
    try:
        with pytest.raises(ClientResponseError):
            run_async_in_thread(_raises)
    finally:
        root.removeHandler(handler)
        root.setLevel(prev_level)

    text = stream.getvalue()
    assert "Error in async thread: ClientResponseError" in text
    assert "Traceback" in text
    assert "api_key=[redacted]" in text
    assert "SECRET-KEY-4" not in text


def test_run_async_in_thread_error_line_carries_the_class_never_the_message(caplog):
    async def _raises():
        raise RuntimeError("failed for 'Zqxv Album' by 'Wjkl Artist'")

    with caplog.at_level(logging.DEBUG):
        with pytest.raises(RuntimeError):
            run_async_in_thread(_raises)

    errors = [r for r in caplog.records if r.levelno >= logging.ERROR]
    assert errors
    for record in errors:
        assert "RuntimeError" in record.getMessage()
        assert record.exc_info is None
        assert "Zqxv" not in record.getMessage()
        assert "Wjkl" not in record.getMessage()
    # The traceback stays available, but only at DEBUG.
    debugs = [
        r
        for r in caplog.records
        if r.levelno == logging.DEBUG
        and r.exc_info
        and "Async thread traceback" in r.getMessage()
    ]
    assert len(debugs) == 1
    assert debugs[0].exc_info[0] is RuntimeError


# --- S1-13: the drain's own cancellations are not provider failures ----------


@pytest.mark.asyncio
async def test_a_cancelled_call_logs_at_debug_and_is_not_tallied(caplog):
    session = SimpleNamespace()
    params = SimpleNamespace(
        url=URL("https://ws.audioscrobbler.com/2.0/?method=user.getrecenttracks"),
        method="GET",
        exception=asyncio.CancelledError(),
    )
    ctx = SimpleNamespace(start=time.monotonic())
    with caplog.at_level(logging.DEBUG):
        await _on_request_exception(session, ctx, params)
        _emit_summaries(session)

    assert _messages(caplog, logging.WARNING) == []
    assert _messages(caplog, logging.DEBUG, "CancelledError")
    assert _messages(caplog, logging.INFO, "CancelledError") == []
