# S1 One Last.fm Call Path Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every Last.fm request goes through one private call function in `scrobblescope/lastfm.py`. That function takes the shared throttle, and each answer is classified once by the code table below. A refused key (errors 10, 26, 33) then reads as a refusal, not an outage. Throttling (HTTP 429, error 29) reads as rate limiting. Every route refuses every precheck verdict except `PUBLIC`. Closes #293 and #294.

**Out of scope:**
- Ending a job on later-page throttling instead of `partial`. That needs the owner's ruling.
- Any change to the rate design: the defaults stay 10/s and 10 concurrent (D8).
- Templates and static JS: the browser already reads `message` and `retryable`, and shows a 5xx validation answer's `message`.
- README's wider rewrite and every diagram, including the precheck branches of `docs/architecture/heatmap-sequence.md` and `docs/architecture/top-albums-sequence.md`. These belong to S2, whose card lists "the S1 call path: the precheck takes the limiter, and the refused outcome".
- The F-SWE-7 `utils.py` split, which is parked until after S1 (D7).

**Architecture:**
- Last.fm's dialect stays in `lastfm.py` (global-rules Rules 3 and 4). One private function, `_call_lastfm`, does the following for each request:
  - builds the endpoint and base params;
  - reads the cache;
  - acquires `get_lastfm_limiter()` for each outbound request;
  - reads the body leniently;
  - hands back a small frozen record.
- One private classifier turns that record into an outcome name from the code table.
- `_call_lastfm` only reads the cache. One private builder, `_lastfm_request`, makes the endpoint and full params for both `_call_lastfm` and `_cache_answer`, the one cache writer, so the key cannot drift.
- The three public functions keep their signatures. Each maps the outcome per the outcome-by-call-site table and keeps its own cache-set rule through `_cache_answer`.
- Two pieces are reused, not built:
  - `retry_with_semaphore`'s `failure=` factory separates throttling from an outage;
  - `cancel_and_drain` stops sibling pages.
- The precheck gains one verdict, `REFUSED`. Each of the three routes names `PUBLIC`, `MISSING`, `PRIVATE` and `REFUSED`, and answers everything else (`UNAVAILABLE` and any verdict added later) with the retryable 503, which fails closed.

**Tech Stack:** Python 3.13, aiohttp, Flask, pytest with pytest-asyncio.

## Global Constraints

- The work order is `docs/superpowers/specs/2026-12-04-backlog-assessment-design.md`: section 4 "S1 One Last.fm call path", section 2.1 and decisions D7 and D8. The card's two tables are the contract the tests pin. Nothing here reopens a settled decision.
- Bind this work: `AGENTS.md` ("Commit Rules", "Side-Task Handling", "Test Quality Rules", "Markdown Authoring Rules") and `docs/agents/global-rules.md`.
- Last.fm is RPC: one endpoint (`https://ws.audioscrobbler.com/2.0/`) with `method=`. The body's error number is authoritative over the HTTP status.
  - The errorcodes page is the baseline.
  - Error 33 (the Pro gate) is not on that page; it comes from staff posts 121030 and 121188.
  - Error 6 as "user not found" and error 17 as "private" come from observed behaviour.
  - Each code comment in the table names its source: documentation, staff post or observed.
- Logs carry the HTTP status and the provider error number. They never carry the API key, the username or body text.
- The precheck never sleeps on `Retry-After`. Its budget, `LASTFM_PRECHECK_TIMEOUT_SECONDS`, is 5 s; the helper's cap, `MAX_RETRY_AFTER_SECONDS`, is 30 s.
- Tests:
  - "Tests assert intended behaviour; a false green is worse than a true red."
  - One test per behaviour. A fix extends an existing test with a parametrize case before it adds a new test.
  - Every new or rewritten test has a GIVEN / WHEN / THEN docstring.
  - Every new or changed test is shown red against BASE, then green, except the characterization rows each task names as green at BASE. Those are shown to bite by the task's "Prove it bites" step instead.
  - No test only pins wording or a constant, and none is mock-call-only.
  - Inputs that could be swapped are not equal. For example, the refused and the rate-limited rows use different error numbers and different HTTP statuses.
