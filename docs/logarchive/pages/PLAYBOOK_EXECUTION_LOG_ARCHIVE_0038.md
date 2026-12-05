<!-- DOCSYNC:ARCHIVE-PAGE v1 -->
# PLAYBOOK_EXECUTION_LOG_ARCHIVE -- page 0038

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

### 2026-12-05 - Close the findings mirror, add issue forms and Dependabot

Side task, no batch tag, branch `chore/s0-housekeeping` (plan
`docs/superpowers/plans/2026-12-04-s0-housekeeping.md`, Task 1, landed as
`7732e9cf`): `AGENTS.md`, `docs/agents/issue-tracker.md` and
`docs/agents/global-rules.md` now say the GitHub `finding` issues are all
closed, each linking its F-ID record, instead of calling them a frozen
snapshot. `.github/ISSUE_TEMPLATE/` gains bug and feature forms (the bug
form warns against pasting keys and asks for no username) and a `config.yml`
that keeps blank issues explicit. `.github/dependabot.yml` updates the
workflow actions monthly with `chore(deps)` commit subjects; pip stays on
Dependabot security updates, which the owner turns on in settings. A
Dependabot pull request meets CI's path filter like any other; until S3
exempts bot pull requests the owner adds one commit with a side-task entry
to each (owner ruling). Plan Task 1 boxes ticked.

Deviations: none.

Validation: `pytest -q` -- **3169 passed** (the `[test_count]` pin; no test
reads a changed file, so the suite was not re-run).

### 2026-12-05 - Plan the S0 housekeeping

Side task, no batch tag, branch `chore/s0-housekeeping` (work order
`docs/superpowers/specs/2026-12-04-backlog-assessment-design.md`, card S0):
adds the reviewed plan
`docs/superpowers/plans/2026-12-04-s0-housekeeping.md`. The 40 open
`finding` issues and the five `[aw]` issues are already closed, each finding
with a link to its F-ID record. One task remains: the live rules say the
issue mirror is closed, the repository gains bug and feature issue forms, and
Dependabot keeps the workflow actions current monthly. Until S3 exempts bot
pull requests, the owner adds one commit with a side-task entry to each
Dependabot pull request (owner ruling). Docs only; the plan is the branch's
first commit.

Deviations: none.

Validation: `pytest -q` -- **3169 passed** (the `[test_count]` pin; the suite
was not re-run, docs only).

### 2026-12-05 - Sync clean execution-log archive from gemini/s6-templates-frontend (S6b)

Side task, no batch tag, branch `gemini/s6-routes-requests` (Codex review stack sync): merged clean execution-log archive from `gemini/s6-templates-frontend` and reconciled the non-current Section 4 entries without code or test edits.

Deviations: none.

Validation: `pytest -q` -- **3078 passed** (pinned count unchanged, docs-only archive sync); `pre-commit run --all-files` and `doc_state_sync.py --check` green. Next: continue bottom-up stack sync and verification.

### 2026-12-05 - Guard pre-check, capacity, and form refusal details (S6b)

Side task, no batch tag, branch `gemini/s6-routes-requests` (PR #305 audit
follow-up): synced `gemini/s6-templates-frontend` (`88320036`) and addressed
Codex outside-read audit gaps across four test modules. In
`tests/test_album_request_flow.py`, added
`test_a_pre_check_outage_refuses_retryably_and_starts_nothing` (checking no
slot, thread, or job starts on exists/privacy errors) and
`test_missing_or_private_user_refuses_with_200_and_starts_nothing`
(checking HTTP 200 copy, existence short-circuiting, privacy arg, and no
slot/thread/job). In `tests/test_routes.py`, added
`test_validate_user_rejects_missing_or_private_user_with_200` (HTTP 200,
valid=False, copy, short-circuit) and added `INDEX_HEADLINE`/no-config and
`error=True`/`retryable=True` checks to
`test_capacity_refusal_states_the_configured_cap`. In
`tests/test_request_flow_parity.py`, added the omitted-username case plus
`id="index-grid"` and no `window.SCROBBLE` checks to
`test_an_unusable_name_or_year_is_refused_before_any_lookup`. In
`tests/test_album_request.py`, added a duplicate-free check on
`FORM_FIELDS`.

Deviations: per owner runtime instruction, validated locally with focused
tests on the edited group (`tests/test_album_request.py`,
`tests/test_album_request_flow.py`, `tests/test_request_flow_parity.py`,
`tests/test_routes.py`) rather than re-running Playwright/browser tests
locally; full suite runs in CI.

