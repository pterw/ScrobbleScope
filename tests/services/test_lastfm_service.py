import asyncio
import contextlib
import json
import logging
from datetime import UTC, date, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import aiohttp
import pytest

from scrobblescope.errors import (
    PrivateProfileError,
    ProviderError,
    UserNotFoundError,
    classify_exception_to_error_code,
)
from scrobblescope.lastfm import (
    FetchSummary,
    _is_well_formed_page,
    check_profile_is_public,
    check_user_exists,
    fetch_all_recent_tracks_async,
    fetch_recent_tracks_page_async,
    fetch_scrobbles,
)
from scrobblescope.plays import Window
from tests.helpers import NoopAsyncContext, make_response_context


@pytest.fixture
def precheck_isolation():
    """Keep a precheck off the real throttle and the shared request cache."""
    with (
        patch(
            "scrobblescope.lastfm.get_lastfm_limiter", return_value=NoopAsyncContext()
        ),
        patch("scrobblescope.lastfm.get_cached_response", return_value=None),
        patch("scrobblescope.lastfm.set_cached_response"),
    ):
        yield


@pytest.mark.asyncio
@pytest.mark.usefixtures("precheck_isolation")
async def test_check_user_exists_success():
    """
    GIVEN a username that exists
    WHEN check_user_exists is called
    THEN it should return exists=True with a registered_year.
    """
    with patch("aiohttp.ClientSession.get") as mock_get:
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json.return_value = {
            "user": {
                "name": "testuser",
                "registered": {"unixtime": "1451606400", "#text": "2016-01-01 00:00"},
            }
        }
        mock_get.return_value.__aenter__.return_value = mock_response

        result = await check_user_exists("any_user")
        assert result["exists"] is True
        assert result["registered_year"] == 2016


@pytest.mark.asyncio
@pytest.mark.usefixtures("precheck_isolation")
async def test_check_user_does_not_exist():
    """
    GIVEN a username that does NOT exist
    WHEN check_user_exists is called
    THEN it should return exists=False.
    """
    with patch("aiohttp.ClientSession.get") as mock_get:
        mock_response = AsyncMock()
        mock_response.status = 404
        mock_get.return_value.__aenter__.return_value = mock_response

        result = await check_user_exists("nonexistent_user")
        assert result["exists"] is False
        assert result["registered_year"] is None


@pytest.mark.asyncio
@pytest.mark.usefixtures("precheck_isolation")
async def test_check_profile_is_public_rejects_lastfm_private_profile():
    """Last.fm error 17 means a profile hides its recent listening history."""
    with patch("aiohttp.ClientSession.get") as mock_get:
        mock_response = AsyncMock()
        mock_response.status = 403
        mock_response.json.return_value = {
            "error": 17,
            "message": "Login: User required to be logged in",
        }
        mock_get.return_value.__aenter__.return_value = mock_response

        with patch("scrobblescope.lastfm.get_cached_response", return_value=None):
            assert await check_profile_is_public("private_user") is False


@pytest.mark.asyncio
@pytest.mark.usefixtures("precheck_isolation")
async def test_check_profile_is_public_allows_empty_public_history():
    """A public account remains eligible even when it has no scrobbles yet."""
    with patch("aiohttp.ClientSession.get") as mock_get:
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json.return_value = {"recenttracks": {"track": []}}
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value.__aenter__.return_value = mock_response

        with patch("scrobblescope.lastfm.get_cached_response", return_value=None):
            assert await check_profile_is_public("empty_public_user") is True


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status", "headers", "body", "expected_wait"),
    [
        (429, {"Retry-After": "2"}, None, 2),
        (200, {"Retry-After": "30"}, {"error": 29, "message": "Slow down"}, 1),
    ],
    ids=["http-429-with-retry-after", "error-29-in-a-200-body"],
)
async def test_fetch_recent_tracks_page_retries_429_then_succeeds(
    status, headers, body, expected_wait
):
    """
    GIVEN a page fetch rate limited once (HTTP 429, or error 29 in a 200
    body whose Retry-After header is ignored), then a good page
    WHEN fetch_recent_tracks_page_async runs
    THEN it waits the 429's Retry-After (the 1 s default for error 29, as
    Retry-After is read only on a 429), retries once and returns the page.
    """
    session = MagicMock()

    resp_429 = AsyncMock()
    resp_429.status = status
    resp_429.headers = headers
    resp_429.json = AsyncMock(return_value=body)

    payload = {"recenttracks": {"track": [], "@attr": {"totalPages": "1"}}}
    resp_200 = AsyncMock()
    resp_200.status = 200
    resp_200.json = AsyncMock(return_value=payload)

    session.get.side_effect = [
        make_response_context(resp_429),
        make_response_context(resp_200),
    ]

    with (
        patch("scrobblescope.lastfm.get_cached_response", return_value=None),
        patch(
            "scrobblescope.lastfm.get_lastfm_limiter", return_value=NoopAsyncContext()
        ),
        patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep,
    ):
        result = await fetch_recent_tracks_page_async(
            session, "flounder14", 1, 2, page=1, retries=3
        )

    assert result == payload
    assert session.get.call_count == 2
    # The page's back-off is 0.25 s, never the rate-limit wait.
    mock_sleep.assert_awaited_once_with(expected_wait)


def _page_fetch_with_json_error(session, json_error):
    """Point *session* at one 200 response whose ``json()`` raises *json_error*."""
    resp = AsyncMock()
    resp.status = 200
    resp.content_type = "text/html"
    resp.json = AsyncMock(side_effect=json_error)
    resp.text = AsyncMock(return_value="<html>maintenance</html>")
    session.get.return_value = make_response_context(resp)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "json_error",
    [
        aiohttp.ContentTypeError(MagicMock(), (), message="text/html"),
        json.JSONDecodeError("Expecting value", "<html>", 0),
    ],
    ids=["html-served-as-200", "malformed-json"],
)
async def test_fetch_recent_tracks_page_reports_an_unparseable_body(json_error, caplog):
    """
    GIVEN Last.fm answers 200 with a body that is not JSON
    WHEN fetch_recent_tracks_page_async runs
    THEN the page is given up as invalid JSON, logged with the status and
    content type and no body text.
    """
    session = MagicMock()
    _page_fetch_with_json_error(session, json_error)

    with (
        patch("scrobblescope.lastfm.get_cached_response", return_value=None),
        patch(
            "scrobblescope.lastfm.get_lastfm_limiter", return_value=NoopAsyncContext()
        ),
        caplog.at_level(logging.WARNING),
    ):
        result = await fetch_recent_tracks_page_async(
            session, "flounder14", 1, 2, page=1, retries=1
        )

    assert result is None
    assert "Invalid JSON from Last.fm page 1: HTTP 200" in caplog.text
    assert "content type text/html" in caplog.text
    assert "maintenance" not in caplog.text


