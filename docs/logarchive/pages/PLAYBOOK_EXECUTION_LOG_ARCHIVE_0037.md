<!-- DOCSYNC:ARCHIVE-PAGE v1 -->
# PLAYBOOK_EXECUTION_LOG_ARCHIVE -- page 0037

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

### 2026-12-04 - Tighten domain, plays, stats, unmatched, and heatmap tests (S6b)

Side task, no batch tag, branch `gemini/s6-domain-plays-stats`, stacked
on `gemini/s6-logging-privacy` (S6b Group 01 from the S6a audit of
`866b4719`): tightened `tests/test_domain.py`, `tests/test_plays.py`,
`tests/test_listening_stats.py`, `tests/test_unmatched.py`, and
`tests/test_heatmap.py` (150 -> 128 tests). In `test_domain.py`, folded
4 `normalize_name` tests into
`test_normalize_name_nonempty_remainder_keys_unchanged`, merged 4 track
normalization tests into `test_normalize_track_name`, removed 2 exact
duplicates (`test_normalize_name_preserves_artist_edition_word`,
`test_normalize_track_name_fullwidth_punctuation_converted`), and
strengthened `test_normalize_name_no_collision_after_artist_fix` to
assert exact tuple equality. In `test_plays.py`, merged Play/Window
validation pairs (`test_a_play_refuses_non_utc_timestamp`,
`test_a_window_refuses_invalid_bounds`) and removed 2 duplicates
(`test_no_plays_give_all_zeros`, `test_plays_from_several_pages_are_merged`,
still guarded by `test_fills_365_days` and `test_basic_counting`). In
`test_listening_stats.py`, merged `test_utc_date_converts_offset_to_utc_day`
and `test_album_play_statistics_counts`, removed 9 unit tests duplicated
by `test_the_published_figures_are_the_ones_the_pinned_kpis_show` plus 2
population prose pins (non-empty `population` remains guarded by
`test_album_play_statistics_counts` and
`test_statistics_reach_the_browser_through_heatmap_data`). In
`test_unmatched.py`, folded shortfall/reason checks into
`test_partition_albums_by_threshold_keeps_each_exclusion_once` and removed
2 duplicates (`test_partition_albums_by_threshold_stores_the_shortfall_beside_the_reason`,
`test_provider_unavailable_is_its_own_group_with_its_own_copy`, guarded by
`test_group_unmatched_albums_groups_by_reason_code` and
`tests/test_routes.py::test_unmatched_view_shows_the_could_not_be_checked_panel`).
In `test_heatmap.py`, merged `test_zero_scrobbles_fires_no_scrobbles_error`
and `test_heatmap_task_classifies_pipeline_crash`, removed 3 slot-release
duplicates delegated to `tests/test_worker.py`, and removed 3 `TestErrorCode`
constant/wording pins (`no_scrobbles_in_range` and `internal_error`
remain guarded by `test_routes.py`, `test_jobs.py`, and `config/docsync.toml`).

Deviations: none.

Validation: `pytest -q` -- **3150 passed** (through `with_browser_lock.py`
with `NO_PROXY=127.0.0.1,localhost` for loopback `serve_app`);
`pre-commit run --all-files` and `doc_state_sync.py --check` green. Next:
open the next S6b group PR once CI and Codex review complete.

### 2026-12-04 - Tighten logging and failure-logging tests (S6b)

