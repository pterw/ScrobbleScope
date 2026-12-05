# ScrobbleScope Execution Playbook

Date: 2026-02-22
Purpose: Single source of truth for work sequencing and execution history.
Rules for agent behaviour live in `AGENTS.md`; current-state snapshot in
`.claude/SESSION_CONTEXT.md`.

## 1. Why this document exists

- Provide a single source of truth for work sequencing.
- Enable continuation by another agent with minimal context loss.
- Prevent risky refactor-first changes before parity tests exist.

**Implementation principles:**
1. Approval tests before structural refactor.
2. No behavior-breaking refactors without parity checks.
3. Add observability before optimization where possible.
4. Keep changes batch-scoped and reversible.
5. Keep security-safe rendering (`tojson`, escaping) as baseline.

---

## 2. Batch order (strict sequence)

Completed batch definitions are archived individually under `docs/history/`.

### Batch index (completed batches archived; the active batch, if any, is listed last)

| Batch | Title | Definition | Log |
|-------|-------|------------|-----|
| 0 | Baseline freeze + approval parity suite | `docs/history/definitions/BATCH0_DEFINITION.md` | -- |
| 1 | Proper upstream failure state + retry UX | `docs/history/definitions/BATCH1_DEFINITION.md` | -- |
| 2 | Personalized minimum listening year | `docs/history/definitions/BATCH2_DEFINITION.md` | -- |
| 3 | Remove nested thread pattern | `docs/history/definitions/BATCH3_DEFINITION.md` | `docs/history/logs/BATCH3_LOG.md` |
| 4 | Expand test coverage significantly | `docs/history/definitions/BATCH4_DEFINITION.md` | `docs/history/logs/BATCH4_LOG.md` |
| 5 | Docstring + comment normalization | `docs/history/definitions/BATCH5_DEFINITION.md` | `docs/history/logs/BATCH5_LOG.md` |
| 6 | Frontend refinement/tweaks | `docs/history/definitions/BATCH6_DEFINITION.md` | `docs/history/logs/BATCH6_LOG.md` |
| 7 | Persistent metadata layer (Postgres) | `docs/history/definitions/BATCH7_DEFINITION.md` | `docs/history/logs/BATCH7_LOG.md` |
| 8 | Modular refactor (app factory + blueprints) | `docs/history/definitions/BATCH8_DEFINITION.md` | `docs/history/logs/BATCH8_LOG.md` |
| 9 | Audit remediation (WP-1 through WP-8) | `docs/history/definitions/BATCH9_DEFINITION.md` | `docs/history/logs/BATCH9_LOG.md` |
| 10 | Gemini audit remediation (WP-1 through WP-9) | `docs/history/definitions/BATCH10_DEFINITION_2026-02-21.md` | `docs/history/logs/BATCH10_LOG.md` |
| 11 | Gemini Priority 2 audit remediation (SoC, DRY, architecture) | `docs/history/definitions/BATCH11_DEFINITION.md` | `docs/history/logs/BATCH11_LOG.md` |
| 12 | Polish and observability (CSS, formatting, SoC, progress) | `docs/history/definitions/BATCH12_DEFINITION.md` | `docs/history/logs/BATCH12_LOG.md` |
| 13 | Internal decomposition and coverage hardening | `docs/history/definitions/BATCH13_DEFINITION.md` | `docs/history/logs/BATCH13_LOG.md` |
| 14 | Doc hygiene (archive restructure, docsync package, per-batch routing) | `docs/history/definitions/BATCH14_DEFINITION.md` | `docs/history/logs/BATCH14_LOG.md` |
| 15 | Alignment, hardening, and handoff | `docs/history/definitions/BATCH15_DEFINITION.md` | `docs/history/logs/BATCH15_LOG.md` |
| 16 | Script hygiene, local dev hardening, and integration testing | `docs/history/definitions/BATCH16_DEFINITION.md` | `docs/history/logs/BATCH16_LOG.md` |
| 17 | Agent bootstrap hardening, CI/CD improvements, and dep pinning | `docs/history/definitions/BATCH17_DEFINITION.md` | `docs/history/logs/BATCH17_LOG.md` |
| 18 | Scrobble heatmap -- iteration 1 | `docs/history/definitions/BATCH18_DEFINITION.md` | `docs/history/logs/BATCH18_LOG.md` |
| 19 | Heatmap polish -- frame, KPIs, mobile layout | `docs/history/definitions/BATCH19_DEFINITION.md` | `docs/history/logs/BATCH19_LOG.md` |
| 20 | File-hygiene + docs methodology refresh | `docs/history/definitions/BATCH20_DEFINITION.md` | `docs/history/logs/BATCH20_LOG.md` |
| 21 | UI overhaul -- Tailwind + daisyUI migration | `docs/history/definitions/BATCH21_DEFINITION.md` | `docs/history/logs/BATCH21_LOG.md` |
| 22 | Enrichment providers and original release years | `docs/history/definitions/BATCH22_DEFINITION.md` | `docs/history/logs/BATCH22_LOG.md` |
| 23 | Spotify Extended Streaming History import | `BATCH23_DEFINITION.md` | on hold -- Section 4 |