- Bookkeeping:
  - Code-mode tasks never touch the shared files (workspace `constraints.md`, "Shared files").
  - Each landing commit carries a dated, untagged PLAYBOOK Section 4 side-task entry directly after `<!-- DOCSYNC:CURRENT-BATCH-END -->`, then runs `doc_state_sync.py --fix --test-count N`, with paths staged by name.
  - No attribution trailer.
- Docs gate traps:
  - DOC001: every cited path is tracked.
  - DOC010: AGENTS.md rules are cited by their current heading.
  - README's `Last updated:` line is bumped when README changes. `config/docsync.toml` asks for no such line in DEPLOY or `.env.example`, and they have none.
  - ASCII only.
- Expected advisories, not defects: `ERROR WT012` and `WARNING WT010` (pre-commit); the root `BATCH23_DEFINITION.md` warning and `WARNING DOC024` (docsync); and the three frontend-gate lines that the Gates block lists as `expected`.

## Frozen decisions

1. **The code table** (card, unchanged). It is applied to the body's error number first, then to the HTTP status:

   | Codes | Outcome |
   |---|---|
   | none, with the expected payload | `ok` |
   | 6 (observed), HTTP 404 | `missing` |
   | 17 (observed) | `private` |
   | 8, 11, 16 (documentation), HTTP 5xx, transport error, timeout, unreadable body | `transient` |
   | 29 (documentation), HTTP 429 | `rate_limited` |
   | 10, 26 (documentation), 33 (staff post) | `refused` |
   | 2, 3, 5, 7, 13, 27 (documentation) and any other number | `unexpected`: logged at ERROR with the HTTP status and the number, then handled as `transient` |

   A 403 or a 200 with no number takes the status row: a 403 with no number is `unexpected`, as today, where it is retried and then dropped. A body number wins over the status: a 403 carrying 33 is `refused`, and a 503 or a 403 carrying 29 is `rate_limited`.

   Log levels, the same at every call site: an `unexpected` number is logged at ERROR with the HTTP status and the number. A body with no number that is not the expected payload (not JSON, or a 200 without the success mapping), on any status but 403, is `transient` and is logged at WARNING. `refused` logs at ERROR; `rate_limited` and `transient` log at WARNING. A `missing` or `private` outcome at a call site that does not own it counts as `unexpected`: ERROR.

2. **`_call_lastfm`, the frozen interface** (private, in `scrobblescope/lastfm.py`):

   ```python
   @dataclass(frozen=True, slots=True)
   class LastfmAnswer:
       status: int              # HTTP status; 200 for a cache hit
       body: Any                # parsed JSON, or None when the body is not JSON
       error: int | None        # the body's "error" number (digits only), else None
       retry_after: str | None  # the raw Retry-After header on a 429, else None
       from_cache: bool         # True when answered from REQUEST_CACHE
       content_type: str        # the response's content type ("" for a cache hit)

   def _lastfm_request(method: str, params: dict) -> tuple[str, dict]: ...
   async def _call_lastfm(session, method: str, params: dict) -> LastfmAnswer: ...
   def _cache_answer(method: str, params: dict, data: Any) -> None: ...
   ```

   - `_lastfm_request` is the one site that builds the endpoint and the full params: it adds `method`, `api_key` and `format=json` to `params` and returns `(url, full_params)`. The cache key stays exactly as today, so no cache entry is orphaned.
   - `_call_lastfm` and `_cache_answer` both call `_lastfm_request`. `_cache_answer` calls `set_cached_response(url, data, full_params)`, so the key it writes is the key `_call_lastfm` reads.
   - It reads `Retry-After` only when the status is 429, as BASE does. A body 29 has no header, so its `retry_after` is None.
   - It answers from `get_cached_response` before taking the limiter. Cache hits do not take the limiter.
   - Each outbound request is made inside `async with get_lastfm_limiter():`.
   - It reads the body once as `await resp.json(content_type=None)`, whatever the status. It catches only `aiohttp.ContentTypeError` and `ValueError` (which covers `JSONDecodeError` and `UnicodeDecodeError`) and turns them into `body=None`. Any other exception propagates. That keeps F-MAS-4, where the retry helper logs the exception's own class.
   - It never logs and never writes the cache. Each caller keeps its own rule and writes through `_cache_answer`: only a success is stored, and never when `answer.from_cache` (re-setting a hit would renew its TTL). The page stores the normalised page.
   - It takes a `session`. The prechecks open theirs with `create_optimized_session()`, as today.
   - KISS: the record carries no byte size. See decision 7.

