import asyncio
import logging
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import aiohttp

from scrobblescope.config import (
    LASTFM_API_KEY,
    LASTFM_REQUESTS_PER_SECOND,
    MAX_CONCURRENT_LASTFM,
)
from scrobblescope.errors import PrivateProfileError, ProviderError, UserNotFoundError
from scrobblescope.plays import Play, Window
from scrobblescope.utils import (
    cancel_and_drain,
    create_optimized_session,
    get_cached_response,
    get_lastfm_limiter,
    parse_retry_after,
    retry_with_semaphore,
    set_cached_response,
)


async def check_user_exists(username):
    """Verify if a Last.fm user exists and return registration year.

    Returns a dict with ``exists`` (bool) and ``registered_year`` (int or None).
    """

    def _extract_year(data):
        try:
            ts = int(data["user"]["registered"]["unixtime"])
            return datetime.fromtimestamp(ts, tz=UTC).year
        except (KeyError, TypeError, ValueError):
            return None

    # Error 6 in the body, or HTTP 404, is not-found. A rate limit, a refusal,
    # an outage or a malformed answer raises ProviderError: every caller
    # treats an exception as "validation unavailable" (F-B22-1), never as a
    # verified account.
    outcome, answer = await _precheck(
        "user.getinfo", {"user": username}, _has_mapping("user"), "missing"
    )
    if outcome == "missing":
        return {"exists": False, "registered_year": None}
    return {"exists": True, "registered_year": _extract_year(answer.body)}


async def check_profile_is_public(username: str) -> bool:
    """Return whether Last.fm permits access to *username*'s recent listening.

    A private profile is distinct from an account with no scrobbles: Last.fm
    answers ``user.getrecenttracks`` with error 17 only when recent listening
    is not public. Every other failure raises ``ProviderError`` rather than
    reading as a privacy verdict. A private verdict is never cached: the owner
    told to make the profile public must not be refused from the cache.
    """
    outcome, _ = await _precheck(
        "user.getrecenttracks",
        {"user": username, "limit": 1},
        _has_mapping("recenttracks"),
        "private",
    )
    return outcome == "ok"


@dataclass(frozen=True, slots=True)
class LastfmAnswer:
    """One Last.fm answer, read once; never carries the request's key."""

    status: int  # HTTP status; 200 for a cache hit
    body: Any  # parsed JSON, or None when the body is not JSON
    error: int | None  # the body's "error" number (digits only), else None
    retry_after: str | None  # the raw Retry-After header on a 429, else None
    from_cache: bool  # True when answered from REQUEST_CACHE
    content_type: str  # the response's content type ("" for a cache hit)


def _lastfm_request(method: str, params: dict) -> tuple[str, dict]:
    """Return the endpoint and the full params; the one site that builds them."""
    full_params = {
        **params,
        "method": method,
        "api_key": LASTFM_API_KEY,
        "format": "json",
    }
    return "https://ws.audioscrobbler.com/2.0/", full_params


def _body_error(body: Any) -> int | None:
    """Return the body's error number (digits only), else None."""
    text = str(body.get("error")) if isinstance(body, dict) else ""
    return int(text) if text.isdigit() and len(text) <= 3 else None


async def _call_lastfm(session, method: str, params: dict) -> LastfmAnswer:
    """Answer one Last.fm call from the cache, or with one throttled request.

    Never logs and never writes the cache: each caller owns both.
    """
    url, full_params = _lastfm_request(method, params)
    cached = get_cached_response(url, full_params)
    if cached is not None:
        return LastfmAnswer(200, cached, None, None, True, "")
    async with get_lastfm_limiter():
        async with session.get(url, params=full_params) as resp:
            try:
                body = await resp.json(content_type=None)
            except (aiohttp.ContentTypeError, ValueError):
                body = None
            retry_after = (
                resp.headers.get("Retry-After") if resp.status == 429 else None
            )
            return LastfmAnswer(
                resp.status,
                body,
                _body_error(body),
                retry_after,
                False,
                resp.content_type,
            )


