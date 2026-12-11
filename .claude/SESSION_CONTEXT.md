# ScrobbleScope Session Context

Last updated: 2026-12-05

---

## 1. Current state

| Item | Value |
|------|-------|
| Branch | See PLAYBOOK Section 3 for the active worktree branch. |
| Tests | **3139 passing** across 104 tracked test modules |
| Coverage | 89% (2026-08-20 run, `pytest --cov=scrobblescope`) |
| Pre-commit | See PLAYBOOK Section 4's latest validation and deviations. |
| Batches 0-20 | **All complete.** PLAYBOOK Section 2 has the index: title, definition and log per batch. |
| Batch 23 status | **On hold** since 2026-12-04 (owner ruling); it resumes at its WP-0 close-out (before un-holding, the "Root cleanup" item of `BATCH23_DEFINITION.md` must cite `docs/DEVELOPMENT.md`, `docs/DEPLOY.md`, `.github/CONTRIBUTING.md`, `.github/CODE_OF_CONDUCT.md`, `docs/impeccable/DESIGN.md` and `docs/impeccable/PRODUCT.md`, or DOC001 fails). The work order meanwhile is `docs/superpowers/specs/2026-12-04-backlog-assessment-design.md` (PLAYBOOK Section 3: S0 #303, S4a #304, S1 #307 and S6 #296-#302/#305 merged; S2 on `docs/s2-readme-diagrams`, PR follows; S3, S5, S7 and S8 remain, with S5b opening as Batch 24 later). PR #245 ships the WP-0 foundation and every fix from the three reviews; job persistence, the Last.fm scrobble seams, the album request module, metadata encoding, statistics and the tooling package moved to the follow-up PR (owner ruling 2026-09-29). Before WP-1, a tranche of side-task PRs runs (PLAYBOOK Section 3; design in `docs/superpowers/specs/2026-10-20-pre-batch23-tranche-design.md`). Definition: `BATCH23_DEFINITION.md` (repository root). Opened 2026-09-21 on `feat/batch23-wp0-hygiene`: Spotify listeners import their Extended Streaming History export. Definition amended 2026-10-20 for the include-unmatched control (WP-3, WP-5, WP-6). |
| Batch 22 status | **Complete**. All 6 WPs done. Definition: docs/history/definitions/BATCH22_DEFINITION.md. Opened 2026-09-13 on `feat/batch22-enrichment` and closed 2026-09-20: album enrichment moved behind a provider contract, Deezer answers when Spotify cannot, and MusicBrainz corrects a reissue year to the original while the results page is open. Batch 21 is complete; its definition is at `docs/history/definitions/BATCH21_DEFINITION.md`, and the frontend and accessibility audit it chartered runs at Batch 23's close-out. Adobe Fonts kit `rwy8ghw` remains active. |
| Known open risk | `RotatingFileHandler` throws `PermissionError: [WinError 32]` on Windows when multiple Flask processes hold the log file open (Werkzeug debug reloader). Cosmetic -- Flask continues to serve. Linux/Fly.io unaffected. |

**Key runtime facts:**
- `MAX_ACTIVE_JOBS` (default 5 since 2026-07-31; was 10) caps concurrent
  background jobs via `worker.py`.
- `MAX_RETRY_AFTER_SECONDS` (`config.py`, default 30) caps the `Retry-After` sleep in
  `retry_with_semaphore`; a longer value is a failed attempt, not a wait.
- `LASTFM_PRECHECK_TIMEOUT_SECONDS` (`config.py`, default 5) bounds each Last.fm pre-check
  lookup (exists, public) through `run_async_in_thread(coro, timeout=)`; a timeout is an
  outage, so the route refuses retryably. It must be positive and finite;
  startup refuses any other value (`config._positive_seconds`).
- `_GlobalThrottle` in `utils.py` caps aggregate API throughput across all threads.
- `_cache_lock` in `utils.py` guards `REQUEST_CACHE` thread safety.
- `_MAX_ALBUM_CAP = 500` in `orchestrator/__init__.py` limits Spotify fetch across all sort modes.
- Cold-start validated 2026-02-19 (both app + DB auto-wake on demand).
- DB cache validated working locally 2026-03-03: `verdict=PASS`, `db_cache_lookup_hits=44`,
  elapsed ~1.05s. Requires `ss-postgres` Docker container running and `DATABASE_URL` in `.env`.
- Heatmap fetch speed is rate-limit bound; measurement and rationale live in
  docs/agents/FINDINGS.md F-B18-11 (single source).

---

## 2. Execution status (machine-managed)

`docs/agents/PLAYBOOK.md` is the source of truth. Block below managed by `doc_state_sync.py`.

<!-- DOCSYNC:STATUS-START -->
- Source of truth: PLAYBOOK Section 3 and Section 4.
- Current batch: none (between batches).
- Last completed batch in PLAYBOOK Section 3: unknown.
- Current-batch entries in active log block: 0.
- Completed work packages in current-batch entries: n/a (no active batch).
- Next expected work package: n/a (next batch not defined).
- Latest validated test count: **3139 passed**.
- Newest current-batch entry: none.
<!-- DOCSYNC:STATUS-END -->

---

## 3. Project structure

```
app.py                      # create_app() factory and startup checks
scrobblescope/
  config.py                 # env var reads, API keys, concurrency constants
  errors.py                 # typed exceptions (UserNotFoundError, PrivateProfileError, ProviderError, SpotifyUnavailableError), provider_failure, ERROR_CODES, classify_exception_to_error_code (by type)
  domain.py                 # normalize_name, format_album_key, normalize_track_name, matches_release_criteria, release_window
  plays.py                  # Play (the record both sources emit), Window, aggregate_albums, aggregate_daily_counts, zero_fill_daily_counts, aggregate_weekly_artist_counts, AlbumSelection, select_albums
  api_logging.py            # provider-call trace hook, host-to-provider map, per-session tally and summary, RedactingFormatter (api_key)
  utils.py                  # rate limiters, session pooling, request caching, log_failure (one failure-logging shape), cancel_and_drain (end a run's orphaned tasks)
  jobs.py                   # job lifecycle interface (create, advance, report_phase, succeed, fail, reset, reads), JobStore seam, MemoryJobStore
  album_request.py          # AlbumRequest (the ten job parameters, defaults declared once), parse_album_request: form -> request or Refusal, registration_refusal
  worker.py                 # semaphore, acquire/release_job_slot, start_job_thread, run_coroutine_in_new_loop
  cache.py                  # the shared album cache: AlbumCache / open_album_cache own the connection, the SQL and the failure policy; get_db_connection and the original-release batch functions stay public for release_checks
  lastfm.py                 # check_user_exists, check_profile_is_public, fetch_scrobbles (pages in, plays out; pagination, retries and the page cache stay inside)
  enrichment.py             # AlbumMetadata, the one contract every enrichment provider returns, and the reader for a cache row (from_row)
  spotify.py                # fetch_spotify_access_token, search, batch details
  deezer.py                 # fallback provider when Spotify cannot match or detail an album
  musicbrainz.py            # lookup_original_release (release-group first-release-date)
  release_checks.py         # correction worker: one thread, FIFO job queue, live original-release lookups
  idle_exit.py              # idle watchdog: one thread; exits the app (SIGTERM to the gunicorn master, exit code 0) after IDLE_EXIT_MINUTES with no request and no work; off when unset
  release_status.py         # the release-check wire strings (CHECK_*, STATUS_*): the worker writes them, /api/release_checks and the Results page read them
  orchestrator/
    __init__.py              # facade + pipeline glue: process_albums, _fetch_and_process, background_task, fetch_top_albums_async, finish_album_job (the one publish step)
    _search.py               # Spotify parallel-search phase
    _details.py              # Spotify batch-detail phase
    _cache.py                # job stats and log lines for the cache lookup and persist steps (scrobblescope/cache.py does the work)
    _deezer_fallback.py      # Deezer pass over what Spotify search and detail could not enrich
    _results.py              # release-filter + sort + proportion phase (_build_results)
  heatmap.py                # heatmap_task, _fetch_and_process_heatmap; publishes the KPI statistics and the weekly top-artist counts
  spotlight.py              # pure artist aggregation and stable sample selection
  listening_stats.py        # pure listening statistics (streak, best day, daily average, plays listed vs matched), each with its population stated
  unmatched.py              # stable reason codes (four, incl. provider_unavailable), category metadata, threshold shortfall copy, deterministic grouping
  routes/
    __init__.py              # facade: Blueprint bp, shared job-context helpers, error handlers
    pages.py                  # home page
    album_flow.py             # loading/results/unmatched pages + results_loading
    heatmap_flow.py           # heatmap page + heatmap_loading/heatmap_data
    api.py                    # validate_user (via precheck), csrf-token, progress, unmatched JSON, release_checks JSON, artist_spotlight
    precheck.py               # check_lastfm_user: one exists/private/outage answer, each lookup timed out; shared by the album, heatmap and validate routes
    admission.py              # admit: expire, slot, create, start the thread with the job id only; Refused.CAPACITY / START_FAILED
templates/                  # base, index, loading, results, unmatched, error, plus the empty states (heatmap_empty, results_empty, unmatched_empty)
  inline/                   # scrobblescope_pinwheel.svg, scrobble_scope_inline.svg (wordmark), scrobble_scope_lockup_inline.svg (header)
  partials/                 # _loading.html (framework-neutral wait panel), _heatmap_form.html, _listening_example.html (decorative desktop preview), _heatmap_loading_details.html, _heatmap_result.html, _spotify_icon.html
static/
  css/                      # index, loading, results, unmatched, error, empty, heatmap, shell, tailwind.src.css, tailwind.css (10 files)
  js/                       # theme, page-motion, index, loading, loading-progress, results, results-release-checks, results-spotlight, unmatched, heatmap
scripts/
  bin/                       # gitignored verified Tailwind/daisyUI artifact cache
  doc_state_sync.py         # thin entry point for deterministic documentation sync
  dev/
    dev_start.py            # Postgres container check plus Flask launch
    tailwind_build.py       # verified standalone Tailwind + daisyUI frontend builder
    docsync_preflight.py    # docsync check run against the staged tree (or the checkout) before a commit
    install_docsync_hook.py # inspects and, on request, installs the docsync preflight hook
    graphify_refresh.py     # refreshes the local graphify graph when enough work has accumulated
    results_behavior_tests.py # Chromium behaviour tests for the Results page
    frontend_gate.py        # full Chromium checks and Firefox static-assets canary
    _frontend_gate_assets.py # stylesheet isolation
    _frontend_gate_colour.py # colour and contrast maths and segmented-control checks, re-exported by the gate
    _frontend_gate_figures.py # Results play count wears the heatmap KPI's figure face; a 4-digit count fits its cell on mobile
    _frontend_gate_forms.py # form validation, validator races, initial visibility
    _frontend_gate_heatmap_access.py # heatmap cell keyboard reachability, aria-label and focus ring
    _frontend_gate_include.py # real include-run Results page: contrast, matched only, forced colours, overflow
    _frontend_gate_layout.py # fonts, text scaling, touch targets, scale parity
    _frontend_gate_pipeline.py # loading composition, progress state machines, spotlight
    _frontend_gate_results.py # results controls and decoded CSV/JPEG export checks
    _frontend_gate_runtime.py # Playwright loading, browser launch, served app, route policy
    _frontend_gate_shared.py # page inventories and helpers two or more slices read
    _frontend_gate_spotify_icon.py # official Spotify icon: size, file, clear space, link target
    _frontend_gate_spotlight_photo.py # artist spotlight photo: no crop, overlay, animation, or fake
    _frontend_gate_stream.py # streamgraph fixture job and eight checks: grid alignment, absence (no payload, mobile), theme colours and contrast, hover panel and ring, saved image, keyboard tab stop, touch drag, reduced motion
    _frontend_gate_theme.py # theme tokens, contrast, persistence, motion, mark
    _frontend_gate_unmatched.py # unmatched report contract, width sweep, portraits and artwork corners
    _worktree_guard_types.py # immutable public diagnostic value types
    _worktree_guard_diagnostics.py # stable construction, offline, WT014
    _worktree_guard_essentials.py # WT015: declared, gitignored files the workflow depends on
    _worktree_guard_lineage.py # PLAYBOOK parsing and pure classification
    _worktree_guard_runner.py # sanitized Git runner and discovery parsing
    _worktree_guard_inspection.py # read-only collection orchestration
    _worktree_guard_venv.py # primary environment topology and tool paths
    worktree_guard.py       # stable public re-export facade
    check_worktree_alignment.py # thin read-only bootstrap CLI
  docsync/
    __init__.py             # package inventory and entry-point map
    models.py               # typed sync results, entries, issues, and SyncError
    markdown.py             # shared scanner: prose lines and markers outside fences and comments
    transaction.py          # locked, journalled multi-file publication and path containment
    parser.py               # Markdown sections, markers, entries, and batch state
    renderer.py             # managed status, PLAYBOOK, and archive rendering
    logic.py                # rotation, deduplication, and authoritative test count
    declarations.py         # declared DOC009-DOC011 value, anchor, and retired-claim checks
    archives.py             # bounded, paginated archives and cold storage
    closeout.py             # batch close-out records and their diagnostics
    findings.py             # finding lifecycle parsing and rotation planning
    integrity.py            # live-document semantic integrity diagnostics
    cli.py                  # file I/O, final-state enforcement, and exit codes
  testing/
    _http_client.py         # shared HTTP helper for the manual test scripts
    smoke_cache_check.py    # DB cache smoke verification
    concurrent_users_test.py # manual concurrency probe
```

---

## 4. Module dependency graph (acyclic)

```
errors.py        <- (leaf)
domain.py        <- (leaf)
plays.py         <- domain, unmatched
config.py        <- (leaf)
api_logging.py   <- (leaf; standard library + aiohttp)
utils.py         <- api_logging, config
cache.py         <- config, enrichment, utils
worker.py        <- config
jobs.py          <- config, errors
album_request.py <- jobs
enrichment.py    <- (leaf)
lastfm.py        <- config, errors, plays, utils
spotify.py       <- config, domain, enrichment, errors, utils
deezer.py        <- config, domain, enrichment, errors, utils
unmatched.py     <- (leaf)
release_status.py <- (leaf)
idle_exit.py     <- release_checks, utils, worker
musicbrainz.py   <- config, domain, errors, utils
release_checks.py <- cache, config, domain, errors, jobs, musicbrainz, release_status, unmatched, utils, worker
orchestrator/__init__.py  <- album_request, cache, config, deezer, errors, jobs, lastfm, plays, release_checks, spotify, utils, worker; orchestrator/_search, orchestrator/_details, orchestrator/_cache, orchestrator/_deezer_fallback, orchestrator/_results (imported last, for re-export)
orchestrator/_search.py   <- config, errors, jobs, utils; orchestrator (facade, for patchable cross-cutting calls)
orchestrator/_details.py  <- config, jobs, utils; orchestrator (facade)
orchestrator/_cache.py    <- jobs
orchestrator/_deezer_fallback.py <- domain, errors, jobs, unmatched, utils; orchestrator (facade)
orchestrator/_results.py  <- domain, jobs, unmatched, utils
heatmap.py       <- errors, jobs, lastfm, listening_stats, plays, utils, worker
spotlight.py     <- utils
listening_stats.py <- (leaf; standard library only)
routes/__init__.py     <- config, domain, jobs, lastfm, spotify, unmatched, utils, worker; routes/admission, routes/album_flow, routes/api, routes/heatmap_flow, routes/pages, routes/precheck (imported last, for re-export)
routes/admission.py     <- jobs, utils; routes (facade)
routes/pages.py         <- routes (facade)
routes/album_flow.py    <- admission, album_request, jobs, listening_stats, orchestrator, precheck, spotlight, unmatched; routes (facade)
routes/heatmap_flow.py  <- admission, heatmap, jobs, precheck; routes (facade)
routes/api.py           <- domain, jobs, precheck, release_status, spotify, utils; routes (facade)
routes/precheck.py     <- utils; routes (facade)
app.py           <- api_logging (RedactingFormatter, module level); routes (Blueprint); config (ensure_api_keys) -- both deferred into functions

docsync/__init__.py  <- (leaf)
docsync/markdown.py  <- (leaf; standard library only)
docsync/models.py    <- (leaf)
docsync/transaction.py <- docsync/models
docsync/parser.py    <- docsync/markdown, docsync/models
docsync/renderer.py  <- docsync/models, docsync/parser
docsync/logic.py     <- docsync/markdown, docsync/models, docsync/parser, docsync/renderer
docsync/declarations.py <- docsync/markdown, docsync/models, docsync/transaction
docsync/archives.py  <- docsync/declarations, docsync/markdown, docsync/models, docsync/transaction
docsync/closeout.py  <- docsync/declarations, docsync/markdown, docsync/models, docsync/parser
docsync/findings.py  <- docsync/archives, docsync/declarations, docsync/markdown, docsync/models
docsync/integrity.py <- docsync/closeout, docsync/declarations, docsync/findings, docsync/logic, docsync/markdown, docsync/models, docsync/parser, docsync/renderer
docsync/cli.py       <- docsync/archives, docsync/closeout, docsync/declarations, docsync/findings, docsync/integrity, docsync/logic, docsync/models, docsync/parser, docsync/renderer, docsync/transaction
doc_state_sync.py    <- docsync/cli
dev/_worktree_guard_types.py <- (leaf; standard library only)
dev/_worktree_guard_diagnostics.py <- dev/_worktree_guard_types
dev/_worktree_guard_essentials.py <- dev/_worktree_guard_diagnostics, dev/_worktree_guard_types; docsync/declarations
dev/_worktree_guard_lineage.py <- dev/_worktree_guard_diagnostics, dev/_worktree_guard_types
dev/_worktree_guard_runner.py <- dev/_worktree_guard_types
dev/_worktree_guard_venv.py <- dev/_worktree_guard_diagnostics, dev/_worktree_guard_types
dev/_worktree_guard_inspection.py <- dev/_worktree_guard_diagnostics, dev/_worktree_guard_essentials, dev/_worktree_guard_lineage, dev/_worktree_guard_runner, dev/_worktree_guard_types, dev/_worktree_guard_venv
dev/worktree_guard.py <- dev/_worktree_guard_diagnostics, dev/_worktree_guard_essentials, dev/_worktree_guard_inspection, dev/_worktree_guard_lineage, dev/_worktree_guard_runner, dev/_worktree_guard_types, dev/_worktree_guard_venv
dev/check_worktree_alignment.py <- dev/worktree_guard
dev/dev_start.py <- (leaf; standard library only)
dev/docsync_preflight.py <- dev/_worktree_guard_venv
dev/install_docsync_hook.py <- dev/_worktree_guard_venv
dev/graphify_refresh.py <- (leaf; standard library only)
dev/results_behavior_tests.py <- playwright (leaf otherwise)
dev/tailwind_build.py <- (leaf; standard library only)
dev/_frontend_gate_assets.py <- dev/_frontend_gate_shared
dev/_frontend_gate_colour.py <- dev/_frontend_gate_shared
dev/_frontend_gate_figures.py <- jobs, listening_stats
dev/_frontend_gate_forms.py <- dev/_frontend_gate_shared
dev/_frontend_gate_heatmap_access.py <- dev/_frontend_gate_shared; jobs, listening_stats
dev/_frontend_gate_include.py <- dev/_frontend_gate_colour, dev/_frontend_gate_shared; domain; jobs
dev/_frontend_gate_layout.py <- dev/_frontend_gate_colour, dev/_frontend_gate_shared
dev/_frontend_gate_pipeline.py <- dev/_frontend_gate_shared; jobs, listening_stats
dev/_frontend_gate_results.py <- dev/_frontend_gate_colour, dev/_frontend_gate_spotify_icon; domain; jobs
dev/_frontend_gate_runtime.py <- dev/_frontend_gate_shared; app.py (create_app); jobs; werkzeug.serving; playwright (imported late)
dev/_frontend_gate_shared.py <- (leaf; standard library only)
dev/_frontend_gate_spotify_icon.py <- dev/_frontend_gate_spotlight_photo; jobs
dev/_frontend_gate_spotlight_photo.py <- dev/_frontend_gate_shared; jobs
dev/_frontend_gate_stream.py <- dev/_frontend_gate_colour, dev/_frontend_gate_shared, dev/_frontend_gate_theme; jobs, listening_stats
dev/_frontend_gate_theme.py <- dev/_frontend_gate_colour, dev/_frontend_gate_shared; jobs, listening_stats
dev/_frontend_gate_unmatched.py <- dev/_frontend_gate_colour, dev/_frontend_gate_results; domain; jobs
dev/frontend_gate.py <- dev/_frontend_gate_assets, dev/_frontend_gate_colour, dev/_frontend_gate_figures, dev/_frontend_gate_forms, dev/_frontend_gate_heatmap_access, dev/_frontend_gate_include, dev/_frontend_gate_layout, dev/_frontend_gate_pipeline, dev/_frontend_gate_results, dev/_frontend_gate_runtime, dev/_frontend_gate_shared, dev/_frontend_gate_spotify_icon, dev/_frontend_gate_spotlight_photo, dev/_frontend_gate_stream, dev/_frontend_gate_theme, dev/_frontend_gate_unmatched
```

---

## 5. Architecture overview

Compact bootstrap summary. Full diagrams, with both pipelines and every edge
verified against source, are indexed by `docs/ARCHITECTURE.md` -- keep detail
in its focused owner files rather than growing a second copy here.

```
User submits form (index.html)
  -> POST /results_loading (routes/album_flow.py)
    -> album_request.parse_album_request: form -> AlbumRequest or Refusal
       (a Refusal re-renders the form with that field's sentence, no lookup)
    -> precheck.check_lastfm_user: exists, then public, each lookup timed out;
       an outage refuses with 503 and starts nothing
    -> registration_refusal: the optional registration-year hint
    -> admission.admit (routes/admission.py): jobs.expire_stale(), then
       acquire_job_slot() [worker.py] -- BEFORE jobs.create; on failure the
       request is rejected and no job is created
    -> jobs.create(params) -> UUID in the job store
    -> start_job_thread(background_task, args=(job_id,)) [worker.py]
       -- worker runs an injected callable; it does not import orchestrator
       -- on failure, start_job_thread releases the slot before re-raising,
         then admission.admit deletes the newly created job
    -> Renders loading.html with job_id

background_task (orchestrator/__init__.py, daemon Thread):
  -> reads its AlbumRequest from the job record (jobs.params)
  -> asyncio event loop -> _fetch_and_process(...)
    -> lastfm.fetch_scrobbles (paginated, async; pages become plays)
    -> plays.aggregate_albums, then filter by thresholds
    -> process_albums (5-phase cache flow; phases 1/4 report to the job in orchestrator/_cache.py; scrobblescope/cache.py (AlbumCache) does the work,
       phase 3's search+detail steps in orchestrator/_search.py and
       orchestrator/_details.py, phase 5 in orchestrator/_results.py):
      1: open_album_cache (connect) + batch lookup (30-day TTL)
      2: Partition cache_hits / cache_misses
      3: Spotify fetch for misses only, then Deezer for Spotify's misses
      4: DB batch persist, then the original-release lookup; the async with ends after that and closes the connection (a failed close is logged, never raised)
      5: Build results (cached original-release dates applied here)
         -> jobs.succeed() -> enqueue_release_check(job_id)

release_checks.py (one process-wide daemon thread, own loop, FIFO job queue):
  -> MusicBrainz policy 1 req/s, request starts spaced MUSICBRAINZ_MIN_INTERVAL_SECONDS (1.2s), capped per job, both hits and misses cached
  -> marks each result in place and publishes progress.stats.release_check

loading.js polls GET /progress?job_id=...
  -> 100% + no error -> GET /results?job_id=... -> renders results.html
  -> error + retryable -> show Retry button

results-release-checks.js polls GET /api/release_checks?job_id=...
  -> marks corrected rows in place; never reorders the open list
  -> stops on any status that is not pending or running
```

---

## 6. Test structure (3139 tests)

The per-file breakdown used to live here as a 40-row table. It was
removed on 2026-08-26: nothing read it, only the total is gated, and it
drifted three times during Batch 21 -- each drift a false fact in the document
agents bootstrap from. Derive it instead, which cannot go stale:

```
pytest --collect-only -q tests | grep "::" | cut -d: -f1 | sort | uniq -c | sort -rn
```

The total above is machine-managed. Section 2's STATUS block is the authority
and `doc_state_sync.py --fix` writes it; see PLAYBOOK Section 4.

Layout: `tests/` mirrors the package, with `tests/scripts/dev/` covering the
developer tooling and `tests/services/` the Last.fm and Spotify paths.
`tests/frontend/` is a Chromium-backed harness for pure JS functions
(`heatmap.js` today), collected by `pytest` under the `browser` marker
registered in `pyproject.toml`; CI's coverage step deselects it with
`-m "not browser"` and runs it separately after installing the browsers.
`tests/fixtures/` holds provider response bodies transcribed from Last.fm's
and Spotify's own docs (`lastfm_recenttracks_page.json`,
`spotify_get_album.json`), read by `tests/test_provider_fixtures.py`'s shape
tests. It also holds `heatmap_kpi_cases.json`, the table of heatmap windows
and the KPI text each must show, read by `tests/test_listening_stats.py` and the
browser harness. `tests/test_pipeline_integration.py` runs the album pipeline on a
real background thread instead.