3. **Precheck mapping** (`check_user_exists`, `check_profile_is_public`). There is one attempt and no retry, so the precheck never sleeps on `Retry-After`.
   - `ok`:
     - `check_user_exists` requires a `user` mapping. It returns `{"exists": True, "registered_year": ...}`, where the year is None when unreported, as today.
     - `check_profile_is_public` requires a `recenttracks` mapping and returns True.
     - Each caches as today.
   - `missing`, for `check_user_exists` only (6 in the body, or HTTP 404): returns `{"exists": False, "registered_year": None}`.
   - `private`, for `check_profile_is_public` only (17 in the body of any status): returns False and is never cached.
   - `refused`: raises `ProviderError("lastfm", "refused")`.
   - `rate_limited`: raises `ProviderError("lastfm", "rate_limited")`.
   - Everything else raises `ProviderError("lastfm", "unavailable")`. That covers `transient` (including a 200 without the success payload) and `unexpected`, which includes a code the other precheck owns (6 on the privacy lookup, 17 on the existence lookup). Transport errors and timeouts propagate unchanged, as today.
   - Before raising, `lastfm.py` logs one line naming the method, the HTTP status, the error number (or `none`) and the outcome, at the level decision 1 gives.

     This line lives in `lastfm.py` because `precheck.py`'s `log_failure` logs only the exception class.

4. **Page mapping** (`fetch_recent_tracks_page_async`; same signature). `fetch_once` maps the record to today's tuple.
   - `ok`: a well-formed page, after `_normalise_track_list`, is stored through `_cache_answer` unless it came from the cache.
   - `missing` stays as today:
     - HTTP 404 raises `UserNotFoundError`;
     - 6 in a 200 body is a malformed page, so `(None, None)`.
   - `private` raises `PrivateProfileError`.
   - `rate_limited` returns `(None, parse_retry_after(answer.retry_after))`. A body 29 has no header, so it gets the helper's default of 1 s, and `retry_with_semaphore` classifies the attempt as rate limited.
   - `refused` raises `ProviderError("lastfm", "refused")`. `ProviderError` joins `reraise=`, so it is not retried.
   - `transient` and `unexpected` return `(None, None)`.
   - The status-specific lines stay, minus the byte count, at decision 1's levels: an unexpected number (for example 2 in a 200) logs at ERROR with the status and the number; a bad body with no number ("Malformed") logs at WARNING.
   - Page 1 is chosen inside the function by `page == 1`, because the signature is frozen.
     - Page 1 passes `failure=_page_one_failure`. It returns `ProviderError("lastfm", "rate_limited")` for `"rate_limited"` and `None` for `"unavailable"`, which declines, so `fetch_all_recent_tracks_async` still answers `lastfm_unavailable`.
     - Later pages pass no `failure` and stay `partial` on exhaustion.
     - With `failure` given, an exception that is not in `PROVIDER_FAILURES` propagates at once as ours (the helper's documented contract). So a raw non-provider exception on page 1 (for example an `OSError` outside aiohttp's wrappers), which BASE retried, now ends the job `internal_error`. Later pages keep BASE's behaviour.
   - A later-page `refused` leaves `asyncio.as_completed`. The existing `finally: await cancel_and_drain(tasks)` cancels the siblings, and the job's classifier publishes `lastfm_refused`.