@pytest.mark.asyncio
async def test_fetch_recent_tracks_page_unexpected_status_logs_no_body(caplog):
    """
    GIVEN Last.fm answers 500 with a body naming a listener's track and artist
    WHEN fetch_recent_tracks_page_async runs
    THEN the warning carries the status and content type, never the body.
    """
    session = MagicMock()
    resp = AsyncMock()
    resp.status = 500
    resp.content_type = "application/json"
    resp.json = AsyncMock(return_value={"track": "Zqxv Song", "artist": "Wjkl Band"})
    resp.text = AsyncMock(return_value='{"track": "Zqxv Song", "artist": "Wjkl Band"}')
    session.get.return_value = make_response_context(resp)

    with (
        patch("scrobblescope.lastfm.get_cached_response", return_value=None),
        patch(
            "scrobblescope.lastfm.get_lastfm_limiter", return_value=NoopAsyncContext()
        ),
        patch("asyncio.sleep", new_callable=AsyncMock),
        caplog.at_level(logging.DEBUG),
    ):
        await fetch_recent_tracks_page_async(
            session, "flounder14", 1, 2, page=1, retries=1
        )

    assert "Unexpected Last.fm status 500 on page 1: HTTP 500" in caplog.text
    assert "content type application/json" in caplog.text
    assert "Zqxv" not in caplog.text
    assert "Wjkl" not in caplog.text


@pytest.mark.asyncio
async def test_fetch_recent_tracks_page_does_not_call_other_failures_invalid_json(
    caplog,
):
    """
    GIVEN reading a later page's body fails for a reason that is not a parse
    failure
    WHEN fetch_recent_tracks_page_async runs for page 2 (no failure factory)
    THEN it is not misreported as invalid JSON: the retry helper reports it
    under its own exception class instead (F-MAS-4 -- a blind catch here
    used to label every failure "Invalid JSON").
    """
    session = MagicMock()
    _page_fetch_with_json_error(session, RuntimeError("connection reset mid-body"))

    with (
        patch("scrobblescope.lastfm.get_cached_response", return_value=None),
        patch(
            "scrobblescope.lastfm.get_lastfm_limiter", return_value=NoopAsyncContext()
        ),
        patch("asyncio.sleep", new_callable=AsyncMock),
        caplog.at_level(logging.ERROR),
    ):
        result = await fetch_recent_tracks_page_async(
            session, "flounder14", 1, 2, page=2, retries=1
        )

    assert result is None
    assert "Invalid JSON" not in caplog.text
    assert "Error in lastfm.page 2: RuntimeError" in caplog.text


@pytest.mark.asyncio
async def test_page_one_propagates_a_failure_that_is_not_a_provider_outage():
    """
    GIVEN reading page 1's body raises a RuntimeError (not a provider failure)
    WHEN fetch_recent_tracks_page_async runs for page 1 with retries left
    THEN the RuntimeError propagates after one request: it is ours, not an
    outage, so it is neither retried nor turned into None.
    """
    session = MagicMock()
    _page_fetch_with_json_error(session, RuntimeError("connection reset mid-body"))

    with (
        patch("scrobblescope.lastfm.get_cached_response", return_value=None),
        patch(
            "scrobblescope.lastfm.get_lastfm_limiter", return_value=NoopAsyncContext()
        ),
        patch("asyncio.sleep", new_callable=AsyncMock),
    ):
        with pytest.raises(RuntimeError):
            await fetch_recent_tracks_page_async(
                session, "flounder14", 1, 2, page=1, retries=3
            )

    assert session.get.call_count == 1


@pytest.mark.asyncio
async def test_fetch_recent_tracks_page_404_raises_user_not_found():
    """
    GIVEN Last.fm responds with 404 for a page fetch
    WHEN fetch_recent_tracks_page_async runs
    THEN it should raise UserNotFoundError, which classifies as user_not_found.
    """
    session = MagicMock()
    resp_404 = AsyncMock()
    resp_404.status = 404
    session.get.return_value = make_response_context(resp_404)

    with (
        patch("scrobblescope.lastfm.get_cached_response", return_value=None),
        patch(
            "scrobblescope.lastfm.get_lastfm_limiter", return_value=NoopAsyncContext()
        ),
    ):
        with pytest.raises(UserNotFoundError) as excinfo:
            await fetch_recent_tracks_page_async(
                session, "ghost_user_xyz", 1, 2, page=1, retries=1
            )
    assert classify_exception_to_error_code(excinfo.value) == "user_not_found"


@pytest.mark.asyncio
@pytest.mark.usefixtures("precheck_isolation")
async def test_check_user_exists_missing_registration_data():
    """
    GIVEN a 200 OK response carrying a user with no registration data
    WHEN check_user_exists is called
    THEN it should return exists=True with registered_year=None.

    A body with no user at all is unavailable: see the precheck matrix.
    """
    with patch("aiohttp.ClientSession.get") as mock_get:
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json.return_value = {"user": {}}
        mock_get.return_value.__aenter__.return_value = mock_response

        result = await check_user_exists("sparse_user")
        assert result["exists"] is True
        assert result["registered_year"] is None


@pytest.mark.asyncio
@pytest.mark.usefixtures("precheck_isolation")
async def test_check_user_exists_propagates_transient_failure():
    """
    GIVEN a transient failure while checking user existence (timeout, rate
    limit, malformed response -- anything short of a definitive 200/404)
    WHEN check_user_exists is called
    THEN it must not report exists=True. Both /validate_user and the
    heatmap-loading validation path treat exists=True as a verified account
    and clear a username input to green; silently converting "we could not
    check" into "confirmed valid" showed a false green checkmark for random
    usernames whenever the lookup itself failed (F-B22-1).
    """
    with patch("aiohttp.ClientSession.get", side_effect=TimeoutError("boom")):
        with pytest.raises(TimeoutError):
            await check_user_exists("some_user")


_LISTENER = "Zqlistener42"
_KEY = "KEYPLACEHOLDER7Q"

# (status, body, expected kind, expected level), shared by both prechecks.
_PRECHECK_ROWS = [
    (403, {"error": 33, "message": "Pro only"}, "refused", logging.ERROR),
    (200, {"error": 33, "message": "Pro only"}, "refused", logging.ERROR),
    (403, {"error": 10, "message": "Invalid key"}, "refused", logging.ERROR),
    (200, {"error": 29, "message": "Slow down"}, "rate_limited", logging.WARNING),
    (503, {"error": 29, "message": "Slow down"}, "rate_limited", logging.WARNING),
    (403, {"error": 29, "message": "Slow down"}, "rate_limited", logging.WARNING),
    (429, {"message": "Too many"}, "rate_limited", logging.WARNING),
    (503, {"message": "Unavailable"}, "unavailable", logging.WARNING),
    (200, {"error": 2, "message": "No service"}, "unavailable", logging.ERROR),
    (200, {}, "unavailable", logging.WARNING),
]
_PRECHECK_IDS = [
    "33-in-403",
    "33-in-200",
    "10-in-403",
    "29-in-200",
    "29-in-503",
    "29-in-403",
    "429-no-number",
    "503",
    "2-in-200",
    "200-no-payload",
]