def _cache_answer(method: str, params: dict, data: Any) -> None:
    """Store *data* under the key ``_call_lastfm`` reads."""
    url, full_params = _lastfm_request(method, params)
    set_cached_response(url, data, full_params)


# The body's error number wins over the HTTP status. Sources: the errorcodes
# page (documentation), staff posts 121030 and 121188, and observed answers.
_OUTCOME_BY_ERROR = {
    6: "missing",  # observed: user not found
    17: "private",  # observed: recent listening not public
    8: "transient",  # documentation: operation failed
    11: "transient",  # documentation: service offline
    16: "transient",  # documentation: temporary error
    29: "rate_limited",  # documentation: rate limit exceeded
    10: "refused",  # documentation: invalid API key
    26: "refused",  # documentation: suspended API key
    33: "refused",  # staff post: the Pro gate
}


def _classify(answer: LastfmAnswer, is_payload) -> str:
    """Return the outcome of *answer*; any other error number is unexpected."""
    if answer.error is not None:
        return _OUTCOME_BY_ERROR.get(answer.error, "unexpected")
    if answer.status == 200:
        return "ok" if is_payload(answer.body) else "transient"
    if answer.status == 404:
        return "missing"
    if answer.status == 429:
        return "rate_limited"
    if answer.status == 403:
        return "unexpected"
    return "transient"


def _log_level(outcome: str) -> int:
    """Return the level every call site logs *outcome* at."""
    return logging.ERROR if outcome in ("refused", "unexpected") else logging.WARNING


def _answer_detail(answer: LastfmAnswer) -> str:
    """Name the status, error number and content type, never the body."""
    number = "none" if answer.error is None else answer.error
    return (
        f"HTTP {answer.status}, error number {number}, "
        f"content type {answer.content_type}"
    )


def _has_mapping(key: str):
    """Return a predicate: the body carries a *key* mapping."""
    return lambda body: isinstance(body, dict) and isinstance(body.get(key), dict)


async def _precheck(method: str, params: dict, is_payload, owned: str):
    """Make one precheck call, with no retry; return ``(outcome, answer)``.

    Returns for ``ok`` (cached unless it came from the cache) and for the
    verdict this precheck *owned* (``missing`` or ``private``). Anything else
    is logged and raised as ``ProviderError``: ``refused``, ``rate_limited``
    or ``unavailable``. Never sleeps on Retry-After.
    """
    async with create_optimized_session() as session:
        answer = await _call_lastfm(session, method, params)
    outcome = _classify(answer, is_payload)
    if outcome in ("missing", "private") and outcome != owned:
        outcome = "unexpected"
    if outcome == "ok" and not answer.from_cache:
        _cache_answer(method, params, answer.body)
    if outcome in ("ok", owned):
        return outcome, answer
    logging.log(
        _log_level(outcome), f"Last.fm {method}: {_answer_detail(answer)}, {outcome}"
    )
    kind = outcome if outcome in ("refused", "rate_limited") else "unavailable"
    raise ProviderError("lastfm", kind)


def _is_well_formed_page(data: Any) -> bool:
    """Return True if *data* has the shape the fetch pipeline reads.

    That is a ``recenttracks`` mapping carrying ``@attr.totalPages`` that
    parses as an integer. It guards REQUEST_CACHE: a page that fails this
    (an error payload Last.fm serves as a 200, or a page with no ``@attr``)
    must not be cached, or every retry within REQUEST_CACHE_TIMEOUT would be
    answered with the same bad page and never reach the network.
    """
    if not isinstance(data, dict):
        return False
    recenttracks = data.get("recenttracks")
    if not isinstance(recenttracks, dict):
        return False
    attr = recenttracks.get("@attr")
    if not isinstance(attr, dict):
        return False
    try:
        int(attr["totalPages"])
    except (KeyError, TypeError, ValueError):
        return False
    # ``track`` is a list; a lone object is normalised to one by
    # ``_normalise_track_list`` before this predicate runs. A page that
    # carries any other shape is refused (and retried).
    return isinstance(recenttracks.get("track", []), list)