5. **`errors.py`**
   - A new `ERROR_CODES` entry: `"lastfm_refused": {"source": "lastfm", "retryable": False, "message": "ScrobbleScope's access to Last.fm is being refused on the site's side. This is not a problem with your Last.fm account."}`.
     - The owner accepted this wording as drafted. It has no "try again", blames no listener and is ASCII.
     - This entry is the message's single source: the routes read `ERROR_CODES["lastfm_refused"]["message"]`.
   - The `ProviderError` docstring names the three kinds: `unavailable`, `rate_limited` and `refused`. `refused` is used by Last.fm only, for errors 10, 26 and 33.

6. **Precheck verdict and routes**
   - `Verdict.REFUSED = "refused"`.
   - `check_lastfm_user` catches `ProviderError` whose `kind == "refused"` from either lookup, ahead of its broad `except`, and returns `UserCheck(Verdict.REFUSED)`. Privacy is not asked after a refused existence lookup. Any other `ProviderError` still falls to `UNAVAILABLE`.
   - `precheck.REFUSED_MESSAGE` is `ERROR_CODES["lastfm_refused"]["message"]`. `precheck.py` imports it from the leaf module `errors.py`.
   - Each route has explicit branches for `PUBLIC` (success), `MISSING`, `PRIVATE` and `REFUSED`. One final branch answers the retryable 503 for `UNAVAILABLE` and any verdict added later, which fails closed, so a new verdict never reaches "valid", "private" or an admitted job. The `REFUSED` answers:
     - `/validate_user` (`routes/api.py`): HTTP 503, `{"valid": False, "message": REFUSED_MESSAGE}`.
     - The album form (`routes/album_flow.py`): `_refuse(REFUSED_MESSAGE, status=503)`. The `_refuse` docstring then names both 503 cases: the outage is retryable and the refusal is not.
     - The heatmap start (`routes/heatmap_flow.py`): HTTP 503, `{"error": True, "error_code": "lastfm_refused", "message": REFUSED_MESSAGE, "retryable": False}`.
     - No refusal starts a job or reserves a slot.

7. **One simplification against today's logs.**
   - Today the page fetch reads the body twice on its failure paths: `resp.text(errors="replace")` for a byte count, and `json()` for the payload.
   - One lenient JSON read replaces both. The log lines keep the status, the content type and the error number, and lose the byte count, which nothing reads.
   - The tests that assert `"bytes"`, or that decode with `errors="replace"`, are rewritten to assert the fact that still matters:
     - the line names the status and content type and no body text;
     - an undecodable body is retried, not fatal.

8. **The limiter docstring** (`utils.py`, docstring only).
   - `get_lastfm_limiter` says:
     - the default 10/s is an instantaneous cap from measured tuning (CHANGELOG_2026-01-04, AUDIT_2026-02-11);
     - the ToS figure is a five-minute average;
     - nothing enforces that average.
   - It does not claim the cap sits under the average: sustained, 10/s is 3,000 requests in five minutes against 1,500.
   - Observed: `_LASTFM_LIMITERS` is a `WeakKeyDictionary` keyed by loop. Each precheck's fresh loop (`run_async_in_thread`) adds no lasting entry, and the cross-thread `_LASTFM_THROTTLE` is what the prechecks now share with the jobs.

## Delivery sequence

- [ ] Commit this plan as the branch's first commit, `fix/s1-lastfm-call-path` (controller).
- [ ] Task 1, Wave 1: the frozen interfaces (`lastfm_refused`, `Verdict.REFUSED`).
- [ ] Task 3, Wave 2, landed first: the routes map every verdict, and the docs state the Pro requirement.
- [ ] Task 2, Wave 2, landed second: one call path in `lastfm.py`.
- [ ] Acceptance (a), on the pull request's CI: `quality-gate` succeeds at the final head.
- [ ] Acceptance (b), owner-gated, after deploy: with the real key (Pro active) on the live app, validate one username, then run one album job to the results page. Record both in the PLAYBOOK entry of the next landing commit, or in the PR.

