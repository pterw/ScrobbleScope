<!-- DOCSYNC:ARCHIVE-PAGE v1 -->
# PLAYBOOK_EXECUTION_LOG_ARCHIVE -- page 0038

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