def _precheck_cases():
    """Every matrix row for each precheck, plus the code the other one owns."""
    cases = []
    for name, fn in (
        ("exists", check_user_exists),
        ("public", check_profile_is_public),
    ):
        for row, row_id in zip(_PRECHECK_ROWS, _PRECHECK_IDS, strict=True):
            cases.append(pytest.param(fn, *row, id=f"{name}-{row_id}"))
    cases.append(
        pytest.param(
            check_user_exists,
            403,
            {"error": 17, "message": "Login required"},
            "unavailable",
            logging.ERROR,
            id="exists-17-is-not-its-code",
        )
    )
    cases.append(
        pytest.param(
            check_profile_is_public,
            200,
            {"error": 6, "message": "User not found"},
            "unavailable",
            logging.ERROR,
            id="public-6-is-not-its-code",
        )
    )
    return cases


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("check", "status", "body", "kind", "level"), _precheck_cases()
)
async def test_a_precheck_reads_the_body_number_before_the_status(
    check, status, body, kind, level, caplog
):
    """
    GIVEN Last.fm answers a precheck with an error number or a failing status
    WHEN check_user_exists or check_profile_is_public runs
    THEN it raises ProviderError of the kind the code table gives (the body
    number wins over the status), caches nothing, and logs one line at the
    table's level naming the HTTP status and the number, never the username
    or the key.
    """
    assert _LISTENER != _KEY
    resp = AsyncMock()
    resp.status = status
    resp.headers = {}
    resp.content_type = "application/json"
    resp.json.return_value = body
    resp.raise_for_status = MagicMock()
    number = body.get("error", "none")

    with (
        patch("aiohttp.ClientSession.get") as mock_get,
        patch("scrobblescope.lastfm.LASTFM_API_KEY", _KEY),
        patch(
            "scrobblescope.lastfm.get_lastfm_limiter", return_value=NoopAsyncContext()
        ),
        patch("scrobblescope.lastfm.get_cached_response", return_value=None),
        patch("scrobblescope.lastfm.set_cached_response") as mock_set,
        caplog.at_level(logging.DEBUG),
    ):
        mock_get.return_value.__aenter__.return_value = resp
        with pytest.raises(ProviderError) as excinfo:
            await check(_LISTENER)

    assert (excinfo.value.source, excinfo.value.kind) == ("lastfm", kind)
    mock_set.assert_not_called()
    lines = [r for r in caplog.records if f"HTTP {status}" in r.getMessage()]
    assert [r.levelno for r in lines] == [level]
    assert f"error number {number}" in lines[0].getMessage()
    assert _LISTENER not in caplog.text
    assert _KEY not in caplog.text


class _CountingLimiter:
    """A limiter that counts how often it is entered."""

    def __init__(self):
        self.entered = 0

    async def __aenter__(self):
        self.entered += 1

    async def __aexit__(self, *args):
        return False


async def _precheck_once():
    return await check_user_exists("someone")


async def _page_once():
    return await fetch_recent_tracks_page_async(
        MagicMock(), "someone", 1, 2, page=2, retries=1
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("call", "cached", "expected_entries"),
    [
        (_precheck_once, None, 1),
        (_precheck_once, {"user": {"name": "someone"}}, 0),
        (_page_once, {"recenttracks": {"@attr": {"totalPages": "2"}, "track": []}}, 0),
    ],
    ids=["uncached-precheck", "cached-precheck", "cached-page"],
)
async def test_only_an_outbound_lastfm_request_takes_the_limiter(
    call, cached, expected_entries
):
    """
    GIVEN get_lastfm_limiter patched to a counting limiter
    WHEN an uncached precheck runs, or a precheck or page is a cache hit
    THEN the uncached request enters the limiter once; a cache hit never does.
    """
    limiter = _CountingLimiter()
    resp = AsyncMock()
    resp.status = 200
    resp.json.return_value = {"user": {"name": "someone"}}

    with (
        patch("aiohttp.ClientSession.get") as mock_get,
        patch("scrobblescope.lastfm.get_lastfm_limiter", return_value=limiter),
        patch("scrobblescope.lastfm.get_cached_response", return_value=cached),
        patch("scrobblescope.lastfm.set_cached_response") as mock_set,
    ):
        mock_get.return_value.__aenter__.return_value = resp
        assert await call()

    assert limiter.entered == expected_entries
    # A cache hit is never stored again (that would renew its TTL).
    assert mock_set.called == (cached is None)


@pytest.mark.asyncio
@pytest.mark.parametrize("check", [check_user_exists, check_profile_is_public])
async def test_a_precheck_never_sleeps_on_retry_after(check):
    """
    GIVEN Last.fm answers a precheck 429 with Retry-After: 30
    WHEN check_user_exists or check_profile_is_public runs
    THEN it raises ProviderError("lastfm", "rate_limited") at once, never
    sleeping (the wait would blow the precheck's time budget).
    """
    resp = AsyncMock()
    resp.status = 429
    resp.headers = {"Retry-After": "30"}
    resp.content_type = "application/json"
    resp.json.return_value = {"message": "Too many"}

    with (
        patch("aiohttp.ClientSession.get") as mock_get,
        patch(
            "scrobblescope.lastfm.get_lastfm_limiter", return_value=NoopAsyncContext()
        ),
        patch("scrobblescope.lastfm.get_cached_response", return_value=None),
        patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep,
    ):
        mock_get.return_value.__aenter__.return_value = resp
        with pytest.raises(ProviderError) as excinfo:
            await check("someone")

    assert excinfo.value.kind == "rate_limited"
    mock_sleep.assert_not_awaited()


# --- progress_cb tests for fetch_all_recent_tracks_async ---


def _make_page(total_pages, tracks=None):
    """Build a minimal Last.fm page payload."""
    return {
        "recenttracks": {
            "@attr": {"totalPages": str(total_pages)},
            "track": tracks or [],
        }
    }


@pytest.mark.asyncio
async def test_progress_cb_called_per_page():
    """
    GIVEN a 3-page fetch with progress_cb provided
    WHEN fetch_all_recent_tracks_async runs
    THEN progress_cb is invoked 3 times: (1,3,1), (2,3,2), (3,3,3).
    """
    cb = MagicMock()
    page_payload = _make_page(3)

    with (
        patch(
            "scrobblescope.lastfm.fetch_recent_tracks_page_async",
            new_callable=AsyncMock,
            return_value=page_payload,
        ),
        patch("scrobblescope.lastfm.create_optimized_session") as mock_session,
    ):
        mock_session.return_value.__aenter__ = AsyncMock(return_value=MagicMock())
        mock_session.return_value.__aexit__ = AsyncMock(return_value=False)

        pages, meta = await fetch_all_recent_tracks_async("user", 0, 1, progress_cb=cb)

    assert cb.call_count == 3
    # First call is always (1, total_pages, 1) after page 1
    cb.assert_any_call(1, 3, 1)
    # Final call should report all pages done
    cb.assert_any_call(3, 3, 3)
    assert meta["status"] == "ok"


@pytest.mark.asyncio
async def test_progress_cb_single_page():
    """
    GIVEN a 1-page fetch with progress_cb provided
    WHEN fetch_all_recent_tracks_async runs
    THEN progress_cb is invoked exactly once with (1, 1, 1).
    """
    cb = MagicMock()
    page_payload = _make_page(1)

    with (
        patch(
            "scrobblescope.lastfm.fetch_recent_tracks_page_async",
            new_callable=AsyncMock,
            return_value=page_payload,
        ),
        patch("scrobblescope.lastfm.create_optimized_session") as mock_session,
    ):
        mock_session.return_value.__aenter__ = AsyncMock(return_value=MagicMock())
        mock_session.return_value.__aexit__ = AsyncMock(return_value=False)

        pages, meta = await fetch_all_recent_tracks_async("user", 0, 1, progress_cb=cb)

    cb.assert_called_once_with(1, 1, 1)
    assert len(pages) == 1