## Task 1: Frozen interfaces: the refused code and verdict

**Wave:** 1
**Touches:** `scrobblescope/errors.py`, `scrobblescope/routes/precheck.py`, `tests/test_precheck.py`
**After:** the plan commit
**Mode:** serial

Behaviour: decisions 5 and 6, minus the routes. After this task, a lookup that raises `ProviderError("lastfm", "refused")` makes the precheck answer `REFUSED`. Nothing produces that exception yet, so live behaviour is unchanged.

- [ ] **Read and confirm.** Read `errors.py`, `routes/precheck.py` and `tests/test_precheck.py`. Grep that no other module defines a `refused` kind.
- [ ] **RED.** Extend `tests/test_precheck.py` with one parametrized test: "a provider failure on either lookup gives the verdict its kind names". Each case's GIVEN / WHEN / THEN names its row. Run it red against BASE: `Verdict` has no `REFUSED`. The cases:
  - refused on existence gives `REFUSED`, and privacy is not asked;
  - refused on privacy gives `REFUSED`;
  - rate limited on existence gives `UNAVAILABLE`;
  - rate limited on privacy gives `UNAVAILABLE`.

  Form, for example:

  ```python
  @pytest.mark.parametrize(
      "lookup, kind, expected",
      [
          ("_check_user_exists", "refused", Verdict.REFUSED),
          ("_check_profile_is_public", "refused", Verdict.REFUSED),
          ("_check_user_exists", "rate_limited", Verdict.UNAVAILABLE),
          ("_check_profile_is_public", "rate_limited", Verdict.UNAVAILABLE),
      ],
  )
  def test_a_provider_failure_gives_the_verdict_its_kind_names(lookup, kind, expected): ...
  ```

- [ ] **RED, the code.** Add a second, small parametrized test to `tests/test_precheck.py`: "a refused provider failure is classified as lastfm_refused", over `classify_exception_to_error_code(exc) == expected`. The cases:
  - `ProviderError("lastfm", "refused")` gives `lastfm_refused`: red at BASE, since there is no `ERROR_CODES` entry and the classifier answers None;
  - `ProviderError("lastfm", "unavailable")` gives `lastfm_unavailable`: green at BASE, since that code already exists.

  The `ERROR_CODES` entry gets no mutation in "Prove it bites": deleting it makes the refused row red. `tests/services/test_orchestrator_helpers.py` is not touched: it belongs to the peer controller's open test PRs (controller ruling, R8).
- [ ] **GREEN.** Add the `ERROR_CODES` entry and the `ProviderError` docstring (decision 5). Add `Verdict.REFUSED`, `REFUSED_MESSAGE` and the narrow `except` ahead of the broad one (decision 6). Update the module docstring's verdict sentence.
- [ ] **Prove it bites.** Make two temporary changes and see the named cases fail, then undo them:
  - move the refused `except` after the broad one: the refused rows answer `UNAVAILABLE`;
  - drop the `kind` check: the rate-limited rows answer `REFUSED`.
- [ ] **Gates and commit.** Run the gates from the Dispatch section, with the side-task entry and measured count. Commit `feat(precheck): Add the refused Last.fm verdict and its error code`. The body says why: S1's two parallel tasks build on this frozen code and verdict.

**Acceptance:**
- the new table is green and was shown red;
- the classification test is green, its refused row shown red: `ProviderError("lastfm", "refused")` gives `lastfm_refused` and `ProviderError("lastfm", "unavailable")` gives `lastfm_unavailable`;
- no route file changed.

## Task 2: One Last.fm call path

**Wave:** 2
**Touches:** `scrobblescope/lastfm.py`, `scrobblescope/utils.py` (the `get_lastfm_limiter` docstring only), `tests/services/test_lastfm_service.py`, `tests/test_lastfm_job_results.py`
**After:** Task 1
**Mode:** code

Behaviour: decisions 1 to 4, 7 and 8.