Side task, no batch tag, branch `gemini/s6-logging-privacy`, stacked on
`docs/backlog-assessment` (S6b Group 08 from the S6a audit of
`866b4719`): tightened `tests/services/test_api_logging.py` and
`tests/services/test_failure_logging.py`. Strengthened three false-green
tests (`test_call_line_for_a_non_lastfm_provider_never_carries_a_method_value`
now passes `method=`; `test_never_logs_the_query_string_end_to_end` asserts
the DEBUG trace and INFO summary lines exist;
`test_run_async_in_thread_error_log_never_carries_the_api_key` enables
`DEBUG` on the root logger so `RedactingFormatter` actually runs on the
traceback). Merged four near-duplicate groups into parametrized tests
(`test_provider_for_host`, `test_lastfm_method_returns_none`,
`test_summary_span_and_in_calls_arithmetic`,
`test_redacting_formatter_formats_messages`) and removed two exact
duplicate route failure-logging tests from
`tests/services/test_failure_logging.py`
(`test_validate_user_failure_logs_the_class_only_at_error`, still guarded
on shared `routes/precheck.py` by
`test_heatmap_existence_check_failure_logs_the_class_only_at_error` and
`test_precheck_failure_never_logs_the_listener_name[validate-existence-lookup-raises]`;
and `test_album_start_thread_failure_logs_the_class_only_at_error`, still
guarded on shared `routes/admission.py` by
`test_heatmap_start_thread_failure_logs_the_class_only_at_error`).

Deviations: none.

Validation: `pytest -q` -- **3172 passed** (through `with_browser_lock.py`
with `NO_PROXY=127.0.0.1,localhost` for loopback `serve_app`);
`pre-commit run --all-files` and `doc_state_sync.py --check` green. Next:
open the next S6b group PR once stacked/base state is ready.

### 2026-12-04 - Put the pre-merge Gemini audit worktree on a named branch

Side task, no batch tag, branch `docs/backlog-assessment` (Codex review of
PR #295): the onboarding prompt's fallback, used while the work order is not
yet on `main`, created Gemini's worktree on a detached HEAD, which the
worktree guard reports as ERROR WT012, and the prompt says to stop on any
ERROR. The fallback now creates the named branch `gemini/s6-audit` at the
given commit; with no active batch the guard reports no error on it. Docs
only.

Deviations: none.

Validation: `pytest -q` -- **3169 passed** (the `[test_count]` pin; the suite
was not re-run, docs only).

### 2026-12-04 - Commit the backlog assessment and put Batch 23 on hold

Side task, no batch tag, branch `docs/backlog-assessment` (owner rulings
R1-R8 of the 2026-12-04 planning session): adds the work order
`docs/superpowers/specs/2026-12-04-backlog-assessment-design.md` and the
onboarding prompt for the Gemini peer controller
`docs/superpowers/specs/2026-12-04-gemini-onboarding.md`. The work order was
amended in place after an outside review, which the controller checked
against the source: S1 now covers all three routes that read the Last.fm
precheck and states the outcome for each call site; S4a drops the docs-only
step skips (some tests guard documentation); S3's acceptance covers the
test-count pin; D1-D8 are settled; Gemini works as a peer controller with
its own workstream (R8). Batch 23 is put on hold (R1): PLAYBOOK Section 3,
`BATCH23_DEFINITION.md`, SESSION_CONTEXT and FINDINGS say so, and the
worktree guard no longer reports WT003 on side-task branches. Owner ruling
D7 archives the context-halo design handoff verbatim as
`docs/history/reports/CONTEXT_HALO_DESIGN_SPEC_2026-10-28.md` and repoints the
streamgraph plan at it. Docs only.

Deviations: none.

Validation: `pytest -q` -- **3169 passed** (the `[test_count]` pin; the suite
was not re-run, docs only; `pytest --collect-only` in the main checkout
collects 3169 now that D7 parked the untracked mutation-runner test).

### 2026-10-31 - Rewrite DEVELOPMENT as a contributor's guide

Side task, no batch tag, branch `docs/readme-development-rewrite` (plan Task
5): `DEVELOPMENT.md` is rewritten from 1009 lines to a contributor's guide
that takes a reader from setup to a passing test run and shows each tracked
tool running with a short excerpt of its real output. It drops the stale
history, skills and manual-release claims, keeps the `Frontend asset build`
and `Frontend browser gate` headings the README links, and states that it
grants no agent authority. Review rulings applied at the landing: the
worktree guard text says `WT010` warns on uncommitted or untracked files,
and the two `DEVELOPMENT.md` descriptions in `docs/AGENT_DOC_MAP.md` now
match the new page. The other live descriptions in `README.md` were checked
and still hold. Docs only.

Deviations: none.

Validation: `pytest -q` -- **3169 passed** (the `[test_count]` pin; the suite
was not re-run at the landing, docs only; the code phase ran the suites to
capture output).

### 2026-10-31 - Rewrite the README around how ScrobbleScope is built

Side task, no batch tag, branch `docs/readme-development-rewrite` (plan Task
4): `README.md` is rewritten from the reviewed facts file and the dated cache
measurement. It covers the three pipelines, graceful degradation, the cache,
the Fly.io cost ceiling and the tech stack, and drops the changelog, the
September section and the roadmap. Four new screenshots are added under
`docs/images/`. The six older images are no longer referenced but are not
deleted; the owner decides. Review rulings applied at the landing: the
Charts row states only how the charts are built, ragged lines are rewrapped
and the author contacts use the `**Term**: description` form. The plan now
quotes the owner's "very stale" and says the raw cache figures live in
`cache-measurement.md`, and its Task 1 to 4 boxes are ticked. Docs only.

Deviations: none.

Validation: `pytest -q` -- **3169 passed** (the `[test_count]` pin; the suite
was not re-run, docs only).

### 2026-10-31 - Plan the README and DEVELOPMENT rewrite

Side task, no batch tag, branch `docs/readme-development-rewrite` (owner
brief, "Docs rewrite"): added
`docs/superpowers/plans/2026-10-31-readme-development-rewrite.md`. Wave 0 is a
facts file, screenshots and a cold-against-warm cache measurement; Wave 1 is
the README and DEVELOPMENT rewrites as parallel code phases, landed in turn.
The plan states the gate traps (the README window sentence declared in
`config/docsync.toml`, DOC001, DOC010, `Last updated:` lines, the
PostgreSQL badge wording). Docs only; no file is rewritten yet.

Fix round after review (same branch): Task 3 writes its own
`cache-measurement.md` and runs on a local database only; the screenshots stay
in the workspace and land with the README as a binary patch; a Wave 0 review
is added; the tool list names tracked tools only; every browser run takes the
lock; reports are named per task; the README carries no changelog and no
"very".

Deviations: none.

Validation: `pytest -q` -- **3169 passed** (the `[test_count]` pin; the suite
was not re-run, docs only).

### 2026-10-31 - Correct an unsupported clause in F-B23-66

Side task, no batch tag, branch `fix/docsync-quick-wins` (F-B23-66 wording):
the finding claimed only archive pages open a line with `Final validation`,
but no line under `docs/` does (`git grep -i "^Final validation" -- docs`
finds nothing). The parenthetical now reads "(and DOC012 scans only the live
PLAYBOOK)". Nothing else in the finding changed. Docs only.

