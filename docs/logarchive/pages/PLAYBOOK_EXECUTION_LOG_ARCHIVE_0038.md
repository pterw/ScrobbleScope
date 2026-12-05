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