def _normalise_track_list(data: Any) -> None:
    """Turn a lone ``recenttracks.track`` object into a one-item list, in place.

    Last.fm serves a single-item collection as a bare object in some JSON
    responses; both aggregators iterate ``track`` as a list (F-B23-30).
    Anything else is left for ``_is_well_formed_page`` to refuse.
    """
    if not isinstance(data, dict):
        return
    recenttracks = data.get("recenttracks")
    if isinstance(recenttracks, dict) and isinstance(recenttracks.get("track"), dict):
        recenttracks["track"] = [recenttracks["track"]]


def _page_defect(data: Any) -> str:
    """Name the class of defect in a malformed page, never its body."""
    if not isinstance(data, dict):
        return f"body is {type(data).__name__}, not an object"
    if "error" in data:
        return "error payload"
    recenttracks = data.get("recenttracks")
    if isinstance(recenttracks, dict) and "track" in recenttracks:
        if not isinstance(recenttracks["track"], list):
            return "recenttracks.track is not a list"
    return "missing recenttracks.@attr.totalPages"


def _log_page_answer(page, answer: LastfmAnswer, outcome: str, wait=None) -> None:
    """Log a page that did not arrive: status, number and type, never the body."""
    detail = _answer_detail(answer)
    if outcome == "rate_limited":
        message = (
            f"LAST.FM RATE LIMIT on page {page} ({detail}). Retry after {wait}s. "
            "Current limiter: "
            f"{LASTFM_REQUESTS_PER_SECOND} req/s, consider reducing concurrency."
        )
    elif outcome == "refused":
        message = f"Last.fm refused page {page}: {detail}"
    elif outcome == "unexpected":
        message = f"Unexpected Last.fm answer on page {page}: {detail}"
    elif answer.status != 200:
        message = f"Unexpected Last.fm status {answer.status} on page {page}: {detail}"
    elif answer.body is None:
        message = f"Invalid JSON from Last.fm page {page}: {detail}"
    else:
        message = f"Malformed Last.fm page {page}: {_page_defect(answer.body)}"
    logging.log(_log_level(outcome), message)


def _page_one_failure(kind: str):
    """Fail page 1 as rate limited; decline ``unavailable`` (the caller's error)."""
    return ProviderError("lastfm", "rate_limited") if kind == "rate_limited" else None


async def fetch_recent_tracks_page_async(
    session, username, from_ts, to_ts, page, retries=3, semaphore=None
):
    """Fetch a single page of Last.fm scrobbles with retry and rate limiting.

    Returns parsed JSON on success or None after all retries are exhausted.
    A body that is not a well-formed page (see ``_is_well_formed_page``) is
    treated like a non-200 response: retried, and None if it stays bad. Only
    a well-formed page is cached.
    Raises ``UserNotFoundError`` if the user is not found (HTTP 404),
    ``PrivateProfileError`` if the profile is private (error 17, in the body
    of any status) and ``ProviderError("lastfm", "refused")`` for errors 10,
    26 and 33; none is retried. A rate limit (HTTP 429 or error 29) is
    retried after Retry-After; on page 1 it ends as
    ``ProviderError("lastfm", "rate_limited")`` once the retries run out.
    """
    method = "user.getrecenttracks"
    params = {
        "user": username,
        "from": from_ts,
        "to": to_ts,
        "limit": 200,
        "page": page,
    }

    async def fetch_once():
        logging.debug(f"Requesting Last.fm page {page}")
        answer = await _call_lastfm(session, method, params)
        _normalise_track_list(answer.body)
        outcome = _classify(answer, _is_well_formed_page)
        if outcome == "ok":
            # Only a well-formed page is cached, so a bad 200 is not
            # replayed to every retry for an hour.
            if not answer.from_cache:
                _cache_answer(method, params, answer.body)
            return answer.body, None
        if outcome == "private":
            logging.error("Profile went private on Last.fm during a job")
            raise PrivateProfileError()
        if outcome == "missing" and answer.status == 404:
            logging.error("User not found on Last.fm during a job")
            raise UserNotFoundError()
        wait = (
            parse_retry_after(answer.retry_after) if outcome == "rate_limited" else None
        )
        _log_page_answer(page, answer, outcome, wait)
        if outcome == "refused":
            raise ProviderError("lastfm", "refused")
        return None, wait

    return await retry_with_semaphore(
        fetch_once,
        retries=retries,
        semaphore=semaphore,
        is_done=lambda t: t[0] is not None,
        get_retry_after=lambda t: t[1],
        extract_result=lambda t: t[0],
        default=None,
        backoff=lambda a: min(0.25 * (a + 1), 1.0),
        reraise=(UserNotFoundError, PrivateProfileError, ProviderError),
        error_label=f"lastfm.page {page}",
        failure=_page_one_failure if page == 1 else None,
    )