Deviations: none.

Validation: `pytest -q` -- **3169 passed** (the `[test_count]` pin; the suite
was not re-run, docs only).

### 2026-10-31 - File the DOC012 placeholder residual as F-B23-66

Side task, no batch tag, branch `fix/docsync-quick-wins` (F-B23-17 residual):
the review of the DOC012 fix found that it flags a digitless bold count only
on a line opening a Validation record or the line after a wrapped
`pytest -q --`, so a placeholder on a `Final validation:` or continuation line
is missed. Filed as F-B23-66 (open, P3) with the fix shape: widen
`_VALIDATION_LINE_RE` to both shapes. Docs only.

Deviations: none.

Validation: `pytest -q` -- **3169 passed** (the `[test_count]` pin; the suite
was not re-run, docs only).

### 2026-10-31 - Word the manifest-count error to match DOC020

Side task, no batch tag, branch `fix/docsync-quick-wins` (F-B23-35 slice S3-5
fix round): the new count error told the reader not to hand-edit, while the
DOC020 suffix allows a hand correction of the index. It now states only the
fact and the rule and ends "so one of them was edited alone"; the suffix gives
the remediation. Added the `page-entry-added` case (a page that gained an
entry; red against a `>`-only comparison) and restored the consistent-store
test's exact `== normalize(text)` assertion. F-B23-35 stays open: S3-8 remains.

Deviations: none.

Validation: `pytest -q` -- **3169 passed**.