- [ ] **Read and confirm.**
  - Read `lastfm.py`, the `utils.py` retry, limiter and cache helpers, and the two test files.
  - Run `git grep -l "from scrobblescope.lastfm\|import scrobblescope.lastfm\|from tests.helpers" tests/` and run every file it lists.
- [ ] **RED, the service matrix** (`tests/services/test_lastfm_service.py`). Write one parametrized test per call site, by answer.
  - Precheck rows, for each of `check_user_exists` and `check_profile_is_public`:
    - 33 in a 403 is refused;
    - 33 in a 200 body is refused;
    - 10 in a 403 is refused;
    - 29 in a 200 body is rate limited;
    - 29 in a 503 and 29 in a 403 are rate limited (the body number wins over the status);
    - the other precheck's code is unavailable, logged at ERROR: 6 on the privacy lookup, 17 on the existence lookup;
    - HTTP 429 with no body number is rate limited (every 429 mock sets `resp.headers = {}`);
    - 503 is unavailable;
    - 2 in a 200 body is unavailable, logged at ERROR with `HTTP 200` and `2`;
    - a 200 with no success payload is unavailable, logged at WARNING.

    Each row asserts the raised `ProviderError.kind`, and that no log line carries the username or the key placeholder.
  - Page rows:
    - 33 in a 403 and in a 200 raises refused after exactly one request;
    - 10 and 26 in a 403 raise refused;
    - 29 in a 200 is retried, and then a well-formed page is returned;
    - 503 is retried and gives `None` (characterization: green at BASE);
    - 2 in a 200 is retried, logged at ERROR with `HTTP 200` and `2`.
  - One limiter test, with `get_lastfm_limiter` patched to a counting context:
    - an uncached precheck enters it once;
    - a cache hit (precheck or page) never enters it.
  - The run fails against BASE for the right reasons: 33 and 10 are read as exists or public, a page 29 is "Malformed", and the prechecks never take the limiter. The rows marked characterization pass at BASE and must stay green.
- [ ] **Rewrite the tests the card names, and the ones the design breaks.** These are edits, not additions:
  - `test_check_user_exists_missing_registration_data`: `{}` is now unavailable. A `{"user": {}}` body keeps the "year unknown" case.
  - `test_check_profile_is_public_caches_only_a_well_formed_public_answer`: the odd 200 body now raises unavailable and is not cached.
  - `test_page_fetch_403_without_error_17_is_an_outage_not_a_private_profile`: the 10 and 26 rows move into the refused matrix. The unknown-body and not-JSON rows stay, as an outage logged with `HTTP 403`.
  - `test_check_user_exists_rejects_non_404_error_status`: now asserts `ProviderError` with kind `rate_limited` for a 429; its mock sets `resp.headers = {}`, as every 429 mock does.
  - `test_fetch_recent_tracks_page_does_not_call_other_failures_invalid_json`: use `page=2`, where no `failure` is given, so today's assertion holds. Add one page-1 case asserting that the `RuntimeError` propagates: it is ours, not an outage (decision 4).
  - `test_fetch_recent_tracks_page_reports_an_unparseable_body`, `test_fetch_recent_tracks_page_unexpected_status_logs_no_body` and `test_page_fetch_reads_an_error_body_leniently_and_retries`: rewritten per decision 7. Their mocks set `json` rather than only `text`, since the read is now `json(content_type=None)`.
  - The precheck service tests that patch `aiohttp.ClientSession.get` also patch `get_lastfm_limiter` and `get_cached_response`, so that no test rides the real throttle or the shared cache.
  - The missing-user and private cases stay as they are.