Validation: `pytest -q` -- **3078 passed** (3078 collected via `--collect-only`; focused group tests ran 283/283 green); `pre-commit run --all-files` and `doc_state_sync.py --check` green. Next: verify CI, Codacy, and `@codex review` across all 8 stacked S6b PRs (#296-#302, #305).

### 2026-12-05 - Lean route, request-flow, and app-factory tests (S6b)

Side task, no batch tag, branch `gemini/s6-routes-requests`, stacked on
`gemini/s6-templates-frontend` (S6b Group 03, final group of the S6a audit
of `866b4719`): tightened `tests/test_album_request_flow.py`,
`tests/test_app_factory.py`, `tests/test_loading_retry_contract.py`,
`tests/test_request_flow_parity.py`, and `tests/test_routes.py`
(`tests/test_album_request.py` unchanged, 100% keep; 320 -> 293 node IDs,
-27). Removed pre-check, failure-logging, capacity, form-validation,
CSRF, provider-attribution, and scrobbles-total duplicates already guarded
by `tests/test_precheck_routes.py`, `tests/test_request_flow_parity.py`,
`tests/services/test_failure_logging.py`, or sibling `test_routes.py`
tests (-25 across `test_album_request_flow.py`, `test_request_flow_parity.py`,
and `test_routes.py`), removed constant/wording pins
`test_route_fields_are_found` (-1) and
`test_results_links_to_the_unmatched_report_read_as_words_alone` (-1),
and consolidated 10 duplicate test families into parametrized tests across
`test_app_factory.py` (1) and `test_routes.py` (9). All 8 S6b test-module
groups are now complete.

Deviations: none.

Validation: `pytest -q` -- **3067 passed** (through `with_browser_lock.py`
with `NO_PROXY=127.0.0.1,localhost` for loopback `serve_app`);
`pre-commit run --all-files` and `doc_state_sync.py --check` green. Next:
owner review and merge of stacked S6b PRs #296-#302, #305 once final PR checks pass.

### 2026-12-05 - Sync clean execution-log archive from gemini/s6-orchestrator-pipeline (S6b)

Side task, no batch tag, branch `gemini/s6-templates-frontend` (Codex review stack sync): merged clean execution-log archive from `gemini/s6-orchestrator-pipeline` and reconciled the non-current Section 4 entries without code or test edits.

Deviations: none.

Validation: `pytest -q` -- **3098 passed** (pinned count unchanged, docs-only archive sync); `pre-commit run --all-files` and `doc_state_sync.py --check` green. Next: continue bottom-up stack sync and verification.

### 2026-12-05 - Guard top-to-first ArrowDown step in stream key target (S6b)

Side task, no batch tag, branch `gemini/s6-templates-frontend` (PR #302
audit follow-up): synced `gemini/s6-orchestrator-pipeline` (`e7d5eee9`) and
added `("ArrowDown", (0, 0), (0, 1))` to
`test_stream_key_target_moves_one_step_and_clamps_at_each_edge` in
`tests/frontend/test_heatmap_pure_functions.py` so top-to-first-layer entry
remains explicitly covered alongside edge clamping.

Deviations: per owner runtime instruction, validated locally with focused
tests on the edited group (`tests/frontend/test_heatmap_pure_functions.py`,
`tests/test_module_boundaries.py`, `tests/test_template_shell.py`,
`tests/frontend/test_results_ranking_agreement.py`,
`tests/test_design_snapshot.py`, `tests/test_requirements_split.py`)
rather than re-running Playwright/browser tests locally; full suite runs in CI.

Validation: `pytest -q` -- **3098 passed** (3098 collected via `--collect-only`; focused group tests ran 141/141 green); `pre-commit run --all-files` and `doc_state_sync.py --check` green. Next: sync stack PR #305 and address its audit gaps.

### 2026-12-05 - Lean template, boundary, and heatmap pure tests (S6b)

Side task, no batch tag, branch `gemini/s6-templates-frontend`, stacked on
`gemini/s6-orchestrator-pipeline` (S6b Group 04 from the S6a audit of
`866b4719`): tightened `tests/frontend/test_heatmap_pure_functions.py`,
`tests/test_module_boundaries.py`, and `tests/test_template_shell.py`
(`tests/frontend/test_results_ranking_agreement.py`,
`tests/test_design_snapshot.py`, and `tests/test_requirements_split.py`
unchanged, 100% keep; 280 -> 263 node IDs, -17). In
`test_heatmap_pure_functions.py`, narrowed
`test_export_header_layout_columns` to unparametrized
`test_export_header_layout_falls_back_to_one_column_when_narrow` (dropping
duplicate 1280px and 340px cases already guarded by beside/stacked header
layout tests), removed duplicate `test_a_window_with_no_best_day_shows_no_date`
(guarded by `a_window_with_no_plays_has_no_best_day`), and removed
duplicate `test_stream_key_target_walks_from_the_top_down_to_the_last_layer`
(guarded by `test_stream_key_target_moves_one_step_and_clamps_at_each_edge`).
In `test_module_boundaries.py`, strengthened
`test_release_status_strings_are_the_ones_the_browser_compares` to check
`templates/results.html` wire strings and vocabulary distinctness instead of
self-referential constant pins. In `test_template_shell.py`, preserved all
`config/docsync.toml`-pinned `INDEX_TOKENS` checks, strengthened
`test_every_page_loads_exactly_one_framework_stylesheet` to require Tailwind
without Bootstrap so duplicate
`test_each_page_loads_the_framework_its_markup_is_written_for` (-8) could
be removed, removed the 5 `shell.css` source-text constant-pin tests (-5;
rendered header geometry and 3:1 divider contrast are gated by
`frontend_gate.py`), and merged the 2 album-key row rendering tests into
parametrized `test_results_row_renders_album_key_attribute`.

Deviations: none.

Validation: `pytest -q` -- **3094 passed** (through `with_browser_lock.py`
with `NO_PROXY=127.0.0.1,localhost` for loopback `serve_app`);
`pre-commit run --all-files` and `doc_state_sync.py --check` green. Next:
open the final S6b group PR once CI and Codex review complete.

### 2026-12-05 - Sync clean execution-log archive from gemini/s6-providers (S6b)

Side task, no batch tag, branch `gemini/s6-orchestrator-pipeline` (Codex review stack sync): merged clean execution-log archive from `gemini/s6-providers` and reconciled the non-current Section 4 entries without code or test edits.

Deviations: none.

Validation: `pytest -q` -- **3114 passed** (pinned count unchanged, docs-only archive sync); `pre-commit run --all-files` and `doc_state_sync.py --check` green. Next: continue bottom-up stack sync and verification.

### 2026-12-05 - Cover all-search outage tail and single-answer boundary (S6b)

Side task, no batch tag, branch `gemini/s6-orchestrator-pipeline` (PR #301
audit follow-up): synced `gemini/s6-providers` (`ef6b9eb8`) and
strengthened `tests/services/test_orchestrator_fetch_spotify.py` by
tightening `test_a_mixed_zero_result_run_succeeds_and_each_album_keeps_its_own_reason`
to the exact one-answered-search boundary (`A` clean, `B`/`C`/`D`
unanswered) and parametrizing
`test_a_run_where_spotify_answers_nothing_publishes_spotify_unavailable` over
both `all_searches` and `all_details` outages.

Deviations: none.

Validation: `pytest -q` -- **3114 passed** (`3114` collected via
`--collect-only`; focused `tests/services/test_orchestrator_fetch_spotify.py`
ran 38/38 green, full suite in CI); `pre-commit run --all-files` and
`doc_state_sync.py --check` green. Next: cascade to
`gemini/s6-templates-frontend`.

### 2026-12-05 - Sync clean execution-log archive from gemini/s6-cache-db-repos (S6b)

Side task, no batch tag, branch `gemini/s6-providers` (Codex review stack sync): merged clean execution-log archive from `gemini/s6-cache-db-repos` and reconciled the non-current Section 4 entries without code or test edits.

Deviations: none.

Validation: `pytest -q` -- **3130 passed** (pinned count unchanged, docs-only archive sync); `pre-commit run --all-files` and `doc_state_sync.py --check` green. Next: continue bottom-up stack sync and verification.

### 2026-12-05 - Assert zero-sleep Spotify search and AlbumMetadata fields (S6b)

Side task, no batch tag, branch `gemini/s6-providers` (PR #300 audit
follow-up): synced `gemini/s6-cache-db-repos` (`d4c3c0f9`) and strengthened
two provider checks. In `tests/services/test_spotify_service.py`, asserted
`asyncio.sleep` is not awaited on first-try search matches in
`test_search_accepts_only_an_exact_artist_and_title_match`. In
`tests/services/test_enrichment.py`, asserted in
`test_a_deezer_row_keeps_its_id_and_only_uses_a_stored_link` that
`AlbumMetadata` exposes no listening-fact fields (`play_count`,
`track_count`, `username`).

Deviations: none.

Validation: `pytest -q` -- **3130 passed** (`3130` collected via `--collect-only`;
focused `tests/services/test_spotify_service.py` and
`tests/services/test_enrichment.py` ran 114/114 green, full suite in CI);
`pre-commit run --all-files` and `doc_state_sync.py --check` green. Next:
cascade to `gemini/s6-orchestrator-pipeline`.

### 2026-12-05 - Sync clean execution-log archive from gemini/s6-config-utils-worker-jobs (S6b)

Side task, no batch tag, branch `gemini/s6-cache-db-repos` (Codex review stack sync): merged clean execution-log archive from `gemini/s6-config-utils-worker-jobs` and reconciled the non-current Section 4 entries without code or test edits.

Deviations: none.

Validation: `pytest -q` -- **3134 passed** (pinned count unchanged, docs-only archive sync); `pre-commit run --all-files` and `doc_state_sync.py --check` green. Next: continue bottom-up stack sync and verification.

### 2026-12-05 - Sync stack with s6-config-utils-worker-jobs audit fixes (S6b)

Side task, no batch tag, branch `gemini/s6-cache-db-repos` (PR #299 stack
sync): merged `gemini/s6-config-utils-worker-jobs` (`b7184082`) with its PR
#296-#298 audit fixes cleanly; retained the deliberate retirement of the two
argparse default constant pins in `tests/scripts/testing/` as non-material.

Deviations: none.

Validation: `pytest -q` -- **3134 passed** (through `with_browser_lock.py`
with `NO_PROXY=127.0.0.1,localhost`); `pre-commit run --all-files` and
`doc_state_sync.py --check` green. Next: cascade to `gemini/s6-providers`.

### 2026-12-05 - Clean merge-conflict markers from archive page 0037 (S6b)

Side task, no batch tag, branch `gemini/s6-config-utils-worker-jobs` (PR #298
Codex review fix): removed residual merge-conflict markers and the duplicate
`Put the pre-merge Gemini audit worktree on a named branch` entry from
`docs/logarchive/pages/PLAYBOOK_EXECUTION_LOG_ARCHIVE_0037.md` and
reconciled `docs/logarchive/PLAYBOOK_EXECUTION_LOG_ARCHIVE.md`.

Deviations: none.

Validation: `pytest -q` -- **3141 passed** (pinned count unchanged, docs-only archive cleanup); `pre-commit run --all-files` and `doc_state_sync.py --check` green. Next: cascade archive cleanup through PRs #299-#302, #305.

### 2026-12-05 - Verify contiguous phase tiling and terminal fail progress (S6b)

Side task, no batch tag, branch `gemini/s6-config-utils-worker-jobs` (PR #298
audit follow-up): synced `gemini/s6-domain-plays-stats` (`57189114`) and
strengthened `tests/test_jobs.py` by adding
`test_album_phase_bands_tile_continuously_from_5_to_75` (exercising
`jobs.report_phase` across the four ordered album phases) and asserting
terminal `error is True` and `progress == 100` in
`test_fail_replaces_results_with_an_empty_list_and_clears_the_phase`.

Deviations: none.

Validation: `pytest -q` -- **3141 passed** (through `with_browser_lock.py`
with `NO_PROXY=127.0.0.1,localhost`); `pre-commit run --all-files` and
`doc_state_sync.py --check` green. Next: cascade to `gemini/s6-cache-db-repos`.

### 2026-12-05 - Restore heatmap error, unmatched, and stats assertions (S6b)

Side task, no batch tag, branch `gemini/s6-domain-plays-stats` (PR #297 audit
follow-up): synced `gemini/s6-logging-privacy` (`310001de`) and strengthened
Group 01 assertions. In `tests/test_heatmap.py`, switched
`test_zero_scrobbles_fires_no_scrobbles_error` onto the real `jobs` store
(asserting `no_scrobbles_in_range`, `source='lastfm'`, `retryable=False`,
listener/365-day copy, and empty results) and asserted single slot release and
no unresolved `{username}` placeholder in `test_heatmap_task_classifies_pipeline_crash`.
In `tests/test_unmatched.py`, checked play/track counts and minimums in
`item['reason']` and added `REASON_PROVIDER_UNAVAILABLE` count/title checks in
`test_group_unmatched_albums_groups_by_reason_code`. In
`tests/test_listening_stats.py`, asserted exact KPI key sets and distinct
population descriptions across `heatmap_statistics` and
`album_play_statistics`.

Deviations: none.

Validation: `pytest -q` -- **3151 passed** (through `with_browser_lock.py`
with `NO_PROXY=127.0.0.1,localhost`); `pre-commit run --all-files` and
`doc_state_sync.py --check` green. Next: cascade to
`gemini/s6-config-utils-worker-jobs`.

### 2026-12-05 - Cover album thread-start and DEBUG redaction in logging tests (S6b)

Side task, no batch tag, branch `gemini/s6-logging-privacy` (PR #296 audit
follow-up): tightened `tests/services/test_failure_logging.py` by asserting
in `_assert_type_only_at_error` that DEBUG records never leak `MARKER` in
`getMessage()`, and parametrizing
`test_start_thread_failure_logs_the_class_only_at_error` across both
`album` (`/results_loading`) and `heatmap` (`/heatmap_loading`) thread
start failures.

Deviations: none.

Validation: `pytest -q` -- **3173 passed** (through `with_browser_lock.py`
with `NO_PROXY=127.0.0.1,localhost`); `pre-commit run --all-files` and
`doc_state_sync.py --check` green. Next: cascade to `gemini/s6-domain-plays-stats`.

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