### 2026-10-31 - Record the CI split's docs-only check

Side task, no batch tag, branch `fix/docsync-quick-wins`: the CI parallel-jobs
plan's open post-merge check (b2) is done. On docs-only PR #287 (head
`2d907c0c`, run 41227913325) `changes` decided docs-only, `browser` was
skipped, `quality-gate` passed and the run took 1 min 51 s. Ticked (b2) in the
plan's delivery sequence, added a line to its Execution record, and updated the
Section 3 bullet that still said the check remained. Docs only.

Deviations: none.

Validation: `pytest -q` -- **3168 passed** (the `[test_count]` pin; the suite
was not re-run, docs only).

### 2026-10-31 - Check each archive page against its manifest counts

Side task, no batch tag, branch `fix/docsync-quick-wins` (F-B23-35 slice S3-5):
`ArchiveStore._load` never read a paginated archive's per-page `entries` and
`lines`, so a page with an entry deleted was ratified by `--fix`. It now
compares both with the page as read and raises the existing `SyncError`
(reported as DOC020); its message says page and manifest change together and
only through `--fix`. New cases `page-entry-deleted` and
`manifest-lines-edited` plus a consistent-store load test; the two failing
cases were red on the unpatched code, green after. `--check` stays green on
both live paginated archives. Also reworded the `config/docsync.toml` comment
that said an unmatched `allow_after` marker is silently ignored (ruling D3a;
D2 made it DOC011). F-B23-35 stays open: S3-8 remains.

Deviations: none.

Validation: `pytest -q` -- **3168 passed**.

### 2026-10-31 - Catch a wrapped or unquoted placeholder count

Side task, no batch tag, branch `fix/docsync-quick-wins` (F-B23-17 fix round):
the DOC012 placeholder check missed a Validation line whose command ends one
line and whose bold count opens the next, and one written without backticks.
It now reads the wrapped form through the trigger helper, makes the backticks
optional, and flags only a line that opens a Validation record, so prose
quoting the template is clean. The `test_doc012_flags_a_validation_count_with_no_digit`
cases `wrapped`, `unquoted` and `prose-quote-not-validation` were red on the
unpatched code, green after.

Deviations: none.

Validation: `pytest -q` -- **3165 passed**.

### 2026-10-31 - Report an allow_after marker that matches no line

Side task, no batch tag, branch `fix/docsync-quick-wins` (F-DOCSYNC-16):
`check_retired` left `exempt_from` unset when a `[retired.allow_after]`
marker matched no line of its file, so a renamed heading silently dropped the
history exemption. It now reports DOC011 (no new code) naming the file and the
marker, with a remediation to correct the marker to the file's real line.
New test `test_an_allow_after_marker_matching_no_line_is_reported` (dead marker
flagged, matching marker clean); red on the unpatched code, green after.
`documentation-tooling.md`'s DOC011 row gains one clause. `--check` on the
patched tree stays green: the four live markers all match.

Deviations: none.

Validation: `pytest -q` -- **3162 passed**.

### 2026-10-31 - Flag a Validation line whose count has no digit

Side task, no batch tag, branch `fix/docsync-quick-wins` (F-B23-17): the
entry template's Validation line, with the letter N for its count,
was committed twice unfilled and `--check` exited 0, because every DOC012
count regex needs a digit. `integrity.py` gains `_PLACEHOLDER_CLAIM_RE`
(the full-suite command followed by a bold `passed` count holding no digit)
and `_check_unbolded_test_counts` raises DOC012 for each such line, with the
same code and severity. New parametrized test
`test_doc012_flags_a_validation_count_with_no_digit` (`**N passed**` flagged,
`**1154 passed**` clean); red on the unpatched code, green after. `--check`
on the patched tree stays green: the live PLAYBOOK holds no digitless count.

Deviations: none.

Validation: `pytest -q` -- **3161 passed**.

### 2026-10-31 - Release the job slot when job creation fails

