# ScrobbleScope: architectural assessment and work plan (2026-12-04)

## 1. Context

The last session closed 2026-10-31 (main `b45a0d72`, PR #291, deployed). On 2026-12-01 Last.fm put every
non-scrobbling API method behind Pro on the API key owner's account. The owner upgraded and service is back.

The owner's request (2026-12-04) covers:
- the Last.fm change in code;
- architecture diagrams including the streamgraph;
- README (PR #292 plus a credential/security section);
- root hygiene and doc archiving;
- AGENTS.md restore;
- Batch 23 on hold;
- rules toward KISS/YAGNI/subtraction-first;
- docsync and worktree guard made repository-agnostic, with strictness set in .toml;
- the docsync and frontend-gate .toml;
- scoped CI;
- a lean test audit with Gemini as co-controller;
- cyclomatic complexity;
- two UI nits;
- redundant issues, issue templates and Dependabot.

An outside reader reviews this work. Each finding below is tagged **observed** (read or run, with its
source) or **inferred** (reasoning from observed facts).

**Owner rulings this session:**
- **R1** Batch 23 is on hold. Nits and issues come first.
- **R2** The control plane is not to be shrunk. The goal is to decouple it from ScrobbleScope specifics and set
  strictness in .toml, keeping what works. Any agent (Claude, Codex, Gemini) bootstraps from AGENTS.md,
  SESSION_CONTEXT and PLAYBOOK, and learns from them what was done and what changed.
- **R3** PLAYBOOK Section 4 stays the cross-agent log.
  - Per-PR entries become conflict-free.
  - The test-count pin cadence and the entry granularity become .toml dials.
  - ScrobbleScope keeps today's settings until the owner changes them.
- **R4** Gemini starts now with a read-only test audit. Its edit PRs start after R3's mechanism lands.
- **R5** Restore AGENTS.md line 1.
- **R6** The owner will paste the Last.fm API pages: errorcodes, rest, tos, user.getRecentTracks and user.getInfo.
  The tool cannot reach last.fm/api (HTTP 402) or web.archive.org.
- **R7** An outside review (Codex, GPT-6.2) of this plan was checked against the source by the controller; its
  points hold and are folded into the cards below in place. The owner approved the amendments and settled
  D1-D8 as section 5 now states, D7 as the review recommended.
- **R8** Gemini is a peer controller, not an implementer. It has independent authority over its assigned
  workstream (S6): planning, implementation, review, commits and PR preparation. Both controllers follow the
  repository's rules (AGENTS.md) and its deterministic gates; neither supervises or reviews the other. The owner
  keeps final architectural and merge authority. The point is to spread the workload, not to route Gemini's work
  through Claude. Supersedes: R4
  - What R4 said that still holds: the audit comes before the edits. What changes: Gemini's edit PRs do not wait
    for S3; until S3 lands they follow the same one-at-a-time merge rule as every other PR (section 6a).
- **Standing direction (2026-09-29, memory):** product and runtime work comes before control-plane work.

**Correction of my earlier framing:** the owner's design already treats Last.fm as RPC:
- one endpoint, with the method as a parameter;
- error numbers read from the body (the 403 branch in `lastfm.py`);
- `RedactingFormatter` removes `api_key` from every log line;
- `tests/conftest.py` sets placeholder keys.

The gaps are narrow; see 2.1.

## 2. Findings by area

### 2.1 Last.fm Pro change and our client (observed unless marked)

**What Last.fm changed**

Sources: [121030](https://support.last.fm/t/api-keys-will-require-pro-from-1st-december/121030) and
[121188](https://support.last.fm/t/api-update-pro-will-not-be-required-to-use-scrobbling-methods/121188),
staff posts.
- Every method except these six needs Pro on the key owner's account from 2026-12-01: `track.scrobble`,
  `track.updateNowPlaying`, `track.removeNowPlaying`, `auth.getSession`, `auth.getToken`,
  `auth.getMobileSession`. Creating a key also needs Pro.
- Affected calls return error 33 (staff).
- HTTP 403 is reported by third parties ([scrobblify#224](https://github.com/taurheim/scrobblify/issues/224)).
  No staff post states the status.
- Licensing: "If you ... are building a non-commercial project for yourself or other Last.fm users, please
  subscribe to Pro". ScrobbleScope is non-commercial, so no licence is needed.

**How our client handles error 33 today** (`scrobblescope/lastfm.py`, `routes/precheck.py`, `routes/api.py`,
`errors.py`)
- With HTTP 403:
  - Both prechecks raise.
  - `check_lastfm_user` returns UNAVAILABLE, which the routes answer as a 503 "Validation service unavailable.
    Try again.". This is the live symptom in #293.
  - The album and heatmap jobs end as retryable `lastfm_unavailable` with a Retry button. A key-level,
    non-retryable state looks like an outage.
- With HTTP 200 (inferred, not observed):
  - `check_user_exists` returns `exists: True` for any 200 body except error 6.
  - `check_profile_is_public` returns True for any 200 body except error 17.
  - So a job would start. Two tests currently pin this: `test_check_user_exists_missing_registration_data`
    and `test_check_profile_is_public_caches_only_a_well_formed_public_answer`.
- The precheck never logs Last.fm's error number. A page error inside a 200 body is logged as "error payload"
  with no number.
- `lastfm_rate_limited` exists in `ERROR_CODES` with a user message, but nothing ever produces it.
- There is no error code for "our access was refused".
- Three routes read the precheck's verdict: `/validate_user` (`routes/api.py`), the album form
  (`routes/album_flow.py`) and the heatmap start (`routes/heatmap_flow.py`). Each tests the verdicts it knows
  one by one, so a new verdict falls through: the album route admits the job, the heatmap route answers
  "private", and `/validate_user` answers `valid: True`.
- `retry_with_semaphore` (`utils.py`) already separates a throttled call from an outage through its `failure=`
  factory (`errors.provider_failure`, used by Spotify and Deezer). The Last.fm page fetch passes none, so an
  exhausted page is `None` whatever the cause.
- The precheck runs under `LASTFM_PRECHECK_TIMEOUT_SECONDS` (5 s), while a 429's `Retry-After` may be slept up
  to `MAX_RETRY_AFTER_SECONDS` (30 s).

**The three call sites repeat each other** (#294's root cause)
- `check_user_exists`, `check_profile_is_public` and `fetch_recent_tracks_page_async` each repeat the endpoint
  literal, the base params, the cache get and set, and their own reading of the error number.
- Only the page fetch acquires `get_lastfm_limiter()`.

**Other observations**
- Defaults: `LASTFM_REQUESTS_PER_SECOND=10` and `MAX_CONCURRENT_LASTFM=10` (`config.py`). The limiter docstring
  cites a ToS limit of 5/s.
- The ToS could not be read. Whether 10/s is within terms depends on the pasted ToS (R6).
- README, DEPLOY and `.env.example` do not mention the Pro requirement.

**Last.fm's own documentation** (the owner pasted screenshots on 2026-12-04: errorcodes, REST/JSON requests and
responses, XML-RPC, and user.getRecentTracks)
- The API root is `http://ws.audioscrobbler.com/2.0/`; we use https. `method` and `api_key` are required on
  every call.
- JSON errors use a simplified form: `{"error": 10, "message": "Invalid API Key"}`. No HTTP status is
  documented anywhere. This confirms the design: the body's error number is authoritative.
- The errorcodes page lists codes 1 to 29. There is no 28 and **no 33**: error 33 exists only in staff forum
  posts.
- Codes, by documented meaning:
  - "try again" (transient): 8 ("Operation failed ... Please try again"), 11 ("Service Offline ... Try again
    later"), 16 ("temporarily unavailable, please try again");
  - rate limited: 29 ("Rate Limit Exceeded");
  - key: 10 ("Invalid API key"), 26 ("API Key Suspended");
  - request defects that retrying cannot fix: 2, 3, 5, 7, 13 and 27;
  - auth and session codes: 4, 9 and 14, which do not apply to our unauthenticated reads.
  - 6 is documented as "Invalid parameters". The code reads 6 in a 200 body as "user not found", which matches
    observed `user.getInfo` behaviour, not the page's wording.
  - 17 is documented as "Login: User requires to be logged in". The code and tests treat it as a private
    profile.
- user.getRecentTracks:
  - limit "Maximum is 200", which matches our 200;
  - `from` and `to` are UTC Unix timestamps, which matches;
  - "does not require authentication";
  - its error list is 2-11, 13, 16, 26 and 29. It omits 17, which is observed in practice and covered by our
    tests.
- The ToS is settled by the owner (2026-12-04): it is not an open question here.
  - Keeping the key server-side (no key in browser JS, contrary to some third-party advice) is deliberate, and
    more so now that keys are tied to a paid Pro account.

**Rate limiting: what external sources say, and why the docs are silent**
- **Observed:** no Last.fm-hosted page in the paste (errorcodes, REST, method pages) states a numeric limit.
  Error 29 is listed with "Your IP has made too many requests in a short period" and no number.
- **Observed:** the number lives in the ToS, section 4.4, which third parties cite.
  - pylast: `DELAY_TIME = 0.2  # Delay time in seconds from section 4.4 of https://www.last.fm/api/tos`, a
    call every 0.2 s (5/s). Its rate limiting is off by default.
  - Last.fm's live error 29 message, from a navidrome issue in 2023: "Rate Limit Exceeded - This application
    has made too many requests in a short period. If this is your API key, see
    https://www.last.fm/api/tos#4.4 for information about raising the limit."
  - The "5 requests per second per IP, averaged over a 5-minute window" figure appears only on third-party
    pages (scraperly, apis.io); apis.io marks it unverified. The repository's own records quote the same figure
    from the ToS (`docs/history/reports/CHANGELOG_2026-01-04.md`; `FINDINGS_ARCHIVE_0001`).
- **Observed: scope is inconsistent between Last.fm's own texts.** The docs page says "Your IP"; the live
  message says "This application" and "your API key". Inferred: the limit may be per key, per IP, or both.
- **Observed:**
  - No source captures a Last.fm `Retry-After` header.
  - HTTP 429 from Last.fm is described (unofficial docs) but not captured.
  - Error 29 inside a 200 body is asserted (phranck/musiccloud#433) but not captured.
- **Inferred: why the technical docs lack it.** The limit is a contractual term kept in the ToS, not a protocol
  feature: there are no RateLimit headers and no documented status. The developer pages have not been
  maintained: the error list stops at 29, omits 33 and 17-on-getRecentTracks, and the examples are XML-era
  with an http root.

**How the repository handles it** (observed in source and history)
- The limit history:
  - **Before 2026-01:** 20 req/s, which drew 429s.
  - **2026-01-04:** cut to 4 req/s (CHANGELOG_2026-01-04).
  - **2026-02-11:** raised to 10 req/s with 10 concurrent requests, after tuning showed 10 was clean while
    aggressive Spotify settings drew 429s (AUDIT_2026-02-11_IMPLEMENTATION_REPORT).
  - **Recorded since:** "No 429s observed at 10 but margin is unknown" (BATCH19_DEFINITION) and "aggressive"
    (FINDINGS_ARCHIVE_0001).
  - The defaults can be overridden by environment variable (`LASTFM_REQUESTS_PER_SECOND`,
    `MAX_CONCURRENT_LASTFM`).
- The control has two tiers (`utils.py`):
  - `_GlobalThrottle` is a thread-safe, process-wide minimum interval of 1/rate between calls, across every
    job's event loop.
  - A per-loop `AsyncLimiter` sits under it, with a concurrency semaphore on the page fan-out.
  - One Fly machine running one gunicorn worker means one process and one egress IP, so the process-wide
    throttle is the right scope for a per-IP limit (inferred).
- Burst versus average (inferred arithmetic):
  - The throttle caps the instantaneous rate at 10/s. The ToS figure as quoted is a 5-minute average.
  - A 103-page heatmap fetch takes about 10.3 s at the cap (F-B18-11), about 0.34 req/s averaged over
    5 minutes.
  - The 5-minute average passes 5/s only if the app sustains more than 1,500 Last.fm requests in 5 minutes,
    about fifteen 100-page year fetches back to back.
  - `MAX_ACTIVE_JOBS=5`, `REQUEST_CACHE` (1 h, success bodies only) and the shared throttle (N jobs share
    10/s, AGENT_NOTES load test 2026-03-04) keep real traffic well under that.
- Gaps (observed): the prechecks bypass the throttle (#294).
  - Error 29 in a 200 page body is treated as a malformed page, retried after 0.25-1.0 s, and never reported as
    rate limiting.
  - HTTP 429 honours `Retry-After` up to 30 s (`parse_retry_after`), which no source shows Last.fm sending.
  - The prechecks do not recognise 29 or 429 at all.
  - S1 closes these with the one call path: the limiter on every outbound call, and 29/429 read as rate
    limiting. What each call site then does is S1's outcome table.
- **Inferred: the throttle is instantaneous, not an average.** Sustained at 10/s, five minutes is 3,000 requests
  against the 1,500 the quoted figure allows. Nothing enforces the five-minute average; real traffic stays under
  it because of `MAX_ACTIVE_JOBS`, the cache and the shared throttle, not because of a budget.
- If Last.fm's scope is per key: a second machine or a self-hosted copy sharing the key would share one budget,
  while each process throttles alone. This matters only if the app is ever scaled out (F-MAS-5/6); recorded,
  no action.
- The owner notes that Last.fm's API documentation is not kept up to date: error 33 and 17-on-getRecentTracks
  are both missing from it.
  - Rule for S1: the documented codes are the baseline; staff posts and behaviour observed in our own
    tests/fixtures override them where the documentation lags.
  - Each code comment in the table names its source: documentation, staff post or observed.

### 2.2 Bookkeeping and parallel work

- Every one of the last 25 merged PRs edited `docs/agents/PLAYBOOK.md`.
- 18 of them also edited `config/docsync.toml` (the test-count pin) and `.claude/SESSION_CONTEXT.md`.
- All 6 main-into-branch merges since 2026-10-01 had conflicts, found by replaying each merge with
  `git merge-tree`:
  - all 6 on PLAYBOOK.md;
  - 5 also on `docs/logarchive/PLAYBOOK_EXECUTION_LOG_ARCHIVE.md`;
  - `10055067` also on SESSION_CONTEXT, docsync.toml, FINDINGS and archive page 0036.
- **Inferred:** the conflicts come from where entries are inserted, from rotation running in each branch's
  `--fix`, and from re-pinning the count. That makes the R3 mechanism necessary, and it means folding and
  rotation must run only on `main`.
- "Every commit needs a Section 4 entry" is a written rule only. It is in AGENTS.md (anti-pattern 9) and in the
  bootstrap banner, but no DOC code or hook enforces it: PR #292 passed docsync without an entry.
- DOC006 compares the documents against the pinned count, not against the real suite. So a "pin at release
  points" setting may need no code, only a procedure change (inferred; check during the design).

### 2.3 Control-plane coupling (docsync, guard, frontend gate)

- About 85 sites in `scripts/docsync/` and 16 in the guard hard-code the PLAYBOOK, SESSION_CONTEXT and BATCH/WP
  document model. Examples:
  - section-heading regexes in `parser.py`;
  - `BATCH{n}_*.md` naming in `cli.py` and `integrity.py`;
  - fixed paths for SESSION_CONTEXT and the archives.
- No module imports `scrobblescope`.
- **Defect:** the guard reads `docs/agents/PLAYBOOK.md` directly (`_worktree_guard_inspection.py`) and ignores
  `[documents].playbook`. The guard and docsync can therefore disagree about where the playbook is.
- `config/frontend_gate_checks.toml` holds only `required` and `disabled`.
  - Unlike docsync's loader, it does not refuse unknown keys, so a misspelt key is silently ignored.
  - Its values stay in Python: contrast floors 7.0/4.5, a 12px text floor, a 44px touch target written in two
    places (only one is declared), and an undeclared 768px mobile breakpoint.
- Intent already written down:
  - `docs/architecture/documentation-tooling.md`, "What this machinery is for": strictness is a dial set in
    configuration, and cold resume works from PLAYBOOK, SESSION_CONTEXT and the gate.
  - AGENT_NOTES, "template being extracted": the extraction is "a batch of its own".
  - The deferred plan `docs/superpowers/plans/2026-09-12-repository-agnostic-plan-spec-guards.md`: a generic
    kernel with no PLAYBOOK, Batch or WP literals, policy kept in facades and config, parity tests first.
- The close-out model knows only COMPLETE, ABSORBED, DROPPED and ACTIVE.
- DOC002 counts the root definitions that PLAYBOOK Section 3 *declares* for the current batch number
  (`integrity.py`, `_active_definition_reference`). A root `BATCH*.md` file on its own only prints the "Root
  BATCH file detected" warning (`cli.py`, `_check_root_batch_files`). So a root `BATCH23_DEFINITION.md` does not
  by itself stop another batch from opening.
- The worktree guard reads "Batch N is active" and the `Branch:` line from Section 3
  (`_worktree_guard_lineage.py`). While Section 3 says Batch 23 is active, WT003 fires on every branch except
  `feat/batch23-wp0-hygiene`, including every lane branch of this plan.
- **Decided:** the hold is recorded in Section 3 now, in the commit that adds this spec: no "is active" claim and
  no "WP-N is next" claim, with WP-0 named as the resume point. Docsync and the guard then read no active batch,
  DOC007 is silent, and WT003 stops firing. The definition stays at the root (one warning).
- A declared held state is built only if S5b's own batch needs one (S3).

### 2.4 Rules corpus and cross-agent bootstrap

About 1,900 lines of rules sit across more than ten files. The required bootstrap is about 2,080 lines,
including the 694-line Batch 23 definition.

**Contradictions**
- "Parity" means two things in AGENTS.md: module-layout tests that are "not added", and the separate rule
  "Refactor requires parity tests" (behaviour coverage before a restructure). The second pushes toward adding
  tests even when the fix is a deletion.
- CLAUDE.md gives a bootstrap order that differs from AGENTS.md's, which it calls "the only authority".
  - It omits global-rules.md.
  - It makes FINDINGS a step, although AGENTS.md says FINDINGS is not part of the bootstrap.
- AGENT_NOTES makes DRY "mandatory", while global-rules allows a rule-of-three buffer.
- `issue-tracker.md` restates the F-ID tags and the rotation rule after saying it does not.

**Duplicates:** at least eight rules are restated across files. Examples: `--no-verify`, FINDINGS on demand,
code wins over diagrams, graphify guidance in four places.

**Stale content**
- PLAYBOOK Section 3 says "Batch 23 is active ... WP-0 is next" and narrates completed side tasks.
- AGENT_DOC_MAP names Batch 21 as active and cites an AGENTS.md rule that does not exist.
- AGENT_NOTES keeps "Verified gaps" 1-6, which are Batch 21 history.

**Bootstrap by agent**
- Codex loads the global ssw-rules, then the repository's AGENTS.md.
- Gemini/Antigravity loads `~/.gemini/GEMINI.md` (the ssw-rules block, from `install_rules.py`).
  - The 2026-11-23 portability spec in C:/ssw/tools says, from the official docs, that Antigravity reads
    workspace AGENTS.md. This has not been verified by a run.
  - It has no hooks and no typed agents: enforcement is by instruction only.
- Copilot loads `.github/copilot-instructions.md` plus `mermaid.instructions.md`, whose `applyTo: "**"` loads
  114 lines on every request.

### 2.5 CI

From `.github/workflows/test.yml`, `scripts/dev/ci_jobs.py` and run timings.
- **Jobs**
  - `changes` classifies a change as docs-only when every path is `*.md`, `docs/`, `.superpowers/` or
    `config/docsync.toml`.
  - `checks` always runs pre-commit on all files and the whole non-browser pytest. It takes 1m12s to 1m36s,
    of which pytest is 36-51s.
  - `browser` is skipped for docs-only changes. It takes 5m14s to 5m23s, with `frontend_gate.py` about 250s.
  - `quality-gate` aggregates the result.
- **PR #292 failed on trailing whitespace in README.md**, not on docsync and not on scope.
- There is no `concurrency` block.
- **Inferred:** the docs-only cost is about 1 minute, and the real cost is the 5-minute browser job on
  backend-only changes such as `lastfm.py`.
- **Observed:** the frontend gate serves the real app, and `scrobblescope/routes/__init__.py` imports
  `lastfm`, `spotify`, `jobs` and `worker` when it loads. Every application module is therefore in the gate's
  reach, so no path rule can skip the browser job for application code safely (D4 closed).
- **Observed:** the `checks` job does not `need` the `changes` job, so it cannot read `docs_only`. The Tailwind
  drift check runs inside pre-commit (hook `tailwind-css-drift`), not as its own step.
- **Observed:** some tests guard documentation. `tests/test_design_snapshot.py` hashes the `docs/design/`
  snapshot, and `tests/test_docsync_integrity.py` reads `docs/architecture/documentation-tooling.md`. A
  docs-only PR that skipped pytest would skip the tests that guard the files it changes: a false pass. And
  `tests/test_ci_workflows.py` asserts on the structure of `test.yml`.
- **Siblings**
  - EXPRESSION and deeper-reading use PR-only `concurrency` with cancel-in-progress.
  - EXPRESSION runs every check after one fails (`!cancelled()`).
  - font-kit-studio skips at step level on docs-only changes.
  - EXPRESSION and deeper-reading run monthly github-actions Dependabot and have bug/feature issue forms.

### 2.6 Tests, complexity, UI

**Tests** (3169 tracked. The 46 in the untracked `test_mutation_test.py` were collected by `pytest -q` in the
main checkout, which then read 3215; D7 parked that file outside `tests/`, and the main checkout collects 3169.)

| Area | Tests |
|---|---|
| app | 1424 |
| docsync | 802 |
| frontend-gate units | 445 |
| guard | 155 |
| JS pure functions | 147 |
| Last.fm client | 61 |

Lean-suite smells found by sampling:
- `test_lastfm_service.py` repeats the session-mock scaffolding nine times.
- `test_routes.py` has parametrize candidates and pins whole sentences (lines 2768, 1703, 4067, 3091).

**Complexity**
- Ruff's C901 is not enabled, and radon is not installed.
- C901 (cyclomatic) finds 40 functions over 10:

| Group | Count | Top functions (score) |
|---|---|---|
| app | 7 | `parse_album_request` 18 |
| docsync | 16 | `collect_integrity_issues` 31, `cli.main` 31 |
| guard | 2 | `_inspect_worktree` 18 |
| frontend gate | 15 | `check_unmatched_report` 35 |

- #222's numbers are qlty's nesting-weighted (cognitive-style) scores: `fetchProgress` scores 27 there and
  about 14 by cyclomatic count. The two tools measure different things.
- In JavaScript, `heatmap.js` (2872 lines) is one IIFE, and `index.js` is one 772-line callback.

**UI findings**
- **F-B23-25:** the mobile heatmap strip is measured while hidden (`clientWidth` 0, so it falls back to an
  `innerWidth - 48` guess) and re-rendered only when the width crosses 860px. Reproduced earlier in Chromium
  and Firefox.
- **F-B23-13:** "Save image" clips the artist line. The handler is `results.js` (about 110 lines, html2canvas
  1.4, `scale: 3`, `onclone`).
  - Whether "the table JPEG is a bit broken" is this symptom or a different one is unconfirmed: reproduce it
    first.

### 2.7 Docs, diagrams, hygiene, issues

**Diagrams**
- The streamgraph's data path is already drawn in `docs/architecture/heatmap-sequence.md` (2026-10-28).
- Stale:
  - `runtime-system.md` labels ("daily aggregation"; plays as "album and daily") and its API list (missing
    `/heatmap_data` and `/csrf-token`);
  - the client-side halo, play-rank colours and dismissible stream panel;
  - `docs/ARCHITECTURE.md`, "Last verified 2026-09-30".
- `heatmap-sequence.md` carries a declared docsync value ("last 365 days").

**README security paragraph (owner text), checked against the source:**
- **Holds:** CSRFProtect, `_validate_secret_key`, `RedactingFormatter`, `tojson`, `noopener` on every
  `target=_blank`, and placeholder keys in tests.
- **Holds only as AGENT_NOTES words it ("Spotify cache TTL"):** a plain cache hit does not refresh
  `updated_at`; an older row re-persisted after being stamped with its provider names does
  (`orchestrator/_cache.py`, `_stamp_unstamped_spotify_rows`; the upsert in `cache.py` sets `updated_at = NOW()`).
  "No renewal on read" is too broad.
- Usernames: the INFO trace line logs the path and method only, and the `init_db.py` schema stores no
  usernames.
- **Two claims do not hold as written:**
  - "Process-wide provider throttling" is not true for the Last.fm prechecks until #294 lands.
  - "Circuit breakers" is plural, but only Spotify has one.

**Archiving**
- 35 plans and specs are dated before 2026-10. 21 of them have no live reference outside `docs/history`,
  `docs/logarchive` and `docs/superpowers`.
- Two docs are kept in place by others: `BATCH23_DEFINITION.md` (DOC002) and `DESIGN.md` (three declared
  docsync value sites).

**Root of the repository**
- The clutter is all gitignored local files: `gate_out*`, `pyproject.toml.new`/`_backup`, `progress_copy.md`,
  the coverage files, the PR 171 `.mmd` previews in `diagrams/`, and stale `.pyc` files for removed modules.
- Untracked and not ignored: `.mcp.json` and `app.json`. D7: both stay local, excluded through
  `.git/info/exclude`.

**Issues**
- 27 open `finding` issues whose F-IDs are archived as resolved or no-action.
- 13 still-active findings mirrored as issues; AGENTS.md calls the mirror a "frozen 2026-08-22 snapshot".
- 5 stale `[aw] Repo Assist failed` issues.
- #222 (qlty), #293 (P1) and #294 (P3).

**Dependabot:** alerts are disabled and automated security fixes are disabled. `pip-audit` is advisory only
(`continue-on-error`).

## 3. Tiers and why

| Tier | Work | Why here |
|---|---|---|
| 0 | Housekeeping (S0) | Minutes each, unblocks nothing else, no shared files except AGENTS.md line 1 |
| 1 | Last.fm client (S1), then docs (S2) | Only P1 product defect; standing product-first direction; S2's README paragraph and diagrams must describe the code after S1 (throttling claim) |
| 2 | Conflict-free log (S3); CI quick wins (S4a) | The 6-of-6 merge-conflict evidence; without S3 every Gemini or parallel PR conflicts |
| 3 (parallel lanes) | UI nits (S8, Claude); test edits (S6b, Gemini's workstream); rules rework (S5a) | File-disjoint; product nits ahead of tooling per the standing direction |
| 4 | Control-plane extraction and .toml (S5b); complexity in the tooling (S7) | Largest; opens as its own batch after S3 (Batch 23's hold is already recorded, 2.3); complexity of docsync/gate functions is reduced inside the extraction that rewrites them |

Gemini's workstream (S6) runs from Tier 0 onward, in parallel with every Claude lane (R8).

## 4. Sub-projects

Each sub-project gets its own spec, then a plan written by an sdd-implementer docs task, then a PR. Every card
lists what it touches, what it depends on, its lane and how it is accepted.

### S0 Housekeeping (Claude, now)

**Done before execution (in the commit that adds this spec):** AGENTS.md line 1 is restored with Edit (the
stray `/ai` was an uncommitted edit, so the file now equals `main` and needs no commit); the Batch 23 hold is
recorded (2.3); D7 is applied.

**Tasks**
1. Fix the previous ledger's RESUME HERE block (`.superpowers/sdd/2026-10-31-ui-bugfix/progress.md`), which has
   five `through:` lines; keep one.
2. Close all 40 open `finding` issues (D6) and the 5 `[aw]` issues. Each closing comment links the exact F-ID
   record: `docs/agents/FINDINGS.md` for the 13 still-active findings, the archive page for the 27 archived ones.
   - Then the sentences that call the mirror a frozen snapshot (AGENTS.md bootstrap step 8; global-rules.md's
     owner table) say the mirror is closed. Run `sweeper` on "frozen 2026-08-22 snapshot" and "issue mirror"
     first and put its hits in the brief.
3. Add issue forms: `.github/ISSUE_TEMPLATE/bug_report.yml`, `feature_request.yml` and `config.yml`, modelled on
   deeper-reading.
   - A finding has its own home (FINDINGS.md) and needs no form.
4. Add `.github/dependabot.yml`: github-actions, monthly, as EXPRESSION and deeper-reading do (D3). No scheduled
   pip version updates.
   - The owner turns on Dependabot alerts and security updates (which cover pip) in settings. That needs admin
     scope, which this session does not have.

**Touches:** AGENTS.md (the mirror sentence), `docs/agents/global-rules.md` (the mirror row), `.github/`, and the
GitHub issues themselves.
**Acceptance:**
- `gh issue list` shows the closures.
- `doc_state_sync.py --check` and pre-commit pass.

### S1 One Last.fm call path (Claude; closes #293 and #294)

**The table, set from the documented codes (2.1):**

| Codes | Outcome |
|---|---|
| none, with the expected payload | ok |
| 6 | missing |
| 17 | private |
| 8, 11, 16, and HTTP 5xx | transient (retried as today) |
| 29, and HTTP 429 | rate limited, with the existing `lastfm_rate_limited` code |
| 10, 26, 33 | refused (key) |
| 2, 3, 5, 7, 13, 27, and any other number | unexpected: today's retryable unavailable path, with the HTTP status and the number logged at ERROR |

Error 33 is grouped from the staff posts, because the errorcodes page does not list it. The request-defect codes
(2, 3, 5, 7, 13, 27) take the "unexpected" row: our requests have a fixed shape, so one of these is our own bug,
found from the logged number, and a separate visitor-facing code for it would be built for a case that does not
happen (KISS).

**Outcome by call site.** The same Last.fm answer means different things to the precheck, page 1 and a later
page; this table is the contract the tests pin.

| Answer | Precheck (`check_user_exists`, `check_profile_is_public`) | Page 1 | Later page |
|---|---|---|---|
| ok, missing (6 / HTTP 404), private (17) | as today | as today | as today |
| transient (8, 11, 16, 5xx, transport, timeout, bad body, unexpected number) | `UNAVAILABLE` (retryable 503), as today | retried as today; exhausted is `lastfm_unavailable` | retried as today; exhausted drops the page and the job ends `partial`, as today |
| rate limited (HTTP 429, or 29 in the body) | `UNAVAILABLE`, logged as rate limited with the status and number. It never sleeps on `Retry-After`: the precheck budget is 5 s, the helper's cap 30 s | retried (a 429 honours `Retry-After`; a body 29 takes the helper's default delay); exhausted is `lastfm_rate_limited` | retried; exhausted drops the page and the job ends `partial`, as today |
| refused (10, 26, 33, in a 403 or a 200 body) | new verdict `REFUSED`: every route refuses non-retryably and starts nothing | `lastfm_refused`, not retried | `lastfm_refused`, not retried; `cancel_and_drain` cancels the sibling pages and the job fails |

Ending a job on later-page throttling instead of `partial` is not part of S1; it would need the owner's ruling.

**Design** (by reuse; inside `scrobblescope/lastfm.py`, global-rules Rules 3 and 4: Last.fm's dialect stays in
its own module)
- One private call function. It builds the endpoint and base params, checks the cache, acquires
  `get_lastfm_limiter()` for each outbound request, reads the body leniently, and returns the HTTP status, the
  body, the error number and any `Retry-After`, whatever the status. Cache hits do not take the limiter.
- The three public functions keep their signatures and map that result per the table:
  - prechecks require the real success payload (`user`, or `recenttracks`);
  - refused raises `ProviderError("lastfm", "refused")`;
  - in the page fetch, a body 29 returns the "retry after" form a 429 returns today, so `retry_with_semaphore`
    classifies it as rate limited; refused is added to `reraise=`.
- Page 1 passes `retry_with_semaphore` a `failure=` factory that returns `ProviderError("lastfm",
  "rate_limited")` for `rate_limited` and `None` for `unavailable` (declined, so today's `lastfm_unavailable`
  path stands). Later pages pass none. With `failure=` given, an exception that is not a provider failure
  propagates at once as ours: the helper's documented contract, as for Spotify and Deezer.
- `errors.py` gets one new `ERROR_CODES` entry, `lastfm_refused`: non-retryable, source `lastfm`. Its message
  says ScrobbleScope's access to Last.fm is failing on the site's side, not the listener's account; exact wording
  in the plan. The `ProviderError` docstring names the new kind.
- `routes/precheck.py` gets one new Verdict, `REFUSED`, caught before `check_lastfm_user`'s broad `except`.
- **Every route maps every verdict explicitly**: `/validate_user` (`routes/api.py`), the album form
  (`routes/album_flow.py`) and the heatmap start (`routes/heatmap_flow.py`). No route reaches its success path on
  anything but `Verdict.PUBLIC`, so a verdict added later cannot fall through to "valid", "private" or an
  admitted job. `REFUSED` answers 503, non-retryable, with no "Try again".
- The precheck logs the HTTP status and the provider error number, never the key and never the username.
- The `get_lastfm_limiter` docstring (`utils.py`) stops calling 5/s per IP the operative limit: the default
  10/s is an instantaneous cap from measured tuning (CHANGELOG_2026-01-04, AUDIT_2026-02-11), the ToS figure is
  a five-minute average, and nothing enforces that average (2.1, D8).

**Tests** (extend existing tests with parametrize cases; one test per behaviour)
- `tests/test_precheck_routes.py`: two rows in the existing `ANSWERS` table, refused on existence and refused on
  privacy. The existing route-by-answer test then proves that all three routes refuse non-retryably and start no
  job.
- `tests/test_precheck.py`: the verdict mapping for refused and for rate limited.
- `tests/services/test_lastfm_service.py`: the answer-by-status matrix for the prechecks and the page (33 in a
  403 and in a 200 body; 29 in a 200 body; HTTP 429; a generic 503 stays retryable); cache hits do not take the
  limiter, uncached prechecks do. Rewrite the two 200-body tests that pin the old behaviour, and the page tests
  for 10 and 26. The missing-user and private cases stay.
- `tests/test_lastfm_job_results.py`: a 429 that recovers; exhausted throttling on page 1
  (`lastfm_rate_limited`) and on a later page (`partial`); a later-page 33 that cancels its siblings and fails
  the job as `lastfm_refused`.

**Touches:** `scrobblescope/lastfm.py`, `errors.py`, `routes/precheck.py`, `routes/api.py`,
`routes/album_flow.py`, `routes/heatmap_flow.py`, `utils.py` (docstring only); `tests/services/
test_lastfm_service.py`, `tests/test_precheck.py`, `tests/test_precheck_routes.py`,
`tests/test_lastfm_job_results.py`. The browser reads `message` and `retryable` from the payload, so no
template or script changes.

**Docs:** README, DEPLOY and `.env.example` state that the key owner needs active Pro, while visitors use free
accounts.

**Acceptance:**
- the tests that target or import the changed files;
- the gates scoped to `scrobblescope/` (the frontend gate included: it serves the app);
- a hands-on check with the real key (Pro active) on the live app after deploy: validation and one album job.

### S2 Docs: README and diagrams (Claude, after S1)

**README**
- Take PR #292 (the owner's edit) and fix its trailing whitespace.
- Add the owner's "API credential management" and "Security and data handling" sections. Three corrections go
  to the owner for wording:
  - "process-wide provider throttling" becomes true once S1 lands;
  - "circuit breakers" should be singular, naming Spotify, or the plural kept only if the owner wants another
    breaker built;
  - the cache TTL: "an ordinary cache read leaves the 30-day TTL unchanged", not "no renewal on read" (2.7).
- Add the Pro note.

**Diagrams**
- `runtime-system.md`: labels, plus `/heatmap_data` and `/csrf-token` in the API list.
- `heatmap-sequence.md`: client notes for the halo, the play-rank colours and the stream panel. The "365 days"
  value site stays.
- The README's own Mermaid block.
- The S1 call path: the precheck takes the limiter, and the refused outcome.
- `docs/ARCHITECTURE.md`: a new "Last verified" date.
- I render every edited diagram myself and read its `valid` field.

**Acceptance:**
- docsync `--check`, pre-commit, and Mermaid `valid: true`.
- Docs-only scope: no frontend gate.

### S3 Conflict-free log and the held batch (Claude; Tier 2)

This is R3. It is the first slice of decoupling, done in config, not hard-coded.

**Log**
- Each PR writes its Section 4 entry as a new file (a fragment) under one directory declared in
  `config/docsync.toml`. The fragment's file name is its stable identity.
- **The fold is the only writer of the shared outputs:** Section 4, the archive rotation, the SESSION_CONTEXT
  STATUS block and the `[test_count]` pin. A contributor PR writes its fragment and nothing else of these, so two
  PRs never edit the same shared line. The 2.2 evidence (18 of 25 PRs also changed the pin and SESSION_CONTEXT)
  is why the pin moves into the fold.
- The fold runs only on `main`, as a manual post-merge step by the integrator (D1). It publishes through the
  existing transaction (`cli.py`, the `--fix` path), so an interrupted fold leaves the pre-image and can be rerun.
- A cold reader sees pending fragments: `--check` lists them. On a PR branch a pending fragment is valid; on
  `main`, a fragment still present after the fold is a typed diagnostic (an overdue fold).
- Granularity (per commit or per PR) and pin cadence (every merge, release point, or off) become declared
  settings. ScrobbleScope keeps today's cadence: the pin is measured at every merge, by the fold.
- Bot PRs (Dependabot) are exempt from the entry rule.

**Held batch.** Batch 23's hold is recorded in Section 3 already (2.3). A declared held state is built here only
if S5b's batch needs one. Its acceptance then: hold Batch 23, open and close another batch, and resume Batch 23
at the same work package with its history intact.

**Process:** parity tests first, per the existing repository-agnostic plan's constraints.

**Acceptance:**
- The docsync suite passes.
- In a scratch clone, two branches that each add an entry **and each change the test count** merge with no
  conflict (`git merge-tree`).
- The fold on the merged tree, interrupted once and rerun, leaves each entry in Section 4 exactly once and the
  pin equal to a `pytest -q` measurement of the merged tree.
- `--check` is green on `main` after the fold.

### S4 CI (Claude)

**S4a, now:**
- PR-only `concurrency` with cancel-in-progress, so a newer push cancels the superseded run.
- `if: ${{ !cancelled() }}` on the `checks` steps after pre-commit, so one run reports every failure.
- **No step-level skips on docs-only changes.** Some tests guard documentation (2.5: the design snapshot, the
  documentation-tooling read), so skipping pytest on a docs-only PR would be a false pass, and the saving is
  about one minute. Subtraction wins.

**D4 is closed:** the browser job is never skipped for application code (2.5).

**Touches:** `.github/workflows/test.yml`, `tests/test_ci_workflows.py`.

**Acceptance:**
- `tests/test_ci_workflows.py` extended with parametrize cases for the concurrency block and the `!cancelled()`
  steps.
- One PR observed in Actions: a push made while a run is in progress cancels that run.

### S5 Rules and control plane

**S5a, rules rework (Claude, Tier 3)**
- Apply the subtraction candidates from 2.4:
  - CLAUDE.md becomes a pointer to the AGENTS.md bootstrap;
  - the finding rules get one owner (`issue-tracker.md`);
  - "Refactor requires parity tests" and "docstring on every function" become one line in global-rules ("tests
    cover the changed behaviour; prefer deletion");
  - the anti-pattern registry is trimmed to items not stated elsewhere, without incident dates;
  - AGENT_NOTES drops its history sections;
  - PLAYBOOK Sections 1-3 are trimmed to the live direction;
  - AGENT_DOC_MAP is reduced to its traps list;
  - `mermaid.instructions.md` is scoped to diagram files.
- Run `sweeper` first and put its hit list in the brief.
- Agents keep bootstrapping from AGENTS.md, SESSION_CONTEXT and PLAYBOOK (R2).
- **Acceptance:** docsync `--check` passes, and a cold-resume check: a fresh Codex or Gemini session given
  "resume work" names the current state correctly.

**S5b, extraction and .toml (a batch of its own, Tier 4)**
- Executes the deferred `2026-09-12-repository-agnostic-plan-spec-guards.md` after a drift review.
- Move the document model into `[documents]` and related tables: SESSION_CONTEXT path, archives, logs and
  definitions directories, batch and WP grammar, base branch, venv layout.
- The guard reads `[documents]`, which fixes the playbook-path defect. Its acceptance: a fixture with the
  PLAYBOOK relocated and a deliberately conflicting stale file at the old path; both the guard and docsync read
  the configured file, and both fail visibly when it is missing.
- Fix the import layout (`scripts.dev.`, `sys.path` inserts).
- `frontend_gate_checks.toml` gains strict schema validation (unknown keys refused, as docsync's loader does)
  and the gate's values: contrast floors, text floor, the single 44px touch target, the 768px breakpoint,
  viewports.
- Complexity of `collect_integrity_issues`, `cli.main`, `_inspect_worktree` and the gate's top functions is
  reduced here, because these are the modules being rewritten.
- **Acceptance:** the existing docsync, guard and gate suites pass unchanged in behaviour, and the kernel holds
  none of the literals PLAYBOOK.md, Batch or WP.

### S6 Lean test suite (Gemini's workstream, R8)

Gemini owns this workstream end to end: its own plan, implementation, review, commits and PR preparation. Its
onboarding prompt is section 7. Claude does not review it; the deterministic gates and the owner's merge
decision apply to its PRs as to Claude's.

**S6a, first: the audit.** Gemini audits the in-scope tests against the lean-suite rules and writes a report
outside the repository: per test, the behaviour it guards, any duplicate, its parametrize group, whether it pins
wording or a constant, and a verdict. The table is generated by script, and its node IDs must equal the
collected in-scope node IDs as a set (no missing, extra or duplicate row).

**S6b, then: the edits.** Gemini acts on the verdicts it has verified itself, in PRs it prepares, one per
test-module group.

**Scope.** Every test module except those another lane rewrites: S1's (`tests/services/test_lastfm_service.py`,
`tests/test_precheck.py`, `tests/test_precheck_routes.py`, `tests/test_lastfm_job_results.py`), S4a's
(`tests/test_ci_workflows.py`), and S5b's (the docsync and worktree-guard tests: `tests/test_docsync_*.py` and
`tests/scripts/dev/`). Gemini changes tests only: production code, templates, static assets and tooling belong to
other lanes, and a production defect a test exposes is reported to the owner, not fixed in S6.

**Acceptance (Gemini's, by the repository's own gates):** `pytest -q`, pre-commit and `doc_state_sync.py
--check` pass at each PR head; every removed or merged test names the behaviour that another test still guards;
the PR body follows the template.

### S7 Complexity

- **App side (Claude, Tier 3, small):** `parse_album_request` (18), and `fetchProgress` judged by qlty's
  measure. Each is refactored only when a concrete simplification or defect risk is named, never on the score
  alone (D5).
- **Tooling side:** inside S5b.
- C901 stays a report, not a CI gate (D5).

### S8 UI nits (Claude, Tier 3)

- Reproduce first in Firefox (the owner's browser) against the live app, with screenshots:
  - F-B23-25 at 390px and 844px, including a rotation;
  - F-B23-13 on a long album or artist name.
- F-B23-25 fix, as the finding describes: measure after the frame is visible, drop the `innerWidth - 48` guess,
  and re-render through `rerenderKeepingFocus` when the column count changes.
- F-B23-13 fix: in `results.js` `onclone`. The exact cause is established by the reproduction, not assumed.
- Land early as atomic commits on a draft PR (live-UI session rule).
- **Acceptance:** the frontend gate (stream, results and export checks) and a hands-on check in Firefox.

## 5. Decisions (settled by the owner on 2026-12-04, after the outside review)

- **D1 How S3's fold runs on `main`: the manual integrator step.**
  - A CI job would be automatic, but it writes to `main` and needs a token. The manual step keeps writes
    human-gated; a forgotten fold shows as an overdue-fold diagnostic on `main` (S3).
  - The fold is the only writer of Section 4, the rotation, the STATUS block and the pin (S3).
- **D2 The extraction: in this repository first, as its own batch.**
  - AGENT_NOTES says it is "a batch of its own"; the 2026-09-29 proposal
    (`.superpowers/sdd/2026-09-29-pr245-deep-review/proposal-product-and-extraction.md`) suggests `tooling/` in
    this repo first, then a split.
  - S5b proves that configuration governs both the guard and docsync (its acceptance fixture).
- **D3 Dependabot: github-actions monthly now; pip by security updates only.**
  - The owner turns on Dependabot alerts and security updates in settings; they cover pip.
  - Scheduled pip version updates are revisited only once real update volume and merge effort justify them.
- **D4 Closed: the browser job is never skipped for application code.**
  - The frontend gate serves the real app, and the routes import Last.fm and the other providers when they load
    (2.5).
- **D5 C901 is a report, not a gate.**
  - An S7 refactor opens only when a concrete simplification or defect risk is named, never on a score alone.
- **D6 Close the 13 still-active finding mirrors**, each with a link to its exact F-ID record in
  `docs/agents/FINDINGS.md` (S0). The 40 open `finding` issues match 13 active plus 27 archived in total; S0
  maps them one by one.
- **D7 Untracked files** (owner ruling, as the outside review recommended; applied in the commit that adds this
  spec):
  - `.mcp.json` (a hosted Graphify MCP endpoint with every tool enabled) and `app.json` (a Fly machine snapshot
    with machine and instance ids and a private address): kept locally, excluded through `.git/info/exclude`.
  - `scripts/dev/mutation_test.py`, `scripts/dev/mutation_scope.toml` and `tests/scripts/dev/
    test_mutation_test.py`: preserved together outside the tracked tree (`.superpowers/parked/mutation-runner/`,
    excluded locally), so the main checkout's `pytest -q` collects the tracked suite only. F-SWE-8 still gates
    adoption. Observed: the runner exits 0 when no mutant is a survivor, unknown results included
    (`return 1 if report.survivors else 0`); reopening it is a separate decision that needs real tool-output
    fixtures and a check that an incomplete run fails.
  - The F-SWE-7 `utils.py` split plan: preserved in `.superpowers/parked/f-swe-7/` and deferred until after S1,
    which changes the limiter and retry code it moves. On disk under `docs/superpowers/plans/` docsync scans it
    and it fails DOC010, which would block every local commit. If approved, its moves are rebased and its AGENTS.md citations corrected
    (it cites "Refactor requires parity tests" as a heading; DOC010 matches headings).
  - The A-double-prime context-halo handoff: archived verbatim as
    `docs/history/reports/CONTEXT_HALO_DESIGN_SPEC_2026-10-28.md` (historical provenance), and the tracked
    streamgraph plan's reference updated.
  - The V6 design-audit bundle: preserved intact outside the active plans (`.superpowers/parked/`, excluded
    locally). It mixes adopted, open, later and dropped proposals and its HTML needs its sibling assets; archive
    it in the repository only after a publication review.
  - Still open: the gitignored root clutter (2.7) is listed for the owner to approve before any deletion.
- **D8 Last.fm documentation and the rate design: settled.**
  - The error codes come from the owner's paste; 33 and 17 come from staff posts and observed behaviour.
  - The ToS is the owner's (settled). The rate design stays as it is (2.1).
  - S1 routes the prechecks through the existing throttle and reports 29/429 as rate limiting, per its outcome
    table.
  - One wording fix, in S1: the limiter docstring says "Official limit: 5 requests/second per IP (averaged over
    5 minutes)" while the default is 10. It will say that the default 10/s is an instantaneous cap from measured
    tuning (CHANGELOG_2026-01-04, AUDIT_2026-02-11), that the ToS figure is a five-minute average, and that
    nothing enforces that average. It must not claim the cap sits under the average: sustained, 10/s is 3,000
    requests in five minutes against 1,500.

## 6a. Parallel work that can start now

The lanes are file-disjoint, so none of them waits on another.

| Lane | Work | Touches | Waits on |
|---|---|---|---|
| Gemini (peer, R8) | S6: the audit, then the test edits, under its own plan (section 7 onboards it) | test modules in S6's scope only; the audit report goes under `C:/ssw/gemini-audit/` | the commit that adds this spec (it reads the work order from it) |
| Claude A | S0 housekeeping | AGENTS.md (mirror sentence), `docs/agents/global-rules.md` (mirror row), `.github/ISSUE_TEMPLATE/`, `.github/dependabot.yml`, GitHub issues | nothing |
| Claude B | S1 Last.fm call path (code phase in its own `C:/ssw/t<N>`) | `scrobblescope/lastfm.py`, `errors.py`, `routes/precheck.py`, `routes/api.py`, `routes/album_flow.py`, `routes/heatmap_flow.py`, `utils.py` docstring; `tests/services/test_lastfm_service.py`, `tests/test_precheck.py`, `tests/test_precheck_routes.py`, `tests/test_lastfm_job_results.py` | nothing |
| Claude C | S4a CI quick wins (code phase) | `.github/workflows/test.yml`, `tests/test_ci_workflows.py` | nothing |
| Claude D | S8 reproduction only (no edits): F-B23-25 and F-B23-13 in a browser, with screenshots | nothing tracked | nothing |

- **Bookkeeping, until S3 lands:** the PRs from lanes A, B and C each still carry a PLAYBOOK entry, so they
  merge one at a time and each later PR merges `main` first, as today.
- **Gemini's workstream:** its PRs follow the same bookkeeping rule: each carries its own PLAYBOOK entry,
  merges `main` first, and merges only on the owner's word.
- **The worktree guard:** the commit that adds this spec records Batch 23's hold in Section 3, so WT003 no
  longer fires on the lane branches (2.3).

## 7. Onboarding prompt for Gemini

The prompt lives in its own file, so it can be pasted as is:
`docs/superpowers/specs/2026-12-04-gemini-onboarding.md`. It carries the rules verbatim, because Gemini
has no hooks and no typed agents.

## 6. Verification, after approval

- Commit this assessment as `docs/superpowers/specs/2026-12-04-backlog-assessment-design.md`, carrying a dated
  Section 4 entry (today's rule).
- Each of Claude's sub-projects gets its plan from an sdd-implementer docs task, a brief review, then dispatch
  and landing under `C:/ssw/tools/docs/WORKFLOW.md`. Gemini's workstream (S6) runs under its own process (R8,
  section 7).
- Gates are scoped to what changed.
- The CI watcher runs after every push.
- Merges need the owner's go-ahead per PR.
- A hands-on check on the live app follows S1 and S8.