async def fetch_all_recent_tracks_async(username, from_ts, to_ts, progress_cb=None):
    """Fetch all Last.fm scrobble pages. Returns (pages, metadata) tuple.

    Args:
        progress_cb: Optional callback invoked as
            ``progress_cb(pages_done, total_pages, pages_received)`` after
            each page fetch.
    """
    fetch_start_time = time.time()
    async with create_optimized_session() as session:
        first = await fetch_recent_tracks_page_async(
            session, username, from_ts, to_ts, 1
        )
        if not _is_well_formed_page(first):
            logging.error("Failed to fetch initial page from Last.fm")
            error_meta: dict[str, Any] = {
                "status": "error",
                "reason": "lastfm_unavailable",
            }
            return [], error_meta

        total_pages = int(first["recenttracks"]["@attr"]["totalPages"])
        logging.info(f"Last.fm: Fetching {total_pages} pages of scrobbles")
        all_pages = [first]

        if progress_cb is not None:
            progress_cb(1, total_pages, len(all_pages))

        if total_pages > 1:
            # One fan-out for every caller, with or without a progress
            # callback. The semaphore (MAX_CONCURRENT_LASTFM) caps in-flight
            # requests and the rate limiter caps throughput; all remaining
            # pages are submitted at once rather than in sequential batches,
            # to avoid idle gaps.
            semaphore = asyncio.Semaphore(MAX_CONCURRENT_LASTFM)
            tasks = [
                asyncio.ensure_future(
                    fetch_recent_tracks_page_async(
                        session,
                        username,
                        from_ts,
                        to_ts,
                        p,
                        semaphore=semaphore,
                    )
                )
                for p in range(2, total_pages + 1)
            ]
            completed = 1  # page 1 already done
            try:
                for fut in asyncio.as_completed(tasks):
                    result = await fut
                    completed += 1
                    if result is not None:
                        all_pages.append(result)
                    if progress_cb is not None:
                        progress_cb(completed, total_pages, len(all_pages))
            finally:
                # An exception (the mid-job 404) must not leave sibling
                # fetches pending on a session that is about to close.
                await cancel_and_drain(tasks)

        fetch_elapsed = time.time() - fetch_start_time
        logging.info(
            f"⏱️  Time elapsed (fetching {total_pages} Last.fm pages): {fetch_elapsed:.1f}s"
        )

        pages_expected = total_pages
        pages_received = len(all_pages)
        metadata: dict[str, Any] = {
            "status": "ok",
            "pages_expected": pages_expected,
            "pages_received": pages_received,
        }
        if pages_received < pages_expected:
            metadata["status"] = "partial"
            metadata["pages_dropped"] = pages_expected - pages_received

        logging.info(f"Last.fm: Fetched {pages_received}/{pages_expected} pages")
        return all_pages, metadata


@dataclass(frozen=True, slots=True)
class FetchSummary:
    """How complete a fetch was: the pages Last.fm reported and the pages read."""

    pages_expected: int
    pages_received: int

    @property
    def pages_dropped(self) -> int:
        """Return how many pages never arrived."""
        return max(0, self.pages_expected - self.pages_received)

    @property
    def partial(self) -> bool:
        """Return whether any page was lost."""
        return self.pages_received < self.pages_expected

    @property
    def data_loss_pct(self) -> int:
        """Return the share of pages lost, as a whole percent (0 when none expected)."""
        if self.pages_expected == 0:
            return 0
        return round((self.pages_dropped / self.pages_expected) * 100)