@pytest.mark.asyncio
async def test_fetch_all_without_a_progress_callback_still_fetches_every_page():
    """
    GIVEN a three-page fetch with progress_cb=None, page 3 failing (None)
    WHEN fetch_all_recent_tracks_async runs
    THEN pages 2 and 3 are both requested, the page that answered is kept, and
    the metadata reports the dropped one: the no-callback call takes the same
    single fan-out the callback call does.
    """
    page_payload = _make_page(3)
    requested = []

    async def fake_page(session, username, from_ts, to_ts, page, **kwargs):
        requested.append(page)
        return None if page == 3 else page_payload

    with (
        patch("scrobblescope.lastfm.fetch_recent_tracks_page_async", new=fake_page),
        patch("scrobblescope.lastfm.create_optimized_session") as mock_session,
    ):
        mock_session.return_value.__aenter__ = AsyncMock(return_value=MagicMock())
        mock_session.return_value.__aexit__ = AsyncMock(return_value=False)

        pages, meta = await fetch_all_recent_tracks_async("user", 0, 1)

    assert sorted(requested) == [1, 2, 3]
    assert len(pages) == 2
    assert meta["status"] == "partial"
    assert meta["pages_dropped"] == 1


@pytest.mark.asyncio
async def test_progress_cb_counts_failed_pages():
    """
    GIVEN a 3-page fetch where page 3 fails (returns None)
    WHEN fetch_all_recent_tracks_async runs with progress_cb
    THEN progress_cb still fires for the failed page and metadata shows partial.
    """
    cb = MagicMock()
    page_payload = _make_page(3)

    side_effects = [page_payload, page_payload, None]  # page 1, 2 ok; 3 fails

    with (
        patch(
            "scrobblescope.lastfm.fetch_recent_tracks_page_async",
            new_callable=AsyncMock,
            side_effect=side_effects,
        ),
        patch("scrobblescope.lastfm.create_optimized_session") as mock_session,
    ):
        mock_session.return_value.__aenter__ = AsyncMock(return_value=MagicMock())
        mock_session.return_value.__aexit__ = AsyncMock(return_value=False)

        pages, meta = await fetch_all_recent_tracks_async("user", 0, 1, progress_cb=cb)

    # All 3 pages trigger callbacks (1 initial + 2 remaining)
    assert cb.call_count == 3
    assert meta["status"] == "partial"
    assert meta["pages_dropped"] == 1
    # Only 2 successful pages collected
    assert len(pages) == 2


@pytest.mark.asyncio
async def test_progress_cb_provides_received_count():
    """
    GIVEN a 3-page fetch where page 3 fails (returns None)
    WHEN fetch_all_recent_tracks_async runs with a three-argument callback
    THEN pages_received accurately reflects only successful pages (2, not 3).
    """
    recorded = []

    def cb(pages_done, total_pages, pages_received):
        recorded.append((pages_done, total_pages, pages_received))

    page_payload = _make_page(3)
    side_effects = [page_payload, page_payload, None]

    with (
        patch(
            "scrobblescope.lastfm.fetch_recent_tracks_page_async",
            new_callable=AsyncMock,
            side_effect=side_effects,
        ),
        patch("scrobblescope.lastfm.create_optimized_session") as mock_session,
    ):
        mock_session.return_value.__aenter__ = AsyncMock(return_value=MagicMock())
        mock_session.return_value.__aexit__ = AsyncMock(return_value=False)

        pages, meta = await fetch_all_recent_tracks_async("user", 0, 1, progress_cb=cb)

    assert len(recorded) == 3
    # Initial page: 1 attempt, 3 total, 1 received
    assert recorded[0] == (1, 3, 1)
    # Page 2 ok: 2 attempts, 3 total, 2 received
    assert recorded[1] == (2, 3, 2)
    # Page 3 failed: 3 attempts, 3 total, still 2 received!
    assert recorded[2] == (3, 3, 2)


@pytest.mark.asyncio
async def test_fetch_all_first_page_missing_attr_returns_error_metadata():
    """
    GIVEN a first page that is valid JSON but has no recenttracks.@attr.totalPages
    WHEN fetch_all_recent_tracks_async runs
    THEN it returns the same lastfm_unavailable error metadata as no page at
    all, instead of letting KeyError escape (Finding 1b).
    """
    malformed_page = {"recenttracks": {"track": []}}

    with (
        patch(
            "scrobblescope.lastfm.fetch_recent_tracks_page_async",
            new_callable=AsyncMock,
            return_value=malformed_page,
        ),
        patch("scrobblescope.lastfm.create_optimized_session") as mock_session,
    ):
        mock_session.return_value.__aenter__ = AsyncMock(return_value=MagicMock())
        mock_session.return_value.__aexit__ = AsyncMock(return_value=False)

        pages, meta = await fetch_all_recent_tracks_async("user", 0, 1)

    assert pages == []
    assert meta == {"status": "error", "reason": "lastfm_unavailable"}


# --- page cache: only a well-formed page is cached (review A1) ---


@pytest.fixture
def empty_request_cache():
    """Run a test against an empty REQUEST_CACHE, restored afterwards."""
    with patch.dict("scrobblescope.utils.REQUEST_CACHE", clear=True) as cache:
        yield cache


def _page_session(*payloads):
    """A session whose successive GETs answer 200 with each of *payloads*."""
    session = MagicMock()
    contexts = []
    for payload in payloads:
        resp = AsyncMock()
        resp.status = 200
        resp.json = AsyncMock(return_value=payload)
        contexts.append(make_response_context(resp))
    session.get.side_effect = contexts
    return session


async def _fetch_page_once(session, retries=1):
    with (
        patch(
            "scrobblescope.lastfm.get_lastfm_limiter", return_value=NoopAsyncContext()
        ),
        patch("scrobblescope.utils.asyncio.sleep", new_callable=AsyncMock),
    ):
        return await fetch_recent_tracks_page_async(
            session, "flounder14", 1, 2, page=1, retries=retries
        )


@pytest.mark.asyncio
async def test_fetch_recent_tracks_page_retry_after_malformed_page_reaches_network(
    empty_request_cache,
):
    """
    GIVEN a first response that is JSON but has no recenttracks.@attr
    AND a second, well-formed response
    WHEN fetch_recent_tracks_page_async is called twice
    THEN the malformed page is not returned and not cached, so the second
    call reaches the network and returns the good page (review A1).
    """
    malformed = {"recenttracks": {"track": []}}
    good = _make_page(1)
    session = _page_session(malformed, good)

    first = await _fetch_page_once(session)
    second = await _fetch_page_once(session)

    assert first is None
    assert second == good
    assert session.get.call_count == 2


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "bad_payload",
    [
        {"error": 6, "message": "User not found"},
        {"recenttracks": {"track": []}},
        {"recenttracks": {"@attr": {"totalPages": "many"}, "track": []}},
        {"recenttracks": {"@attr": {}, "track": []}},
        {"recenttracks": []},
        [],
    ],
    ids=[
        "error-payload",
        "no-attr",
        "non-integer-total-pages",
        "attr-without-total-pages",
        "recenttracks-not-a-mapping",
        "body-not-a-mapping",
    ],
)
async def test_fetch_recent_tracks_page_does_not_cache_a_malformed_page(
    bad_payload, empty_request_cache
):
    """
    GIVEN Last.fm serves a 200 whose body is not a well-formed page
    WHEN fetch_recent_tracks_page_async runs
    THEN the page is retried and, staying bad, returns None; REQUEST_CACHE
    stays empty and the network was hit once per attempt.
    """
    session = _page_session(*[bad_payload] * 2)

    result = await _fetch_page_once(session, retries=2)

    assert result is None
    assert empty_request_cache == {}
    assert session.get.call_count == 2