- [ ] **RED, the job results** (`tests/test_lastfm_job_results.py`, through `FakeLastfm` and `lastfm_edge`). Each test names its behaviour and uses the album pipeline, as the neighbouring tests do; both pipelines share `fetch_all_recent_tracks_async`, so there is no heatmap twin. Every case is scripted with `FakeLastfm`'s `statuses` and `pages`, except the first, which uses a small local wrapper in this file around `fake.get` (the first page-1 request answers 429, later ones delegate). `tests/helpers.py` is not changed.
  - a page-1 429 that recovers gives complete results (characterization: green at BASE);
  - a page-1 429 on every attempt ends the job as `lastfm_rate_limited` (retryable);
  - a later page that answers 429 on every attempt makes the job `partial`, with `pages_dropped == 1` (characterization: green at BASE);
  - a later page answering 33 in a 403 fails the job as `lastfm_refused` (not retryable). A two-page fake with page 2 refused; the test asserts the job failure only. Cancellation of siblings is already pinned by `test_fetch_all_cancels_sibling_fetches_when_one_page_raises`.
- [ ] **GREEN.** Build `LastfmAnswer`, `_lastfm_request`, `_call_lastfm`, `_cache_answer`, the classifier and the three mappings (decisions 1 to 4). Delete `_error_number` and the repeated endpoint literals, base params and cache reads that the call function replaces. Fix the limiter docstring (decision 8). Re-run every file from the grep above until green.
- [ ] **Prove it bites.** Make each temporary change below, see the named test fail, then undo it:
  - drop the limiter from `_call_lastfm` (the limiter test);
  - classify 33 as `unexpected` (the refused rows);
  - give page 1 no `failure` (the `lastfm_rate_limited` job test);
  - take `ProviderError` out of `reraise` (the single-request refused page rows);
  - drop the 503 retry or the later-page `partial` path (the characterization rows).
- [ ] **Pre-commit and nested gate-run, as code mode requires.** Run the gates from the Dispatch section. Write the patch and the report. The Handoff carries the side-task entry text, the closure of #294 and the commit subject `fix(lastfm): Send every Last.fm call through one throttled path`. The commit body says why: errors 33, 10 and 26 read as refusals, 29 and 429 as rate limiting, and the prechecks are throttled.

**Acceptance:**
- the matrix and job tests are green and were shown red;
- `git grep -n "ws.audioscrobbler.com" scrobblescope/` shows exactly one site, in `_lastfm_request`;
- `git grep -n "set_cached_response(" scrobblescope/lastfm.py` shows only `_cache_answer`;
- `git grep -n "get_lastfm_limiter(" scrobblescope/lastfm.py` shows only `_call_lastfm`;
- `tests/test_log_privacy.py` stays green.

## Task 3: Every route maps every verdict; the Pro requirement in the docs

**Wave:** 2
**Touches:** `scrobblescope/routes/api.py`, `scrobblescope/routes/album_flow.py`, `scrobblescope/routes/heatmap_flow.py`, `tests/test_precheck_routes.py`, `README.md`, `DEPLOY.md`, `.env.example`
**After:** Task 1
**Mode:** code

Behaviour: decision 6's route branches, plus the docs ruling. The docs are folded in here because they are too small for their own review, and this task's Touches are disjoint from Task 2's.

- [ ] **Read and confirm.** Read the three routes' verdict code and `tests/test_precheck_routes.py`.
- [ ] **RED.** In `tests/test_precheck_routes.py`:
  - Add two `ANSWERS` rows, using `ProviderError("lastfm", "refused")` as the lookup's side effect:
    - `"refused-on-existence"`, expected `"refused"`, with privacy not called;
    - `"refused-on-privacy"`, expected `"refused"`.
  - Extend `_outcome` so that `"refused"` is told apart from `"unavailable"` on each route:
    - album: a 503 whose page carries the `REFUSED_MESSAGE` text;
    - heatmap: a 503 with `error_code == "lastfm_refused"` and `retryable is False`;
    - validate: a 503 whose `message` equals `REFUSED_MESSAGE`.

    The existing "unavailable" branch must still require the unavailable text or `retryable is True`, so a refusal cannot pass as an outage.
  - Add one parametrized test, by route: "a verdict no route knows is refused retryably and starts nothing". It patches `scrobblescope.routes.precheck.check_lastfm_user` to return a `UserCheck` whose verdict is a stand-in enum member. Run it red against BASE: validate answers `valid: True`, album admits a job and heatmap answers private.