@dataclass(frozen=True, slots=True)
class ScrobbleFetch:
    """The scrobbles of one user in one window, with how complete they are.

    ``dropped_undated`` counts entries with no date (the now-playing entry);
    ``dropped_malformed`` counts entries that could not be read. Neither is
    ever logged by content.
    """

    plays: tuple[Play, ...]
    summary: FetchSummary
    dropped_undated: int
    dropped_malformed: int


def _page_number(page: Any) -> int:
    """Return the page's own number, or 0 when it carries none.

    Pages are sorted by this so the plays leave in page order, not in the order
    the network happened to answer; a stable sort leaves unnumbered pages as
    received.
    """
    try:
        return int(page["recenttracks"]["@attr"]["page"])
    except (KeyError, TypeError, ValueError):
        return 0


def _name_of(entry: dict, key: str) -> str:
    """Return the ``#text`` of an entry's artist or album object, or ``""``."""
    value = entry.get(key)
    text = value.get("#text") if isinstance(value, dict) else None
    return text if isinstance(text, str) else ""


def _plays_from_pages(pages: list) -> tuple[list[Play], int, int]:
    """Turn well-formed Last.fm pages into plays; count the entries that cannot be.

    Returns ``(plays, dropped_undated, dropped_malformed)``. The date comes from
    ``date.uts`` decoded as UTC, never from ``date["#text"]``, which is
    locale-dependent. Nothing but the timestamp and the three names is kept:
    no mbid, image, url or username ever leaves this function.
    """
    plays: list[Play] = []
    undated = 0
    malformed = 0
    for page in sorted(pages, key=_page_number):
        for entry in page.get("recenttracks", {}).get("track", []):
            if not isinstance(entry, dict):
                malformed += 1
                continue
            date_field = entry.get("date")
            uts = date_field.get("uts") if isinstance(date_field, dict) else None
            if not uts:
                undated += 1
                continue
            try:
                played_at = datetime.fromtimestamp(int(uts), tz=UTC)
            except (TypeError, ValueError, OverflowError, OSError):
                malformed += 1
                continue
            name = entry.get("name")
            plays.append(
                Play(
                    played_at=played_at,
                    artist=_name_of(entry, "artist"),
                    album=_name_of(entry, "album"),
                    track=name if isinstance(name, str) else "",
                )
            )
    return plays, undated, malformed


async def fetch_scrobbles(username, window: Window, progress_cb=None) -> ScrobbleFetch:
    """Return the scrobbles of *username* inside *window* as normalized plays.

    Pagination, retries, the page cache and every Last.fm quirk stay behind this
    function; raw pages never leave it. ``progress_cb(pages_done, pages_expected,
    pages_received)`` is passed to the page fan-out untouched.

    Raises the typed failures the page layer raises (``UserNotFoundError``,
    ``PrivateProfileError``, ``ProviderError`` refused or rate limited) and,
    when page 1 never answered,
    ``ProviderError("lastfm", "unavailable")``. A total failure is an exception,
    never a status value. Partial data is a value, not an exception: see
    ``ScrobbleFetch.summary``. No message names the user or any page content.
    """
    pages, meta = await fetch_all_recent_tracks_async(
        username, window.start_ts(), window.end_ts(), progress_cb=progress_cb
    )
    if meta.get("status") == "error":
        raise ProviderError("lastfm", "unavailable")
    plays, undated, malformed = _plays_from_pages(pages)
    if malformed:
        logging.warning(
            f"Last.fm: {malformed} entries could not be read and were skipped"
        )
    summary = FetchSummary(
        pages_expected=meta.get("pages_expected", 0),
        pages_received=meta.get("pages_received", len(pages)),
    )
    return ScrobbleFetch(tuple(plays), summary, undated, malformed)