@pytest.mark.asyncio
async def test_fetch_recent_tracks_page_recovers_within_one_call(
    empty_request_cache,
):
    """
    GIVEN a bad 200 body on the first attempt and a good page on the second
    WHEN one fetch_recent_tracks_page_async call runs with retries=2
    THEN it returns the good page after two GETs.
    """
    good = _make_page(1)
    session = _page_session({"error": 8, "message": "Operation failed"}, good)

    result = await _fetch_page_once(session, retries=2)

    assert result == good
    assert session.get.call_count == 2


@pytest.mark.asyncio
async def test_fetch_all_counts_an_error_payload_page_as_dropped(
    empty_request_cache,
):
    """
    GIVEN page 2 of 3 answers {"error": 8} on every attempt
    WHEN fetch_all_recent_tracks_async runs on the progress_cb path
    THEN the page is retried, dropped and counted: status partial, one page
    dropped, two pages returned (review S1-2).
    """
    requested = []
    pages_by_number = {1: _make_page(3), 3: _make_page(3)}

    def get(url, params):
        page = params["page"]
        requested.append(page)
        resp = AsyncMock()
        resp.status = 200
        resp.json = AsyncMock(
            return_value=pages_by_number.get(page, {"error": 8, "message": "x"})
        )
        return make_response_context(resp)

    session = MagicMock()
    session.get.side_effect = get

    with (
        patch("scrobblescope.lastfm.create_optimized_session") as mock_session,
        patch(
            "scrobblescope.lastfm.get_lastfm_limiter", return_value=NoopAsyncContext()
        ),
        patch("scrobblescope.utils.asyncio.sleep", new_callable=AsyncMock),
    ):
        mock_session.return_value.__aenter__ = AsyncMock(return_value=session)
        mock_session.return_value.__aexit__ = AsyncMock(return_value=False)

        pages, meta = await fetch_all_recent_tracks_async(
            "user", 0, 1, progress_cb=lambda done, total, received: None
        )

    assert meta["status"] == "partial"
    assert meta["pages_dropped"] == 1
    assert len(pages) == 2
    assert requested.count(2) == 3


@pytest.mark.asyncio
@pytest.mark.parametrize("body", [5, True, []], ids=["int", "bool", "list"])
async def test_fetch_all_first_page_not_an_object_returns_error_metadata(
    body, empty_request_cache
):
    """
    GIVEN page 1 answers a 200 whose body is a scalar or a list
    WHEN fetch_all_recent_tracks_async runs
    THEN it returns the lastfm_unavailable error metadata and raises nothing
    (review S1-12).
    """
    session = _page_session(*[body] * 3)

    with (
        patch("scrobblescope.lastfm.create_optimized_session") as mock_session,
        patch(
            "scrobblescope.lastfm.get_lastfm_limiter", return_value=NoopAsyncContext()
        ),
        patch("scrobblescope.utils.asyncio.sleep", new_callable=AsyncMock),
    ):
        mock_session.return_value.__aenter__ = AsyncMock(return_value=session)
        mock_session.return_value.__aexit__ = AsyncMock(return_value=False)

        pages, meta = await fetch_all_recent_tracks_async("user", 0, 1)

    assert pages == []
    assert meta == {"status": "error", "reason": "lastfm_unavailable"}


@pytest.mark.asyncio
async def test_fetch_recent_tracks_page_still_caches_a_well_formed_page(
    empty_request_cache,
):
    """
    GIVEN a well-formed page was fetched
    WHEN the same page is requested again
    THEN it is answered from REQUEST_CACHE with no second network call.
    """
    good = _make_page(4)
    session = _page_session(good)

    first = await _fetch_page_once(session)
    second = await _fetch_page_once(session)

    assert first == good
    assert second == good
    assert session.get.call_count == 1
    assert len(empty_request_cache) == 1


# --- a raising page fetch leaves no sibling running (review A2) ---


class _PageFetchLedger:
    """Fake page fetcher recording how many fetches started and settled.

    Page 1 reports six pages. Page 3 raises the mid-job 404 UserNotFoundError;
    every other later page waits far longer than the test runs, so it is
    still in flight when page 3 raises unless something cancels it.
    """

    def __init__(self):
        self.started = 0
        self.settled = 0
        self.cancelled = 0

    async def __call__(self, session, username, from_ts, to_ts, page, **kwargs):
        if page == 1:
            return _make_page(6)
        self.started += 1
        try:
            if page == 3:
                await asyncio.sleep(0.01)
                raise UserNotFoundError()
            await asyncio.sleep(30)
            return _make_page(6)
        except asyncio.CancelledError:
            self.cancelled += 1
            raise
        finally:
            self.settled += 1


async def _run_fetch_all_with_raising_page(ledger, progress_cb):
    with (
        patch("scrobblescope.lastfm.fetch_recent_tracks_page_async", new=ledger),
        patch("scrobblescope.lastfm.create_optimized_session") as mock_session,
    ):
        mock_session.return_value.__aenter__ = AsyncMock(return_value=MagicMock())
        mock_session.return_value.__aexit__ = AsyncMock(return_value=False)
        # Without the cancel loop the drain waits out the 30s sleeps; the
        # timeout turns that hang into a failure in 2s (F-B23-31, S1-9).
        async with asyncio.timeout(2):
            with pytest.raises(UserNotFoundError) as excinfo:
                await fetch_all_recent_tracks_async(
                    "ghost", 0, 1, progress_cb=progress_cb
                )
    return excinfo.value


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "progress_cb",
    [MagicMock(), None],
    ids=["with-progress-callback", "without-progress-callback"],
)
async def test_fetch_all_cancels_sibling_fetches_when_one_page_raises(progress_cb):
    """
    GIVEN a six-page fetch where page 3 raises the 404 UserNotFoundError
    WHEN fetch_all_recent_tracks_async runs, with or without progress_cb
    THEN the same exception reaches the caller unwrapped, and every page
    fetch that started has settled (none left pending) (review A2).
    """
    ledger = _PageFetchLedger()

    exc = await _run_fetch_all_with_raising_page(ledger, progress_cb)

    assert type(exc) is UserNotFoundError
    assert ledger.started == 5
    assert ledger.settled == ledger.started
    # The four fetches still sleeping were cancelled, not left to finish.
    assert ledger.cancelled == 4


# --- F-B23-23: privacy and existence verdicts are cached only when genuine ---


def _mock_get_returning(status, body):
    """Answer every precheck GET with *status* and *body*, off the real throttle.

    Returns an ExitStack; the caller closes it.
    """
    patcher = contextlib.ExitStack()
    mock_get = patcher.enter_context(patch("aiohttp.ClientSession.get"))
    patcher.enter_context(
        patch(
            "scrobblescope.lastfm.get_lastfm_limiter", return_value=NoopAsyncContext()
        )
    )
    resp = AsyncMock()
    resp.status = status
    resp.headers = {}
    resp.json.return_value = body
    resp.raise_for_status = MagicMock()
    mock_get.return_value.__aenter__.return_value = resp
    return patcher


@pytest.mark.asyncio
async def test_check_profile_is_public_never_caches_a_private_verdict():
    """
    GIVEN Last.fm answers 403 / error 17 (a private profile)
    WHEN check_profile_is_public runs
    THEN it returns False and stores nothing, so a user who then makes the
    profile public is not refused from the cache for an hour.
    """
    patcher = _mock_get_returning(403, {"error": 17, "message": "Login required"})
    try:
        with (
            patch("scrobblescope.lastfm.get_cached_response", return_value=None),
            patch("scrobblescope.lastfm.set_cached_response") as mock_set,
        ):
            assert await check_profile_is_public("private_user") is False
    finally:
        patcher.close()
    mock_set.assert_not_called()