A batch's close-out entry sits in its per-batch log only when the heading
carried a `(Batch N WP-X)` tag (as Batch 18's did). Close-outs tagged
`(Batch N close-out)` are not parser-recognized and were routed to the
monolith archive instead -- Batches 19 and 20 are the current examples.
See FINDINGS F-DOCSYNC-3.

### Open decisions (owner confirmation needed)

1. Persistent store choice: Postgres only or Postgres + Redis.
2. Retry UX policy: immediate retry button only, or retry + cooldown messaging.
3. Error copy style and user-facing tone for upstream failures.

---

## 3. Active batch + next action

- **README and DEVELOPMENT rewrite side task (owner, 2026-10-31):** branch
  `docs/readme-development-rewrite`, cut from the docsync PR head
  `bde173bf`. The plan is
  `docs/superpowers/plans/2026-10-31-readme-development-rewrite.md`: a facts
  file, refreshed screenshots and a dated cache measurement first, then the
  two rewrites as parallel code phases landed one after the other. The README
  rewrite has landed with four new screenshots, and the DEVELOPMENT rewrite
  has landed too; the pull request follows.

- **CI parallel-jobs side task (owner, 2026-10-31):** PR #285, branch
  `ci/parallel-jobs`, cut from `main` at `7f85bade`. It splits the single CI
  job into `changes`, `checks` and `browser` jobs plus a `quality-gate`
  aggregator that keeps the required check's name, and skips the browser job
  when a pull request changes only documentation. The plan
  `docs/superpowers/plans/2026-10-31-ci-parallel-jobs.md` is executed and its
  Execution record holds the CI evidence (four jobs green, 5 min 32 s). The
  post-merge check (b2) is done: on docs-only PR #287, `browser` was skipped
  and `quality-gate` succeeded (run 41227913325, 1 min 51 s). The findings
  triage follows this PR.

- **Archive pagination side task:** Complete and merged as PR #284, merge
  commit `7f85bade`. The four archives past the page target are indexes with
  numbered pages. F-B23-35 (page manifests are never checked) is ranked in
  the findings triage.

- **Deezer busy-service side task (owner, 2026-10-31):** branch
  `fix/deezer-service-busy`. A DeepSeek patch, approved by a typed review;
  it closes F-B23-37 (a Deezer HTTP 200 body of error code 700 is retried
  and raised as `deezer_unavailable`, not read as "no match"). The findings
  triage comes next.

- **UI audit Minors side task:** Complete and merged as PR #283, merge commit
  `fe2de3f7`. The spec is
  `docs/superpowers/specs/2026-10-31-ui-audit-minors-design.md` and the
  execution record is in `docs/superpowers/plans/2026-10-31-ui-audit-minors.md`.

- **Spotify artist ID side task:** Complete and merged as PR #282, merge
  commit `708fb48b`; it closed F-B23-33 (a malformed artist ID no longer
  reaches the Spotify artists URL).

- **Weekly chart geometry side task:** Complete and merged as PR #281, merge
  commit `18a4242d`. The execution record is
  `docs/superpowers/plans/2026-10-30-weekly-chart-geometry.md`.

- **Listening view side task:** Complete and merged as PR #280, merge commit
  `c1ca5f18`. Independent F-SWE-8 work stays gated. The execution record is
  `docs/superpowers/plans/2026-10-28-streamgraph-context-halo.md`.

- **Batch 23 is on hold (owner ruling 2026-12-04).** Its definition stays at
  the repository root (`BATCH23_DEFINITION.md`, unchanged), and it resumes at
  its WP-0 close-out, described below. Nothing in Batch 23 runs until the
  owner lifts the hold. Side-task PRs branch from `main` and run the guard
  against its default base; the owner names the branch Batch 23 resumes on.
- **Next action:** the work order is
  `docs/superpowers/specs/2026-12-04-backlog-assessment-design.md`: the
  sub-projects in its section 4, started as the parallel lanes in its
  section 6a. Its PRs merge one at a time until its S3 (conflict-free log)
  lands.
- **Where Batch 23's WP-0 stands (for the resume):**
  Part A and Part B are complete. Part C continues through the three
  follow-on plans in the order recorded under "After this plan" in
  `docs/superpowers/plans/2026-09-23-batch23-wp0-reconcile-and-clear.md`:
  control-plane, frontend, then test infrastructure and dependencies.
  The control-plane plan is written and reviewed:
  `docs/superpowers/plans/2026-09-25-batch23-wp0-control-plane.md`. Its eight
  tasks are all complete (Task 7 landed `8cf5fd4`..`c39da3c`). The frontend
  and test-infrastructure/dependencies plans are now written and reviewed:
  `docs/superpowers/plans/2026-09-26-batch23-wp0-frontend.md` and
  `docs/superpowers/plans/2026-09-26-batch23-wp0-test-infra-deps.md`. The
  frontend plan and the test-infrastructure/dependencies plan are both fully
  executed (every task in each has landed). The three plans' carried items
  are closed out, and their final code review of the whole branch ran on
  2026-09-27; its one fix wave has landed and passed a scoped re-review
  (see Section 4). The WP-0 close-out below is what remains of WP-0. The
  definition owns WP-0 scope and acceptance; `docs/agents/FINDINGS.md`
  owns open finding status.
- **WP-0 close-out:** Re-review `e7e076b` independently, review the whole
  branch, verify Part C's listed findings member by member, and run the
  final gates in the definition. Then write one tagged `(Batch 23 WP-0)`
  Section 4 entry, carrying an explicit `**Status:** WP-0 complete` line
  (DOC007 requires it before the package reads done). Earlier WP-0 commits
  remain untagged by the owner's 2026-09-23 ruling in the definition. It runs
  after the tranche, before WP-1 (owner ruling 2026-10-22).
- **Before WP-1: a tranche of side-task PRs** (owner rulings 2026-10-20).
  Each is its own branch off `main` and its own PR, with atomic commits:
  the include-unmatched control, a documentation refresh (README,
  architecture diagrams), backend hygiene, UI consistency, and four of the
  architecture seams the 2026-09-30 review proposed -- the album request
  module, one album-metadata encoding, the statistics module, and
  normalized Last.fm scrobbles with one album aggregate. The include-unmatched
  control (PR #1) and backend hygiene (PR #2) are done. The album request module
  is done (PR #3, branch refactor/album-request-module, plan
  `docs/superpowers/plans/2026-10-20-album-request-module.md`); normalized
  Last.fm scrobbles with one album aggregate is done (PR #4, branch
  refactor/lastfm-scrobbles, plan
  `docs/superpowers/plans/2026-10-20-lastfm-scrobbles.md`); one album-metadata
  encoding is done (PR #5, branch refactor/metadata-encoding, plan
  `docs/superpowers/plans/2026-10-20-metadata-encoding.md`); the statistics
  module is done (PR #6, branch refactor/statistics-module, plan
  `docs/superpowers/plans/2026-10-20-statistics-module.md`). Job persistence
  waits: a database-backed job store would keep the database awake, which
  the hosting cost ceiling does not allow. The design is
  `docs/superpowers/specs/2026-10-20-pre-batch23-tranche-design.md` and the
  order is `docs/superpowers/plans/2026-10-20-pre-batch23-tranche.md`.
  PR #7, UI consistency, finished round 1 (plan
  `docs/superpowers/plans/2026-10-20-ui-consistency-round-1.md`); further rounds
  wait for the owner's screenshots, each with its own plan. A side-task PR of
  cheap fixes from the 2026-10-21 architecture review and the logging audit
  is done (branch `fix/pre-batch23-side-tasks`, plan
  `docs/superpowers/plans/2026-10-22-pre-batch23-side-tasks.md`), and so is a
  CI change that keeps Playwright's Ubuntu packages in the Actions cache
  (branch `ci/playwright-apt-cache`, plan
  `docs/superpowers/plans/2026-10-22-ci-playwright-apt-cache.md`). UI
  consistency round 2 is done (PR #268, branch `feat/ui-consistency-round-2`,
  plan `docs/superpowers/plans/2026-10-23-ui-consistency-round-2.md`). Its
  backlog runs now on `feat/ui-round-2-backlog`: the owner settles each item
  in a live session and the accepted changes landed as they were made (PR
  #269). All fourteen tasks of the plan
  `docs/superpowers/plans/2026-10-25-ui-round-2-backlog.md` have landed on
  the same branch (the documentation, the gates that hold the accepted
  changes, the F-B23-46 ranking rule and the stale-copy sweep), followed by a
  test consolidation under the owner's lean-suite ruling. PR #269 merged
  into `main` (merge commit `997f7584`) and is deployed. The album-matching,
  cache re-verification and MusicBrainz fixes are on `fix/album-matching`
  (PR #270, plan `docs/superpowers/plans/2026-10-25-album-matching.md`),
  based on `main`: every plan task has landed there and the six findings it
  files are closed. PR #270 merged into `main` (merge commit `4a2d2406`) and is deployed. The documentation refresh merges last.
- **Batch 23 close-out obligation:** WP-7 includes the deferred Batch 21
  frontend and accessibility audit; the batch cannot close without it.
- **What PR #245 ships (owner ruling 2026-09-29):** the WP-0 foundation and
  every fix from the three reviews, including the job module with its storage
  seam, typed provider failures and provider failure logs that carry no
  listener data. Moved to the follow-up PR: job persistence, the Last.fm
  scrobble seams, the album request module, one album-metadata encoding, the
  statistics module and the tooling package.
- **Architecture seams before the Spotify import (owner ruling 2026-09-29):**
  "If any seams from architechture deepening are worth doing now before
  further feeat implements, thats the time." The seams and the work package
  each one gates are in
  `docs/history/reports/architecture-review-20260930-0040.html`: a job
  module with a storage seam and typed provider failures, job persistence
  (gates WP-3), an album request module (gates WP-4), normalized Last.fm
  scrobbles with one typed album aggregate (gates WP-2), one album-metadata
  encoding (gates WP-3), a statistics module (gates WP-6), and provider
  failure logs that carry no listener data. Which of these #245 ships is
  in the "What PR #245 ships" bullet above; the rest wait for the follow-up
  PR.

---

## 4. Execution log (for agent handoff)

Keep only the active window here: current batch entries plus the latest 4
non-current operational logs. Older dated entries live on the numbered pages
listed by `docs/logarchive/PLAYBOOK_EXECUTION_LOG_ARCHIVE.md`; search the
`docs/logarchive/` directory, not that index.

**How to read dated entries:**
- Each heading `YYYY-MM-DD - ...` is a completion/addendum log.
- Untagged side-task history: the pages under `docs/logarchive/`.
- Tagged batch history: per-batch logs under `docs/history/logs/`.
- Batch scope/acceptance criteria: definitions under `docs/history/definitions/`.
- Current-batch boundaries are machine-managed (do not move entries manually):
  - `<!-- DOCSYNC:CURRENT-BATCH-START -->`
  - `<!-- DOCSYNC:CURRENT-BATCH-END -->

<!-- DOCSYNC:CURRENT-BATCH-START -->

<!-- DOCSYNC:CURRENT-BATCH-END -->

### 2026-12-04 - Tighten orchestrator and release-check tests (S6b)

Side task, no batch tag, branch `gemini/s6-orchestrator-pipeline`, stacked
on `gemini/s6-providers` (S6b Group 07 from the S6a audit of `866b4719`):
tightened `tests/services/test_finish_album_job.py`,
`tests/services/test_orchestrator_fetch_and_process.py`,
`tests/services/test_orchestrator_fetch_spotify.py`,
`tests/services/test_orchestrator_helpers.py`,
`tests/services/test_orchestrator_process_albums.py`, and
`tests/services/test_release_checks.py` (`tests/test_pipeline_integration.py`
unchanged, 100% keep; 244 -> 227 node IDs, -17). In
`test_finish_album_job.py`, removed duplicate
`test_the_albums_choice_reaches_the_enrichment_tail` and consolidated the
6-case `test_each_request_field_reaches_the_enrichment_tail` into one
full-tuple assertion `test_all_request_fields_reach_the_enrichment_tail`. In
`test_orchestrator_fetch_and_process.py`, merged the 4 pre-slice pipeline
tests into `test_fetch_and_process_preslice_behaviour`, folded phase-clear
checking from `test_fetch_and_process_lastfm_phase_callback` into
`test_fetch_and_process_passes_progress_cb_to_lastfm`, and folded
`release_job_slot` checks from `test_background_task_runs_single_event_loop`
and `test_background_task_releases_slot_on_exception` into
`test_background_task_runs_the_pipeline_with_the_job_records_parameters`
and `test_background_task_crash_publishes_internal_error`. In
`test_orchestrator_fetch_spotify.py`, removed duplicates
`test_run_spotify_search_phase_progress_stays_in_20_to_40_range` (guarded by
`test_fetch_spotify_misses_reports_search_progress`),
`test_one_answered_spotify_search_keeps_the_job_alive_when_deezer_has_nothing`
(guarded by
`test_a_mixed_zero_result_run_succeeds_and_each_album_keeps_its_own_reason`),
and `test_a_run_where_spotify_cannot_answer_any_search_still_fails_retryable`
(guarded by
`test_spotify_answering_no_search_and_deezer_matching_nothing_fails_retryable`
and `test_a_run_whose_every_detail_call_fails_publishes_spotify_unavailable`).
In `test_orchestrator_helpers.py`, kept
`test_get_user_friendly_reason_corrected_wording_covers_every_scope` (sole
coverage for `previous`/`decade`/`custom` branches), removed 2 duplicate
cases from `test_matches_release_criteria_parity_before_release_window`,
merged the 5 `_apply_pre_slice` tests into
`test_apply_pre_slice_caps_and_limits`, merged the 2 order-independence
tests into `test_apply_pre_slice_is_independent_of_input_order`, and folded
`test_classify_exception_to_error_code_spotify_rate_limited` and
`test_classify_exception_to_error_code_user_not_found` into
`test_classify_exception_to_error_code_typed_failures`. In
`test_orchestrator_process_albums.py`, removed duplicates
`test_process_albums_raises_when_no_token_and_deezer_also_fails` (guarded
by `test_process_albums_all_misses_token_failure_raises`) and
`test_process_albums_persists_a_spotify_row_through_the_contract` after
strengthening `test_process_albums_cache_miss_fetches_and_persists` with
full `AlbumMetadata` equality. In `test_release_checks.py`, consolidated
`test_window_end_per_release_scope` and
`test_window_end_returns_none_on_unusable_inputs` into
`test_window_end_parity_before_release_window` (dropping 1 duplicate row
and keeping 17 unique cases), folded order/confirmed/`moved_out` checks
from `test_run_release_checks_confirms_and_moves_out_without_dropping_results`
into `test_run_release_checks_records_the_date_behind_each_outcome`, and
merged the 2 enqueue skip-log tests into
`test_enqueue_release_check_logs_skip_reason`.

Deviations: none.

Validation: `pytest -q` -- **3111 passed** (through `with_browser_lock.py`
with `NO_PROXY=127.0.0.1,localhost` for loopback `serve_app`);
`pre-commit run --all-files` and `doc_state_sync.py --check` green. Next:
open the next S6b group PR once CI and Codex review complete.

### 2026-12-04 - Tighten provider service tests (S6b)

Side task, no batch tag, branch `gemini/s6-providers`, stacked on
`gemini/s6-cache-db-repos` (S6b Group 06 from the S6a audit of `866b4719`):
tightened `tests/services/test_deezer_service.py`,
`tests/services/test_enrichment.py`, `tests/services/test_lastfm_logic.py`,
`tests/services/test_musicbrainz_service.py`, and
`tests/services/test_spotify_service.py` (`tests/test_provider_fixtures.py`
unchanged, 100% keep; 191 -> 187 node IDs, -4). In
`test_deezer_service.py`, merged the null-title and missing-title-key track
skip checks into `test_fetch_deezer_album_skips_tracks_without_string_title`,
and merged HTTP 200 code 4 and HTTP 429 exhaustion checks into
`test_search_deezer_album_raises_rate_limited_when_throttled_every_attempt`.
In `test_enrichment.py`, merged the Deezer row URL checks into
`test_a_deezer_row_keeps_its_id_and_only_uses_a_stored_link` and removed
dataclass field constant pin `test_album_metadata_holds_album_facts_only`
(album-facts-only persistence guarded by
`test_a_stored_row_carries_no_listening_fact`). In `test_lastfm_logic.py`,
merged `test_fetch_top_albums_min_plays_filter` and
`test_fetch_top_albums_min_tracks_filter` into
`test_fetch_top_albums_excludes_albums_below_threshold`. In
`test_musicbrainz_service.py`, merged the Lucene query formatting tests into
`test_build_release_group_query`, merged the 4 candidate selection/score/
mismatch/empty tests into
`test_lookup_original_release_selects_matching_candidate`, merged the missing-
contact and disabled-flag tests into `test_lookup_disabled_makes_no_request`,
and removed duplicate
`test_lookup_raises_when_musicbrainz_stays_throttled_not_no_match` (guarded by
`test_exhausted_throttling_raises_and_caches_nothing[503-headers3-musicbrainz_unavailable]`).
In `test_spotify_service.py`, folded `test_search_returns_none_on_empty_results`
and `test_search_succeeds_on_first_try`'s `call_count == 1` check into
`test_search_accepts_only_an_exact_artist_and_title_match`, removed the
duplicate `Basspunk` self-titled case (guarded by the `audio stars` case),
and de-flaked `test_job_threads_can_share_the_token_state_dict_without_error`
against `FINDINGS.md` F-B23-47 by asserting non-None states and closed-loop
pruning on `_token_states` deterministically while strengthening
`test_a_finished_jobs_loop_is_released_by_the_next_token_fetch`.

Deviations: none.

Validation: `pytest -q` -- **3128 passed** (through `with_browser_lock.py`
with `NO_PROXY=127.0.0.1,localhost` for loopback `serve_app`);
`pre-commit run --all-files` and `doc_state_sync.py --check` green. Next:
open the next S6b group PR once CI and Codex review complete.

### 2026-12-04 - Tighten cache, DB, and testing script tests (S6b)

Side task, no batch tag, branch `gemini/s6-cache-db-repos`, stacked on
`gemini/s6-config-utils-worker-jobs` (S6b Group 05 from the S6a audit of
`866b4719`): tightened `tests/scripts/testing/test_concurrent_users_test.py`,
`tests/scripts/testing/test_smoke_cache_check.py`,
`tests/services/test_cache.py`, `tests/test_album_cache_parity.py`,
`tests/test_cache_schema.py`, `tests/test_init_db.py`, and
`tests/test_repositories.py` (87 -> 80 node IDs; -7). In
`test_concurrent_users_test.py`, removed vacuous
`test_concurrent_result_dataclass_fields` (fields exercised by
`test_run_thread_records_success` and `test_print_aggregate_counts`),
removed constant pin `test_build_parser_concurrency_default`, strengthened
`test_run_thread_records_success` to assert `thread_index`, `http_status`,
and `final_state`, and strengthened `test_main_launches_correct_thread_count`
as `test_main_runs_one_thread_and_session_per_worker_and_closes_all` to
verify Thread target/kwargs, per-worker Sessions, shared Barrier(3), and
start/join/close calls. In `test_smoke_cache_check.py`, merged the two
invalid loading-page error checks into
`test_submit_job_raises_on_invalid_loading_response`, merged the PASS and
INCONCLUSIVE verdict checks into
`test_main_reports_verdict_from_repeat_cache_hits`, and removed constant
pin `test_build_parser_defaults`. In `test_cache.py`, removed duplicate
`test_a_row_naming_no_provider_album_is_a_cache_miss` (guarded by
`test_a_stored_row_naming_no_provider_album_is_a_miss_not_an_album`),
removed wording pin `test_the_remediation_names_the_command_that_fixes_it`
(`init_db.py` in stale-schema warnings is guarded by
`test_lookup_reports_a_stale_schema_as_its_own_fault`), merged the Deezer
and Spotify upsert tests into
`test_batch_persist_metadata_writes_provider_columns`, and merged the
stale-schema SQLSTATE checks into
`test_schema_is_out_of_date_classifies_errors`. In
`test_album_cache_parity.py`, merged the Spotify and Deezer round-trip
parity tests into
`test_provider_album_is_stored_as_album_facts_and_repeat_search_matches_it`,
merged the no-DB and sleeping-DB tests into
`test_search_without_live_database_uses_providers_and_flags_cache_off`,
and removed duplicate
`test_the_connection_is_closed_once_when_the_search_succeeds` (guarded by
`test_a_search_costs_one_connection_and_a_fixed_statement_sequence`). In
`test_cache_schema.py`, consolidated the three `ALTER TABLE spotify_cache`
migration tests into `test_migrates_spotify_cache_for_multi_provider_rows`.
In `test_init_db.py`, merged `test_non_transient_error_fails_after_one_attempt`
and `test_sql_error_line_adds_sqlstate_never_the_message` into
`test_non_transient_error_fails_fast_without_leaking_message`. In
`test_repositories.py`, merged the unconfigured-connection tests into
`test_get_db_connection_returns_none_when_unconfigured`, merged the three
retry-exhaustion/timeout tests into
`test_get_db_connection_exhausts_attempts_and_returns_none`, and removed
duplicate `test_batch_lookup_metadata_parses_track_durations` (JSON
`track_durations` round-trip guarded by
`test_what_persist_writes_lookup_reads_back[spotify]`).

Deviations: none.

Validation: `pytest -q` -- **3132 passed** (through `with_browser_lock.py`
with `NO_PROXY=127.0.0.1,localhost` for loopback `serve_app`);
`pre-commit run --all-files` and `doc_state_sync.py --check` green. Next:
open the next S6b group PR once CI and Codex review complete.

### 2026-12-04 - Tighten config, utils, retry, worker, jobs, and admission tests (S6b)

Side task, no batch tag, branch `gemini/s6-config-utils-worker-jobs`,
stacked on `gemini/s6-domain-plays-stats` (S6b Group 02 from the S6a
audit of `866b4719`): tightened `tests/test_config.py`,
`tests/test_utils.py`, `tests/test_retry_with_semaphore.py`,
`tests/test_worker.py`, `tests/test_jobs.py`, and
`tests/test_admission.py` (`tests/test_idle_exit.py` unchanged, 100%
keep; 176 -> 165 tests). In `test_config.py`, merged the 4
`_positive_seconds` valid-input tests into
`test_positive_seconds_reads_valid_values`. In `test_utils.py`, folded
`test_format_seconds_mobile_negative_passes_through` into
`test_format_seconds_mobile` and dropped the redundant `16200` cases in
`test_format_seconds` and `test_format_seconds_mobile` (same branch as
`3661`). In `test_retry_with_semaphore.py`, removed duplicate
`test_respects_retry_after_from_inner` (guarded by
`test_retry_after_at_cap_sleeps_and_retries`), constant pin
`test_max_retry_after_default_is_30` (cap behaviour guarded by
`test_retry_after_above_cap_gives_up_without_sleeping` and
`test_retry_after_at_cap_sleeps_and_retries`), and the duplicate `("soon", 1)`
case in `test_parse_retry_after_never_raises`. In `test_worker.py`,
removed duplicates `test_acquire_job_slot_succeeds_when_capacity_available`
and `test_acquire_job_slot_fails_when_at_capacity` (guarded by
`test_release_job_slot_restores_capacity`) and merged
`test_new_thread_event_loop_selects_loop_by_platform` and
`test_run_coroutine_handles_run_failure`. In `test_jobs.py`, merged the
3 missing-job mutator checks into `test_missing_job_mutators_return_false`,
removed constant pin `test_the_five_bands_tile_the_bar_without_overlap`
(bands exercised via `test_report_phase_derives_the_percent_from_the_band`),
and removed duplicate
`test_fail_internal_error_replaces_results_and_is_not_retryable` (guarded
by `test_fail_sets_the_classified_fields`,
`test_fail_replaces_results_with_an_empty_list_and_clears_the_phase`, and
`test_heatmap_task_classifies_pipeline_crash[unhandled_crash]`). In
`test_admission.py`, removed duplicate
`test_a_thread_that_will_not_start_leaves_no_orphan_job` (guarded by
`test_a_real_thread_start_failure_frees_the_slot_once_and_removes_the_job`).

Deviations: none.

Validation: `pytest -q` -- **3139 passed** (through `with_browser_lock.py`
with `NO_PROXY=127.0.0.1,localhost` for loopback `serve_app`);
`pre-commit run --all-files` and `doc_state_sync.py --check` green. Next:
open the next S6b group PR once CI and Codex review complete.