Side task, no batch tag, branch `fix/admission-slot-leak` (F-B23-65):
`admit()` in `scrobblescope/routes/admission.py` took a job slot and then
called `jobs.create(params)` outside any `try`, so a raise there left the
semaphore one permit short with no owner to return it. `jobs.create` now sits
in its own small `try` that calls `release_job_slot()` (imported from
`scrobblescope.worker`; the `routes` facade is untouched) and re-raises with a
bare `raise`. It was not folded into the existing `try`, which answers
`Refused.START_FAILED` and would release a second time. The module docstring's
slot-ownership paragraph gains one sentence. New test
`test_a_create_failure_frees_the_slot_once_and_propagates` in
`tests/test_admission.py`. An outside agent (DeepSeek) wrote the patch under
the strict-isolation prompt and the boundary held: only the two permitted files
changed. Landing rulings: L1 the test keeps the raised error and asserts the
propagated one is that same object, because the review's planted defect
"re-raise a new RuntimeError" survived the first version (confirmed: with the
bare `raise` replaced by `raise RuntimeError("x") from None` in a throwaway
copy the test fails); L2 its empty-store assertion was dropped because the
store cannot hold a job whose creation raised, so it could never fail.
Forward guidance: anything acquired before a call that can raise needs a
release on that call's own failure path.

Deviations: none.

Validation: `pytest -q` -- **3159 passed**.

### 2026-10-31 - Pin the pip-audit action to its commit SHA

Side task, no batch tag, branch `ci/pin-pip-audit-action`: the third-party
action `pypa/gh-action-pip-audit` in `.github/workflows/test.yml` was
referenced by the mutable tag `v1.1.0`, which its owner can move. zizmor (run
by qlty on every PR) flags that as `unpinned-uses`, qlty's one blocking issue,
and the 2026-09-14 code-review audit asked for the same pin. That one `uses:`
line now names commit `1220774d901786e6f652ae159f7b6bc8fea6d266` with a
`# v1.1.0` comment; the SHA was resolved with
`gh api repos/pypa/gh-action-pip-audit/git/ref/tags/v1.1.0` (`type: commit`).
The `actions/*` references stay on tags because zizmor allows them (owner
ruling O33). No new test: `tests/test_ci_workflows.py` does not pin this
reference, and a test pinning a SHA string would pin wording, not behaviour.
Forward guidance: pin any new third-party action to a commit SHA with the tag
in a trailing comment.

Deviations: none.

Validation: `pytest -q` -- **3158 passed** (the `config/docsync.toml` pin;
the full suite was not re-run because no Python changed; the workflow tests
`tests/test_ci_workflows.py` and `tests/scripts/dev/test_ci_jobs.py` passed,
46 tests).

### 2026-10-31 - Write the canonical status line for 24 findings

Side task, no batch tag, branch `docs/canonical-finding-status`: 24 findings
in `docs/agents/FINDINGS.md` stated their status only in prose
(`Status: open (P2).`), so docsync's finding-lifecycle checks, which read only
`- [ ] **Status:** <value>`, never saw them. Each now carries that line, in
place, with the finding's own words as the value: F-B21-25, F-B23-11,
F-B23-9, F-B22-4, F-B22-3, F-B23-1, F-B23-4, F-B23-13, F-B21-61, F-B21-54,
F-DATA-1, F-DOCSYNC-2, F-DOCSYNC-3, F-B21-57, F-MAS-5, F-MAS-6, F-MAS-7,
F-MAS-8, F-SWE-7, F-LOAD-3, F-LOAD-4, F-LOAD-5, F-DOCSYNC-14 and
F-FEATURE-1 (whose inline sentence moved to its own line). The values are
transcriptions, not verdicts, and no box was checked. Forward guidance: the
24 are now visible to the lifecycle checks.

Deviations: none. Docs only; no code or test changed.

Validation: `pytest -q` -- **3158 passed** (the `config/docsync.toml` pin;
the suite was not re-run because no code changed).

### 2026-10-31 - Record the CI parallel jobs execution