- [ ] **GREEN.** Write the explicit `PUBLIC`, `MISSING`, `PRIVATE` and `REFUSED` branches and the one final retryable-503 branch in the three routes (decision 6). Update the `_refuse` docstring and `_validate_heatmap_user`'s docstring.
- [ ] **Docs.** README, DEPLOY and `.env.example` each say, in one sentence near the key: the API key's owner needs an active Last.fm Pro subscription (since 2026-12-01), while visitors use free Last.fm accounts. Bump README's `Last updated:` line. No other README change, since that belongs to S2. The S2 card's "Add the Pro note" is satisfied here; the controller strikes it from S2's brief.
- [ ] **Prove it bites.** Make each temporary change below, see the named test fail, then undo it:
  - drop the `REFUSED` branch from the heatmap route (the refused rows answer private, or "unclassified");
  - make validate's final branch return `valid: True` (the stand-in verdict row).
- [ ] **Pre-commit and nested gate-run.** Write the patch and the report. The Handoff carries the side-task entry text, the closure of #293 and the commit subject `fix(routes): Refuse a refused key and note the Pro key in docs`. The commit body says why: a new verdict fell through to "valid", "private" or an admitted job, and the key's owner now needs Last.fm Pro (README, DEPLOY, `.env.example`).

**Acceptance:**
- all three routes refuse a refused lookup with a 503 and no "Try again" (heatmap `retryable: false`), and start no job;
- a stand-in verdict is refused retryably everywhere;
- the existing rows are unchanged and green.

## Dispatch

| Wave | Task | Mode | Touches (disjoint within the wave) |
|---|---|---|---|
| 1 | Task 1 frozen interfaces | serial | `errors.py`, `routes/precheck.py`, `tests/test_precheck.py` |
| 2 | Task 2 call path | code | `lastfm.py`, `utils.py` (docstring), `tests/services/test_lastfm_service.py`, `tests/test_lastfm_job_results.py` |
| 2 | Task 3 routes and docs | code | `routes/api.py`, `routes/album_flow.py`, `routes/heatmap_flow.py`, `tests/test_precheck_routes.py`, `README.md`, `DEPLOY.md`, `.env.example` |

- **Peak agents:** 2 implementers in Wave 2, each in its own scratch worktree at Task 1's landed commit.
- **Landing order:** Task 1, then Task 3, then Task 2.
  - Task 3 lands before Task 2 so that no commit on the branch can produce `REFUSED` while a route still falls through.
  - After Task 1 alone, nothing raises a refused `ProviderError`. After Task 3, the routes already handle `REFUSED`. Only Task 2 starts producing it.
  - Each landing commit merges nothing else and carries its own PLAYBOOK side-task entry and measured `--test-count`.
- **Gates** (by name, from the workspace `constraints.md` Gates block):
  - Each landing runs the gates whose `when:` lines cover its changed paths. Every task changes `scrobblescope/`, so each runs `suite-core`, `suite-subdirs` (it holds `tests/services`), `pre-commit`, `docsync-check` and `frontend-gate`.
  - A landing whose `doc_state_sync.py --fix --test-count N` changes the pin in `config/docsync.toml` also runs `suite-docsync`. Every task adds tests, so expect it on all three.
  - The final-head runs of `suite-core`, `suite-subdirs` and `frontend-gate` are on the head that holds all three tasks (Task 2's landing).
- **CI:** one pull request, `fix/s1-lastfm-call-path` into `main`, with body lines `Closes #293` and `Closes #294`. Per the work order (section 6a), it merges `main` first and merges one PR at a time.

## Definition of done

- The code table and the outcome-by-call-site table are pinned by the Task 1 to 3 tests. Each was shown red, then green.
- All five scoped gates pass at the final head, with only the expected advisories. `quality-gate` succeeds on the pull request.
- One endpoint literal remains, and the limiter is taken on every outbound Last.fm request.
- README, DEPLOY and `.env.example` state the Pro requirement.
- The owner runs acceptance (b) after deploy.