@pytest.mark.asyncio
async def test_check_profile_is_public_caches_only_a_well_formed_public_answer():
    """
    GIVEN a public answer, and a 200 body that is not a recenttracks payload
    WHEN check_profile_is_public runs for each
    THEN only the well-formed one is stored; the odd body raises unavailable
    rather than reading as public.
    """
    public = {"recenttracks": {"track": []}}
    patcher = _mock_get_returning(200, public)
    try:
        with (
            patch("scrobblescope.lastfm.get_cached_response", return_value=None),
            patch("scrobblescope.lastfm.set_cached_response") as mock_set,
        ):
            assert await check_profile_is_public("public_user") is True
    finally:
        patcher.close()
    mock_set.assert_called_once()
    assert mock_set.call_args[0][1] == public

    patcher = _mock_get_returning(200, {"message": "odd"})
    try:
        with (
            patch("scrobblescope.lastfm.get_cached_response", return_value=None),
            patch("scrobblescope.lastfm.set_cached_response") as mock_set,
        ):
            with pytest.raises(ProviderError) as excinfo:
                await check_profile_is_public("odd_user")
    finally:
        patcher.close()
    assert excinfo.value.kind == "unavailable"
    mock_set.assert_not_called()


@pytest.mark.asyncio
async def test_check_user_exists_treats_error_6_in_a_200_body_as_not_found():
    """
    GIVEN Last.fm answers HTTP 200 with error 6 (user not found)
    WHEN check_user_exists runs
    THEN exists is False and the body is not cached as a hit.
    """
    patcher = _mock_get_returning(200, {"error": 6, "message": "User not found"})
    try:
        with (
            patch("scrobblescope.lastfm.get_cached_response", return_value=None),
            patch("scrobblescope.lastfm.set_cached_response") as mock_set,
        ):
            result = await check_user_exists("ghost")
    finally:
        patcher.close()
    assert result == {"exists": False, "registered_year": None}
    mock_set.assert_not_called()


@pytest.mark.asyncio
async def test_check_user_exists_caches_a_genuine_hit():
    """
    GIVEN a 200 body carrying the user
    WHEN check_user_exists runs
    THEN exists is True and the body is cached.
    """
    body = {"user": {"name": "u", "registered": {"unixtime": "1451606400"}}}
    patcher = _mock_get_returning(200, body)
    try:
        with (
            patch("scrobblescope.lastfm.get_cached_response", return_value=None),
            patch("scrobblescope.lastfm.set_cached_response") as mock_set,
        ):
            result = await check_user_exists("u")
    finally:
        patcher.close()
    assert result["exists"] is True
    mock_set.assert_called_once()


@pytest.mark.asyncio
@pytest.mark.parametrize("private_via", ["error_17_in_403", "error_17_in_200"])
async def test_page_fetch_reports_a_private_profile_without_retrying(private_via):
    """
    GIVEN Last.fm answers a job's page fetch with error 17 (in a 403 or a 200)
    WHEN fetch_recent_tracks_page_async runs with retries available
    THEN it raises PrivateProfileError at once (one request, no retry), which
    classifies as private_profile, not as an outage.
    """
    session = MagicMock()
    resp = AsyncMock()
    resp.status = 403 if private_via == "error_17_in_403" else 200
    resp.json.return_value = {"error": 17, "message": "Login required"}
    session.get.return_value = make_response_context(resp)

    with (
        patch("scrobblescope.lastfm.get_cached_response", return_value=None),
        patch(
            "scrobblescope.lastfm.get_lastfm_limiter", return_value=NoopAsyncContext()
        ),
        patch("asyncio.sleep", new_callable=AsyncMock),
    ):
        with pytest.raises(PrivateProfileError) as excinfo:
            await fetch_recent_tracks_page_async(
                session, "went_private", 1, 2, page=1, retries=3
            )

    assert session.get.call_count == 1
    assert classify_exception_to_error_code(excinfo.value) == "private_profile"


# --- F-B23-30: a lone recenttracks.track object -------------------------------


def _page_with_track(track):
    return {"recenttracks": {"@attr": {"totalPages": "1"}, "track": track}}


@pytest.mark.asyncio
async def test_lone_track_object_is_normalised_to_a_one_item_list():
    """
    GIVEN Last.fm serves recenttracks.track as a bare object
    WHEN a page is fetched
    THEN the page handed on carries a one-item list, so the aggregators do
    not iterate the object's keys.
    """
    lone = {"name": "Song", "artist": {"#text": "A"}}
    session = MagicMock()
    resp = AsyncMock()
    resp.status = 200
    resp.json.return_value = _page_with_track(lone)
    session.get.return_value = make_response_context(resp)

    with (
        patch("scrobblescope.lastfm.get_cached_response", return_value=None),
        patch("scrobblescope.lastfm.set_cached_response"),
        patch(
            "scrobblescope.lastfm.get_lastfm_limiter", return_value=NoopAsyncContext()
        ),
    ):
        page = await fetch_recent_tracks_page_async(
            session, "flounder14", 1, 2, page=1, retries=1
        )

    assert page["recenttracks"]["track"] == [lone]


@pytest.mark.parametrize("bad_track", ["oops", 5, None])
def test_page_with_a_track_of_any_other_shape_is_not_well_formed(bad_track):
    assert _is_well_formed_page(_page_with_track(bad_track)) is False
    assert _is_well_formed_page(_page_with_track([])) is True


# --- F-B23-21: only the typed failures skip the retries ------------------------


@pytest.mark.asyncio
async def test_page_fetch_retries_a_malformed_retry_after_instead_of_raising():
    """
    GIVEN Last.fm answers 429 with an HTTP-date Retry-After, then a good page
    WHEN fetch_recent_tracks_page_async runs
    THEN the bad header costs one retry and the page is returned; before, its
    ValueError ended the job with no retry.
    """
    session = MagicMock()
    throttled = AsyncMock()
    throttled.status = 429
    throttled.headers = {"Retry-After": "Wed, 21 Oct 2026 07:28:00 GMT"}
    good = AsyncMock()
    good.status = 200
    good.json.return_value = _make_page(1)
    session.get.side_effect = [
        make_response_context(throttled),
        make_response_context(good),
    ]

    with (
        patch("scrobblescope.lastfm.get_cached_response", return_value=None),
        patch("scrobblescope.lastfm.set_cached_response"),
        patch(
            "scrobblescope.lastfm.get_lastfm_limiter", return_value=NoopAsyncContext()
        ),
        patch("asyncio.sleep", new_callable=AsyncMock),
    ):
        page = await fetch_recent_tracks_page_async(
            session, "someone", 1, 2, page=1, retries=3
        )

    assert page == _make_page(1)
    assert session.get.call_count == 2