Side task, no batch tag, branch `ci/parallel-jobs`: the plan
`docs/superpowers/plans/2026-10-31-ci-parallel-jobs.md` gets an Execution
record and its done boxes ticked. Run 41223708194 at head `3ca1f53b` ran all
four jobs green: `changes` 7 s, `checks` 74 s, `browser` 313 s, `quality-gate`
4 s, 5 min 32 s in all against 6 min 47 s for PR #284's single job. Reviews:
the plan once and then fixed in 2 rounds, the second without its own
re-review, the split after 1 (`fbb6f449`), the docs sweep
approved. Acceptance (b1) passed locally; (b2) stays open for the first
documentation-only pull request after merge, because this PR changes the
workflow and so runs `browser` on every head. Also: `development-cycle.md`,
`documentation-tooling.md` and `README.md` point at `scripts/dev/ci_jobs.py`
as the owner of the docs-only path list instead of paraphrasing it, and the
README wrap around the docs-only note is fixed.

Deviations: none. Docs only; no code or test changed.

Validation: `pytest -q` -- **3157 passed**.

### 2026-10-31 - Describe the parallel CI jobs

Side task, no batch tag, branch `ci/parallel-jobs`: the documentation sweep
for the four-job workflow. `DEVELOPMENT.md` (the `tests/frontend/` paragraph),
`docs/architecture/development-cycle.md` (the CI paragraph) and
`docs/architecture/documentation-tooling.md` (the CI summary near the end)
now name `changes`, `checks`, `browser` and the `quality-gate` aggregator, say
which pull requests skip `browser`, and point at `scripts/dev/ci_jobs.py`. The
run time reads about 1.5 minutes for a docs-only pull request and about 5
minutes for any other. `README.md` notes the skip and the
`tests/scripts/dev/test_frontend_gate.py` docstring says "CI browser job". No
Mermaid node changed: "GitHub Actions Quality Gate" and its edges stay true.
Point-in-time records are untouched.

Validation: `pytest -q` -- **3157 passed**.

### 2026-10-31 - Tighten the CI split tests after review

Side task, no batch tag, branch `ci/parallel-jobs`: fixes from the review of
the split commit, tests only. In `tests/scripts/dev/test_ci_jobs.py` the
192-row `aggregate` table and its `_allowed` oracle are replaced by one test
that loops the full product against a hand-written set of accepted tuples
and lists every mismatch; `test_aggregate_rejects_an_empty_or_unknown_docs_only_value`
and the duplicate `()` row are removed; the misnamed
`test_main_aggregate_accepts_an_empty_docs_only_value` is replaced by
`test_main_aggregate_rejects_an_empty_docs_only_given_as_a_separate_argument`;
`test_main_aggregate_exits_nonzero_when_a_required_flag_is_missing` is added;
the docs-only table gains `.superpowers-old/x.py`, `build.cmd`,
`src/my file.py` and `my notes.md`. In `tests/test_ci_workflows.py` the
parametrized app-jobs test is split into
`test_app_jobs_set_flask_env` and
`test_the_workflow_passes_no_secret_outside_a_step_env`, so the whole-file
secret scan runs once. No script or workflow change.

Validation: `pytest -q` -- **3157 passed**.

### 2026-10-31 - Run the quality gate as parallel jobs

Side task, no batch tag, branch `ci/parallel-jobs`. The one CI job took about
7 minutes, 4.5 of them in the browser gate. `.github/workflows/test.yml` now
has four jobs: `changes` (is the pull request docs-only), `checks` (install,
preflight, pre-commit, pytest with coverage, pip-audit), `browser` (Playwright
and the frontend gate) and `quality-gate`, the one required context, which
aggregates the other three. `scripts/dev/ci_jobs.py` holds the two decisions
(`docs-only` path classification and `aggregate`), with truth-table tests in
`tests/scripts/dev/test_ci_jobs.py`; `tests/test_ci_workflows.py` reads
per-job blocks. A docs-only pull request skips `browser`; any other skip, or
a failed or cancelled job, turns `quality-gate` red.

Deviations: an empty or unrecognised `--docs-only` value fails the
aggregator even when all three jobs succeeded (fail closed). `browser` has
no Tailwind asset cache: nothing it runs reads `scripts/bin`.

Validation: `pytest -q` -- **3347 passed**.
