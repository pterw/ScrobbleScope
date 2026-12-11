<!-- DOCSYNC:ARCHIVE-PAGE v1 -->
# PLAYBOOK_EXECUTION_LOG_ARCHIVE -- page 0039

### 2026-12-05 - Plan S2: record execution of Tasks 1 through 6

Side task, no batch tag, branch `docs/s2-readme-diagrams`: fills the
`## Execution record` table in
`docs/superpowers/plans/2026-12-05-s2-docs-and-root-hygiene.md` with the
commit SHAs, dates, and gate results for T1 (`2f8129ed`), T2 (`8519860d`,
with viewport addendum `67757269`), T5 (`f27ec8fc`), T3 (`3d206a43`), T4
(`1dbdfdd0`), and T6 (`437a8adc`). Leaves the `Pull request` row blank and
holds push, PR creation, and branch cleanup for owner review.

Deviations: none.

Validation: docs only. `pytest -q` -- **3136 passed**; `pre-commit run
--all-files` and `doc_state_sync.py --check` pass.

### 2026-12-05 - Plan S2 Task 6: clear merged side tasks and record work order outcomes

Side task, no batch tag, branch `docs/s2-readme-diagrams`: updates
`docs/agents/PLAYBOOK.md` Sections 2 and 3 and `.claude/SESSION_CONTEXT.md`
Section 1. Section 2 notes that a held batch may be passed by side tasks and
that S5b opens as Batch 24 later. Section 3 removes five merged side-task
bullets (PRs #283, #284, #285, #286, and #291, whose facts remain in
`docs/logarchive/`, `docs/superpowers/`, and `docs/agents/FINDINGS.md`), adds
one-line outcomes for S0 (#303), S4a (#304), S1 (#307), S6 (#296-#302 and
#305), and S2 (`docs/s2-readme-diagrams`), and records in the Batch 23 hold
bullet that `BATCH23_DEFINITION.md:273` must cite `docs/DEVELOPMENT.md`,
`docs/DEPLOY.md`, `.github/CONTRIBUTING.md`, and `.github/CODE_OF_CONDUCT.md`
before Batch 23 is un-held so DOC001 passes. `.claude/SESSION_CONTEXT.md`
Section 1's `Batch 23 status` row mirrors those outcomes and un-hold notes.

Deviations: none.

Validation: docs only. `pytest -q` -- **3136 passed**; `pre-commit run
--all-files` and `doc_state_sync.py --check` pass.

### 2026-12-05 - Plan S2 Task 4: rewrite README with security notes and screenshot links

Side task, no batch tag, branch `docs/s2-readme-diagrams`: applies PR #292's
centred header, grouping overview (`10` track plays and `3` unique tracks),
and two-column screenshot table to `README.md` while keeping T1's moved paths
(`docs/DEPLOY.md`, `docs/DEVELOPMENT.md`, `.github/CONTRIBUTING.md`,
`.github/CODE_OF_CONDUCT.md`), links each `width="400"` cell to its full-size
2x PNG, replaces `docs/images/listening_light_export.jpg` with
`docs/images/listening_light_export.png` (removing the `.jpg`), adds the
owner's `## API credential management` and `## Security and data handling`
sections with the Spotify circuit-breaker and 30-day cache-expiry wording
updates, and corrects the `lastfm_refused` startup refusal, 365-day
`original_release_cache` TTL, and per-loop rate limiter descriptions.

Deviations: none.

Validation: docs only. `pytest -q` -- **3136 passed**; `pre-commit run
--all-files` and `doc_state_sync.py --check` pass.

### 2026-12-05 - Restore the control-plane narrative and cost breakdown in `docs/DEVELOPMENT.md`

Side task, no batch tag, branch `docs/s2-readme-diagrams` (plan
`docs/superpowers/plans/2026-12-05-s2-docs-and-root-hygiene.md`, Task 3):
adds "How agents and tools keep this repository on track" to
`docs/DEVELOPMENT.md` after the tool walkthroughs, preserving contributor
setup, run, test, and tool sections while linking
`docs/architecture/documentation-tooling.md` for the DOC catalogue without
restating a DOC table. Captures the pre-rewrite rationale from `3ca1f53b`,
the owner's 2026-12-05 account (attributed), measured control-plane vs.
application line counts (10,666 lines across docsync and the worktree guard
plus 14,044 lines in the frontend gate against 9,450 application lines, plus
21,618 lines of tooling tests), subsystem notes, four archive findings
(`F-WORKTREE-1`, `F-WORKTREE-5`, `F-DOCSYNC-11`, `F-DOCSYNC-15`),
`font-kit-studio` reuse, and the deferred extraction plans as unscheduled
future work.

Deviations: on Windows, `facts.py` bare `bash` hit `System32\bash.exe`;
verified all 14 `N lines (<command>)` entries, 7 commit SHAs, and 17 PR
numbers via `shutil.which("bash")` targeting Git Bash (`measured=14, bad=0`).

Validation: docs only. `pytest -q` -- **3136 passed**; `linkcheck.py`,
`facts.py`, `doc_state_sync.py --check`, and `pre-commit run --all-files`
pass.

### 2026-12-05 - Update architecture runtime and sequence diagrams

Side task, no batch tag (Plan S2 Task 5): updates `docs/architecture/runtime-system.md`,
`docs/architecture/heatmap-sequence.md`, `docs/architecture/top-albums-sequence.md`,
and `docs/ARCHITECTURE.md` against the current tree. Adds `routes/precheck.py`,
`routes/admission.py`, provider limiters (`utils.py` `get_*_limiter`), missing
route nodes (`/heatmap_data`, `/csrf-token`, and the five POST handlers), and
missing module edges (`Album --> Enrichment`, `Enrichment --> Domain`) in
`runtime-system.md`; adds the `Verdict.REFUSED` (`lastfm_refused`, HTTP 503,
non-retryable) precheck branch and limiter call to both sequence diagrams;
adds the conditional `/csrf-token` retry on `csrf_invalid` and client notes
for the streamgraph halo, play-rank colours, and dismissible `#stream-panel`
in `heatmap-sequence.md`; and refreshes `docs/ARCHITECTURE.md` verification
date to `2026-12-05` while noting three un-drawn `frontend-gate` slice edges
in untouched `docs/architecture/documentation-tooling.md`.

Deviations: none.

Validation: docs only. `pytest -q` -- **3136 passed**; `pre-commit run --all-files`
and `doc_state_sync.py --check` pass.

### 2026-12-05 - Plan S2 Task 2: recapture README screenshots at 2x resolution

Side task, no batch tag, branch `docs/s2-readme-diagrams`: recaptures
`docs/images/loading_light_albums.png` (1660x1074, clip W=830 at 830 px),
`docs/images/results_light_top_albums.png` (2048x1962, clip W=1024 at
1024 px per addendum `677572692c0e06c67b1b8212f71e18041e505876` so
`lg:grid-cols-12` places Artist Spotlight beside the leaderboard), and
`docs/images/unmatched_light_reasons.png` (2560x1632, clip W=1280 at
1280 px per the same addendum so two reason panels render side by side)
in Playwright Firefox (`firefox-1538`, light theme, `device_scale_factor=2`)
from `flounder14` (2025, default thresholds), and adds
`docs/images/listening_light_export.png` (1648x1112, clip W=824 at
1024 px so the streamgraph renders). All four are uncompressed browser PNGs
with IHDR width `2W >= 1280`; `docs/images/listening_light_export.jpg`
stays untouched until T4.

Deviations: headless capture set `ignore_https_errors=True` and `NO_PROXY`
for loopback so Typekit fonts and Spotify artwork loaded through the local
sandbox proxy.

Validation: `pytest -q` -- **3136 passed**; `pre-commit run --all-files` and
`doc_state_sync.py --check` pass.

### 2026-12-05 - Plan S2 addendum: resolve Task 2 screenshot viewport breakpoints

Side task, no batch tag, branch `docs/s2-readme-diagrams`: amends
`docs/superpowers/plans/2026-12-05-s2-docs-and-root-hygiene.md` (Task 2 and
Task 4 Screenshot rules, Task 2 capture steps, and an Addendum section) after
Task 2's initial `830 px` capture revealed that `lg:grid-cols-12`
(`templates/results.html:133`, `static/css/tailwind.css:1982`,
`static/css/results.css:40`) requires `1024 px` for Artist Spotlight to render
beside the Top Albums table, and `static/css/unmatched.css:36` requires
`1280 px` for two reason panels side by side. Extends Listening's breakpoint
pattern to Results (`1024 px`, `640 <= W <= 1024`) and Unmatched (`1280 px`,
`640 <= W <= 1280`) while keeping `device_scale_factor=2`, uncompressed PNG,
`IHDR width >= 1280`, and README `width="400"` unchanged.

Deviations: none.

Validation: docs only. `pytest -q` -- **3136 passed**; `pre-commit run
--all-files` and `doc_state_sync.py --check` pass.

### 2026-12-05 - Move the contributor and deploy guides out of the repository root

Side task, no batch tag, branch `docs/s2-readme-diagrams` (plan
`docs/superpowers/plans/2026-12-05-s2-docs-and-root-hygiene.md`, Task 1):
moves `CONTRIBUTING.md` and `CODE_OF_CONDUCT.md` into `.github/`, and moves
`DEPLOY.md` and `DEVELOPMENT.md` into `docs/`. Live citations and relative
links were repointed across `AGENTS.md`, `README.md`, `docs/AGENT_DOC_MAP.md`,
`docs/architecture/runtime-system.md`, `fly.toml`, `docs/DEVELOPMENT.md`, and
`.github/CONTRIBUTING.md`. O-S2-3 supersedes the root list in
`BATCH23_DEFINITION.md` Root cleanup (line 273) for these four files; that
definition is not edited (owner ruling O-S2-6). Moved files:
`docs/DEVELOPMENT.md`, `docs/DEPLOY.md`, `.github/CONTRIBUTING.md`, and
`.github/CODE_OF_CONDUCT.md`.

Deviations: none.

Validation: docs only. `pytest -q` -- **3136 passed**; `linkcheck.py`,
`doc_state_sync.py --check`, and `pre-commit run --all-files` pass.

### 2026-12-05 - Plan S2: fix rounds 3 and 4 after the outside reads

Side task, no batch tag, branch `docs/s2-readme-diagrams`: amends the plan
`docs/superpowers/plans/2026-12-05-s2-docs-and-root-hygiene.md` after two
outside reads (Codex, 22 findings; DeepSeek, a citation fact-check) and a
re-review, each row verified first. Every commit runs the full AGENTS.md
procedure (`pytest -q`, `pre-commit run --all-files`, `--check`); the
post-landing gate-runner stays scoped. Acceptance searches exclude this
plan and dated entries. `/csrf-token` is drawn only as the Listening retry
after `csrf_invalid`. Frozen subjects fit 72 characters. The
execution-record commit carries its own entry. The Gemini route runs
Antigravity Orchestrator mode (owner ruling O-S2-7): briefs built with a
stated header, worktrees `C:/ssw/g<N>` whose patches carry new files, only
the orchestrator lands, and it stops after each wave until Claude's
reviews pass (AGENTS.md step 7). Rows judged not defects are recorded in
Settled 12-16.

Deviations: fix round 3 replaced two identical plan lines with a scripted
string replace instead of the Edit tool; the result was asserted twice.

Validation: docs only. `pytest -q` -- **3136 passed**; `pre-commit run
--all-files` and `doc_state_sync.py --check` pass.

### 2026-12-05 - Plan S2: documentation accuracy and root hygiene

Side task, no batch tag, branch `docs/s2-readme-diagrams`: adds the plan
`docs/superpowers/plans/2026-12-05-s2-docs-and-root-hygiene.md` for the work
order's S2 card, widened by the owner on 2026-12-05. It covers README prose
and the owner's two security sections, higher-resolution screenshots, the
architecture diagrams, the control-plane story in `docs/DEVELOPMENT.md`,
moving four root documents (`CONTRIBUTING.md` and `CODE_OF_CONDUCT.md` to
`.github/`, `DEPLOY.md` and `DEVELOPMENT.md` to `docs/`) and PLAYBOOK
bookkeeping. A docs task wrote the plan; one review and two fix rounds
followed. Every task carries checkbox steps, its own acceptance commands and
a route for a harness other than Claude, so any agent can finish it. Two
outside reads come before execution, which runs in a fresh session.

Deviations: none.

Validation: docs only. `doc_state_sync.py --check` and pre-commit pass; the
suite was not re-run for a plan (**3136 passed** at session start on
`2a19317b`).

### 2026-12-05 - Drop per-loop limiters whose event loop has closed

Side task, no batch tag, branch `fix/s1-lastfm-call-path` (Codex P2 on
PR #307, landed as `c3c4623f`): aiolimiter 1.2.1 stores the running loop on
each limiter, so the four weak-keyed per-loop limiter tables in
`scrobblescope/utils.py` never released a closed loop. Measured before the
fix: 50 short-lived loops that each acquired the Last.fm limiter left 50
entries. Before S1 this leaked one limiter per job loop; S1's throttled
prechecks run on a fresh loop each, so every uncached username check added
one. The tables are now plain dicts and `_get_loop_limiter` drops entries
whose loop is closed before each lookup, under the existing lock; the
cross-thread throttles are unchanged. `tests/services/test_lastfm_service.py`
pins that closed loops are dropped while open loops, running or not, keep
their limiter. The `get_lastfm_limiter` docstring no longer claims the
weak keys released anything.

Deviations: a change to `scrobblescope/utils.py` code beyond S1's docstring
edit, taken because S1 made the leak grow with every validation.

Validation: `pytest -q` -- **3136 passed** (3135 plus one case; the landing
gate-runner runs the scoped gates).

### 2026-12-05 - Send every Last.fm call through one throttled path

Side task, no batch tag, branch `fix/s1-lastfm-call-path` (plan
`docs/superpowers/plans/2026-12-04-s1-lastfm-call-path.md`, Task 2, landed as
`a28dd8d5`; closes #294): `scrobblescope/lastfm.py` builds every request in
`_lastfm_request` and sends every uncached one through `_call_lastfm` under
`get_lastfm_limiter()`, so the prechecks are throttled with the jobs; a
cache hit takes no limiter and is never stored again. The body's error
number decides the outcome before the HTTP status: 33, 10 and 26 are a
refusal (`lastfm_refused`, not retried), 29 and HTTP 429 are rate
limiting (a page-1 exhaustion ends the job as `lastfm_rate_limited`; the
prechecks never wait on `Retry-After`), and an unexpected number logs at
ERROR with the status and the number, never the key or the username. The
`get_lastfm_limiter` docstring says the 10/s default is a measured
instantaneous cap and that nothing enforces the ToS five-minute average.
`tests/services/test_lastfm_service.py` and `tests/test_lastfm_job_results.py`
pin the outcome tables. Plan Task 2 boxes ticked.

Deviations: none beyond those the task review accepted (two tests merged
into the answer matrix, one renamed).

Validation: `pytest -q` -- **3221 passed** (3185 plus 36 cases; the landing
gate-runner runs the scoped gates).

### 2026-12-05 - Map every precheck verdict in every route

Side task, no batch tag, branch `fix/s1-lastfm-call-path` (plan
`docs/superpowers/plans/2026-12-04-s1-lastfm-call-path.md`, Task 3, landed as
`df9daf2f`; plan boxes and the pin moved in `e45c56a3`, whose message
promised this entry): `/validate_user` (`routes/api.py`), the album form
(`routes/album_flow.py`) and the heatmap start (`routes/heatmap_flow.py`)
now name `PUBLIC`, `MISSING`, `PRIVATE` and `REFUSED` and answer any other
verdict with the retryable 503, so a verdict a route does not know can no
longer reach "valid", "private" or an admitted job. `REFUSED` answers a 503
with the `lastfm_refused` message, not retryable, and starts nothing.
README, DEPLOY and `.env.example` say the key owner needs Last.fm Pro while
visitors use free accounts. `tests/test_precheck_routes.py` gains the two
refused rows on each route and a stand-in-verdict test; its existing rows
are unchanged.

Deviations: the entry lands one commit after the bookkeeping it describes.

Validation: `pytest -q` -- **3185 passed** (3176 plus nine route cases; the
landing gate-runner runs the scoped gates).

### 2026-12-05 - Pin the unavailable verdict and fix the precheck docstring

Side task, no batch tag, branch `fix/s1-lastfm-call-path` (plan
`docs/superpowers/plans/2026-12-04-s1-lastfm-call-path.md`, Task 1 review
fix round 1): the `check_lastfm_user` docstring now says a refused
`ProviderError` gives `REFUSED` and every other lookup failure gives
`UNAVAILABLE`. `tests/test_precheck.py` gains one row sending
`ProviderError("lastfm", "unavailable")` through the pre-check (green at
BASE, red when "unavailable" is read as refused) and drops a tautological
enum assert. The review's Minor about pinning the `log_failure` call is
not fixed, by controller ruling (it would be a mock-call-only test).
Validation: `pytest -q` -- **3176 passed** (the `[test_count]` pin).

### 2026-12-05 - Add the refused Last.fm verdict and its error code

Side task, no batch tag, branch `fix/s1-lastfm-call-path` (plan
`docs/superpowers/plans/2026-12-04-s1-lastfm-call-path.md`, Task 1): adds
the `lastfm_refused` entry to `ERROR_CODES` in `scrobblescope/errors.py`,
names the `refused` kind in the `ProviderError` docstring, and adds
`Verdict.REFUSED` and `REFUSED_MESSAGE` to `scrobblescope/routes/precheck.py`.
`check_lastfm_user` answers `REFUSED` when either lookup raises
`ProviderError("lastfm", "refused")`; any other `ProviderError` stays
`UNAVAILABLE`. Nothing raises that kind yet, so live behaviour is unchanged;
Tasks 2 and 3 build on this frozen code and verdict. Two parametrized tests
in `tests/test_precheck.py` (6 cases) were shown red at BASE, then green.

### 2026-12-05 - Plan the S1 Last.fm call path

Side task, no batch tag, branch `fix/s1-lastfm-call-path` (work order
`docs/superpowers/specs/2026-12-04-backlog-assessment-design.md`, card S1;
closes #293 and #294 when it lands): adds the reviewed plan
`docs/superpowers/plans/2026-12-04-s1-lastfm-call-path.md`. Task 1 freezes
the `lastfm_refused` error code (message as the owner accepted it) and the
`REFUSED` precheck verdict; Task 2 routes every Last.fm request through one
private call path that takes the limiter and classifies the body's error
number per the card's outcome tables; Task 3 makes every route map every
verdict and states in README, DEPLOY and `.env.example` that the key owner
needs Last.fm Pro. Docs only; the plan is the branch's first commit.

Deviations: none.

Validation: `pytest -q` -- **3169 passed** (the `[test_count]` pin; the suite
was not re-run, docs only).

### 2026-12-05 - Cancel superseded PR runs and report every checks failure

Side task, no batch tag, branch `ci/s4a-quick-wins` (plan
`docs/superpowers/plans/2026-12-04-s4a-ci-quick-wins.md`, Task 1, landed as
`8a7763e7`): `.github/workflows/test.yml` gains a workflow-level
`concurrency` group keyed by pull request number for `pull_request` events
and by run id otherwise, with `cancel-in-progress` only for pull requests,
so a newer push cancels the superseded run and a run on `main` is never
cancelled or queued. The four `checks` steps after "Run pre-commit checks"
run under `if: ${{ !cancelled() }}`, so a lint failure no longer hides the
test results; `quality-gate` keeps `if: always()`.
`tests/test_ci_workflows.py` pins the group keys, the pull-request-only
cancel, the guard on every step after pre-commit, and that the aggregator
still runs after a cancel. Plan Task 1 boxes ticked; acceptance (a) and (b)
wait on the pull request's CI.

Deviations: none.

Validation: `pytest -q` -- **3174 passed** (3169 plus the five new cases in
`tests/test_ci_workflows.py`; the landing gate-runner runs the scoped gates).