---

## 7. Environment notes

- Python 3.13.3, Windows 11, venv.
- Pre-commit: ruff check + ruff format, trailing whitespace, end-of-file, check yaml, check-merge-conflict, detect-private-key, doc-state-sync-check, tailwind-css-drift.
- pytest in `pyproject.toml` sets only `pythonpath = "."`; no `asyncio_mode` key is
  configured anywhere, so pytest-asyncio's own default applies.
- API keys in `.env` (git-ignored); template: `.env.example`.
- Gunicorn compat: `app = create_app()` at module level in `app.py`.
- worker.py ADR archived at `docs/history/reports/WORKER_ADR_2026-02-20.md`.
- Browser MCP runs in Docker: use `http://host.docker.internal:5000/` for local app access (not `localhost`).
- Local Postgres cache: Docker container `ss-postgres`, volume `ss-postgres-data`.
  Connection: `postgresql://postgres:postgres@localhost:5432/scrobblescope`.
  **One-command startup:** `python scripts/dev/dev_start.py` -- checks/starts container, then launches Flask (`--workers 1 --threads 4` in production via Dockerfile).
  Manual fallback: `docker start ss-postgres` then `python app.py`.
  Check status: `docker ps --filter name=ss-postgres`.
  `init_db.py` has no `load_dotenv()` -- set DATABASE_URL in shell before running it.
- Windows asyncio: every background thread (the album and heatmap jobs and the
  release-check worker) builds its loop through `worker.new_thread_event_loop`,
  which uses `asyncio.ProactorEventLoop()` on Windows so asyncpg does not
  mis-negotiate Postgres under Werkzeug's reloader. Its docstring owns the
  reason. Windows-only; Fly.io (Linux) is unaffected.