@pytest.mark.asyncio
async def test_page_fetch_reads_an_error_body_leniently_and_retries(caplog):
    """
    GIVEN Last.fm answers 500 with a body that is not valid UTF-8
    WHEN fetch_recent_tracks_page_async reads the body
    THEN the undecodable body is an outage, logged with its status and
    retried, rather than a UnicodeDecodeError escaping the page read.
    """
    undecodable = UnicodeDecodeError("utf-8", b"\xff\xfe", 0, 1, "invalid start")
    session = MagicMock()
    bad_body = AsyncMock()
    bad_body.status = 500
    bad_body.content_type = "text/html"
    bad_body.json = AsyncMock(side_effect=undecodable)
    bad_body.text = AsyncMock(side_effect=undecodable)
    session.get.return_value = make_response_context(bad_body)

    with (
        patch("scrobblescope.lastfm.get_cached_response", return_value=None),
        patch(
            "scrobblescope.lastfm.get_lastfm_limiter", return_value=NoopAsyncContext()
        ),
        patch("asyncio.sleep", new_callable=AsyncMock),
        caplog.at_level(logging.WARNING),
    ):
        page = await fetch_recent_tracks_page_async(
            session, "someone", 1, 2, page=1, retries=2
        )

    assert page is None
    assert session.get.call_count == 2
    assert caplog.text.count("Unexpected Last.fm status 500 on page 1") == 2
    assert "UnicodeDecodeError" not in caplog.text


def _page_session_answering(status, body):
    """A session whose every GET answers *status*; *body* None is not JSON."""
    session = MagicMock()
    resp = AsyncMock()
    resp.status = status
    resp.headers = {}
    resp.content_type = "application/json"
    resp.text = AsyncMock(return_value="")
    if body is None:
        resp.json.side_effect = ValueError("not json")
    else:
        resp.json.return_value = body
    session.get.return_value = make_response_context(resp)
    return session


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status", "body", "expected_text", "level"),
    [
        (
            403,
            {"message": "Forbidden Zq"},
            "HTTP 403, error number none",
            logging.ERROR,
        ),
        (403, None, "HTTP 403, error number none", logging.ERROR),
        (503, {"message": "Busy Zq"}, "status 503", logging.WARNING),
        (
            200,
            {"error": 2, "message": "Gone Zq"},
            "HTTP 200, error number 2",
            logging.ERROR,
        ),
    ],
    ids=["403-unknown-body", "403-not-json", "503", "2-in-200"],
)
async def test_page_fetch_outage_is_retried_and_given_up_as_none(
    status, body, expected_text, level, caplog
):
    """
    GIVEN Last.fm answers every attempt at a page with an outage: a 403 with
    no number, a 503, or an unexpected number (2) in a 200
    WHEN fetch_recent_tracks_page_async runs with three attempts
    THEN the page is retried and given up as None, and each attempt is
    logged at the code table's level (ERROR for an unexpected answer,
    WARNING for a transient one) with the status, never the body text.
    """
    session = _page_session_answering(status, body)

    with (
        patch("scrobblescope.lastfm.get_cached_response", return_value=None),
        patch(
            "scrobblescope.lastfm.get_lastfm_limiter", return_value=NoopAsyncContext()
        ),
        patch("asyncio.sleep", new_callable=AsyncMock),
        caplog.at_level(logging.DEBUG),
    ):
        result = await fetch_recent_tracks_page_async(
            session, "someone", 1, 2, page=1, retries=3
        )

    assert result is None
    assert session.get.call_count == 3
    lines = [r for r in caplog.records if expected_text in r.getMessage()]
    assert [r.levelno for r in lines] == [level] * 3
    assert "Zq" not in caplog.text
    assert "someone" not in caplog.text


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status", "number"),
    [(403, 33), (200, 33), (403, 10), (403, 26)],
    ids=["33-in-403", "33-in-200", "10-in-403", "26-in-403"],
)
async def test_page_fetch_refused_raises_after_one_request(status, number, caplog):
    """
    GIVEN Last.fm refuses our access to a page (error 33, 10 or 26)
    WHEN fetch_recent_tracks_page_async runs with retries left
    THEN it raises ProviderError("lastfm", "refused") after exactly one
    request, logged at ERROR with the status and number, never the body.
    """
    session = _page_session_answering(status, {"error": number, "message": "No Zq"})

    with (
        patch("scrobblescope.lastfm.get_cached_response", return_value=None),
        patch(
            "scrobblescope.lastfm.get_lastfm_limiter", return_value=NoopAsyncContext()
        ),
        patch("asyncio.sleep", new_callable=AsyncMock),
        caplog.at_level(logging.DEBUG),
    ):
        with pytest.raises(ProviderError) as excinfo:
            await fetch_recent_tracks_page_async(
                session, "someone", 1, 2, page=2, retries=3
            )

    assert excinfo.value.kind == "refused"
    assert classify_exception_to_error_code(excinfo.value) == "lastfm_refused"
    assert session.get.call_count == 1
    lines = [r for r in caplog.records if f"HTTP {status}" in r.getMessage()]
    assert [r.levelno for r in lines] == [logging.ERROR]
    assert f"error number {number}" in lines[0].getMessage()
    assert "Zq" not in caplog.text
    assert "someone" not in caplog.text


# --- fetch_scrobbles: pages in, plays out (Task 23c) ---------------------------


def _scrobble_page(tracks, number=1, total=1):
    return {
        "recenttracks": {
            "@attr": {"page": str(number), "totalPages": str(total)},
            "track": tracks,
        }
    }


def _raw(artist, album, name, uts):
    return {
        "artist": {"#text": artist},
        "album": {"#text": album},
        "name": name,
        "date": {"uts": str(uts)},
    }


async def _scrobbles(pages, meta=None, window=None, progress_cb=None):
    """Run ``fetch_scrobbles`` over ``pages``; return (result, the fetch mock)."""
    meta = meta or {
        "status": "ok",
        "pages_expected": len(pages),
        "pages_received": len(pages),
    }
    with patch(
        "scrobblescope.lastfm.fetch_all_recent_tracks_async",
        new_callable=AsyncMock,
        return_value=(pages, meta),
    ) as fetch:
        result = await fetch_scrobbles(
            "anyone", window or Window.year(2023), progress_cb=progress_cb
        )
    return result, fetch


@pytest.mark.asyncio
async def test_fetch_scrobbles_hands_back_plays_with_utc_timestamps():
    """
    GIVEN a page with one scrobble at 2023-06-15T12:00:00Z
    WHEN fetch_scrobbles runs
    THEN the play carries that moment with tzinfo exactly UTC, and the three names.

    Planted defect: read the artist from the album's key and the album from the
    artist's.
    """
    page = _scrobble_page([_raw("Mitski", "Laurel Hell", "Heat Lightning", 1686830400)])

    result, _ = await _scrobbles([page])

    (play,) = result.plays
    assert play.played_at == datetime(2023, 6, 15, 12, tzinfo=UTC)
    assert play.played_at.tzinfo is UTC
    assert (play.artist, play.album, play.track) == (
        "Mitski",
        "Laurel Hell",
        "Heat Lightning",
    )


@pytest.mark.asyncio
async def test_a_play_at_2330_utc_keeps_its_utc_day():
    """
    GIVEN a scrobble at 23:30 UTC on 2026-04-10
    WHEN fetch_scrobbles runs
    THEN its day is the UTC day, whatever zone the host is in.

    Planted defect: decode the timestamp with the host's local zone. The play
    then has no tzinfo and its constructor refuses it.
    """
    page = _scrobble_page([_raw("A", "B", "C", 1775863800)])

    result, _ = await _scrobbles([page], window=Window.year(2026))

    assert result.plays[0].played_at.date() == date(2026, 4, 10)
    assert result.plays[0].played_at.tzinfo is UTC


@pytest.mark.asyncio
async def test_the_now_playing_entry_is_dropped_and_counted():
    """
    GIVEN a now-playing entry (no date) beside a dated scrobble
    WHEN fetch_scrobbles runs
    THEN one play is returned and one undated entry is counted.

    Planted defect: turn the undated entry into a play.
    """
    now_playing = {"artist": {"#text": "A"}, "album": {"#text": "B"}, "name": "C"}
    page = _scrobble_page([now_playing, _raw("A", "B", "C", 1686830400)])

    result, _ = await _scrobbles([page])

    assert len(result.plays) == 1
    assert (result.dropped_undated, result.dropped_malformed) == (1, 0)


@pytest.mark.asyncio
async def test_an_unreadable_entry_is_dropped_and_counted_not_fatal(caplog):
    """
    GIVEN entries that are not objects, have a non-numeric timestamp, or one too
    large to be a date, beside a good scrobble
    WHEN fetch_scrobbles runs
    THEN the good one is returned, the three bad ones are counted, and the log
    names their count and nothing of their content.

    Planted defect: let the first unreadable entry raise.
    """
    bad_text = _raw("Zqxv Artist", "Zqxv Album", "Zqxv Track", "abc")
    too_big = _raw("Zqxv Artist", "Zqxv Album", "Zqxv Track", "9" * 20)
    page = _scrobble_page(["Zqxv", bad_text, too_big, _raw("A", "B", "C", 1686830400)])

    with caplog.at_level(logging.DEBUG):
        result, _ = await _scrobbles([page])

    assert len(result.plays) == 1
    assert result.dropped_malformed == 3
    assert "3 entries" in caplog.text
    assert "Zqxv" not in caplog.text


@pytest.mark.asyncio
async def test_a_missing_name_becomes_an_empty_string():
    """
    GIVEN an entry with no album object at all
    WHEN fetch_scrobbles runs
    THEN its play has an empty album: the aggregators decide what an empty name
    means, the border does not invent one.

    Planted defect: default a missing album to "...".
    """
    entry = {"artist": {"#text": "A"}, "name": "C", "date": {"uts": "1686830400"}}

    result, _ = await _scrobbles([_scrobble_page([entry])])

    assert result.plays[0].album == ""


@pytest.mark.asyncio
async def test_plays_leave_in_page_order_whatever_order_the_pages_arrive():
    """
    GIVEN page 2 arrives before page 1
    WHEN fetch_scrobbles runs
    THEN the plays are ordered by page number, so "first seen" does not depend
    on which page the network answered first.

    Planted defect: keep arrival order.
    """
    first = _scrobble_page([_raw("A", "B", "one", 1686830400)], number=1, total=2)
    second = _scrobble_page([_raw("A", "B", "two", 1686830401)], number=2, total=2)

    result, _ = await _scrobbles([second, first])

    assert [play.track for play in result.plays] == ["one", "two"]


@pytest.mark.asyncio
async def test_the_summary_reports_dropped_pages():
    """
    GIVEN a fetch that read 3 of 5 pages
    WHEN fetch_scrobbles runs
    THEN the summary is partial with two pages dropped and 40 percent lost.

    Planted defect: compute the loss percentage against the pages received
    instead of the pages expected.
    """
    meta = {
        "status": "partial",
        "pages_expected": 5,
        "pages_received": 3,
        "pages_dropped": 2,
    }
    pages = [_scrobble_page([], n, 5) for n in (1, 2, 3)]

    result, _ = await _scrobbles(pages, meta)

    assert result.summary == FetchSummary(pages_expected=5, pages_received=3)
    assert result.summary.partial is True
    assert result.summary.pages_dropped == 2
    assert result.summary.data_loss_pct == 40


@pytest.mark.asyncio
async def test_metadata_without_page_counts_is_a_complete_fetch():
    """
    GIVEN metadata that carries only a status
    WHEN fetch_scrobbles runs
    THEN the summary is not partial and computing its loss does not divide by zero.

    Planted defect: divide by pages_expected without a guard.
    """
    result, _ = await _scrobbles([_scrobble_page([])], meta={"status": "ok"})

    assert result.summary.partial is False
    assert result.summary.pages_dropped == 0
    assert result.summary.data_loss_pct == 0


@pytest.mark.asyncio
async def test_an_unusable_first_page_raises_the_typed_unavailable_failure():
    """
    GIVEN the page layer reports that page 1 never answered
    WHEN fetch_scrobbles runs
    THEN it raises the typed Last.fm-unavailable failure, which classifies as
    lastfm_unavailable and names no username.

    Planted defect: return an empty fetch instead of raising.
    """
    meta = {"status": "error", "reason": "lastfm_unavailable"}

    with pytest.raises(ProviderError) as excinfo:
        await _scrobbles([], meta)

    assert classify_exception_to_error_code(excinfo.value) == "lastfm_unavailable"
    assert "anyone" not in str(excinfo.value)


@pytest.mark.asyncio
async def test_fetch_scrobbles_passes_the_window_and_callback_through():
    """
    GIVEN a year window and a progress callback
    WHEN fetch_scrobbles runs
    THEN the page layer is asked for that window's epoch bounds with the very
    same callback.

    Planted defect: drop the progress callback from the page-layer call.
    """
    callback = MagicMock()

    _, fetch = await _scrobbles(
        [_scrobble_page([])], window=Window.year(2024), progress_cb=callback
    )

    fetch.assert_awaited_once_with(
        "anyone", 1704067200, 1735689599, progress_cb=callback
    )


@pytest.mark.asyncio
async def test_fetch_scrobbles_logs_no_listening_facts(caplog):
    """
    GIVEN pages whose names are distinctive markers, with a dropped entry
    WHEN fetch_scrobbles runs at DEBUG
    THEN no marker reaches any log record.

    Planted defect: log each play it builds (its names) at DEBUG.
    """
    page = _scrobble_page(
        [_raw("Zqxv Artist", "Zqxv Album", "Zqxv Track", 1686830400), "Zqxv"]
    )

    with caplog.at_level(logging.DEBUG):
        await _scrobbles([page])

    assert "Zqxv" not in caplog.text


def test_a_closed_event_loop_leaves_no_lastfm_limiter_behind():
    """GIVEN several short-lived event loops that each acquired the Last.fm limiter
    and were then closed (as every username precheck's fresh loop is)
    and one loop that acquired it and is still open but not running
    WHEN a live loop acquires the limiter twice
    THEN both acquires use the same per-loop limiter, and _LASTFM_LIMITERS
    holds only the two open loops' entries
    """
    from scrobblescope import utils

    closed_count = 3

    async def acquire_once():
        limiter = utils.get_lastfm_limiter()
        async with limiter:
            pass
        return limiter._limiter

    saved = dict(utils._LASTFM_LIMITERS)
    utils._LASTFM_LIMITERS.clear()
    open_loop = asyncio.new_event_loop()
    live_loop = asyncio.new_event_loop()
    try:
        open_loop.run_until_complete(acquire_once())
        for _ in range(closed_count):
            loop = asyncio.new_event_loop()
            try:
                loop.run_until_complete(acquire_once())
            finally:
                loop.close()

        async def acquire_twice():
            return await acquire_once(), await acquire_once()

        first, second = live_loop.run_until_complete(acquire_twice())
        assert first is second
        assert set(utils._LASTFM_LIMITERS) == {open_loop, live_loop}
    finally:
        open_loop.close()
        live_loop.close()
        utils._LASTFM_LIMITERS.clear()
        utils._LASTFM_LIMITERS.update(saved)
