# S4a CI Quick Wins Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan
> task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A newer push to a pull request cancels that pull request's run in progress, and one `checks` run reports
every failure after pre-commit instead of stopping at the first. Work order:
`docs/superpowers/specs/2026-12-04-backlog-assessment-design.md`, section 4 "S4 CI" (S4a), evidence in 2.5.

**Out of scope:** any docs-only skip beyond the `browser` job's existing one (tests guard documentation, 2.5);
skipping `browser` for application code (D4 closed); the `changes`, `browser` and `quality-gate` jobs' bodies;
`scripts/dev/ci_jobs.py`; triggers; Dependabot and issue forms (S0); any doc change (none is made untrue, see
"Docs").

**Architecture:** Two edits to `.github/workflows/test.yml`. A workflow-level `concurrency` block whose group is
per pull request for `pull_request` events and per run for everything else, with `cancel-in-progress` true only for
`pull_request`. And `if: ${{ !cancelled() }}` on the four `checks` steps after "Run pre-commit checks". The
aggregator `quality-gate` is unchanged. `tests/test_ci_workflows.py` gains three tests (one parametrized) built on its own
line readers (`_job_lines`, `_steps`, `_value`), the same reading the existing tests use; no YAML library is added.

**Tech Stack:** GitHub Actions YAML, pytest. Actions cannot run locally; acceptance is one observed cancellation in
Actions.

## Global Constraints

- Settled rulings (brief and card; not reopened): PR-only `concurrency` with `cancel-in-progress`; a push to `main`
  is never cancelled; `if: ${{ !cancelled() }}` on the `checks` steps after pre-commit; no further docs-only skip;
  D4 closed. Touches only `.github/workflows/test.yml` and `tests/test_ci_workflows.py`.
- Unchanged: triggers, job names, `needs`, every job's `permissions: contents: read`, `persist-credentials: false`,
  `SKIP: worktree-alignment`, coverage flags, the `quality-gate` job's `if: always()` (decision 5 of
  `docs/superpowers/plans/2026-10-31-ci-parallel-jobs.md`: a cancelled run reads red, the safe side).
- Existing comments stay with their steps. A short comment above the `concurrency` block says why (a superseded
  pull request run is cancelled; pushes get a unique group, so `main` is never cancelled or queued).
- `AGENTS.md` "Commit Rules", "Side-Task Handling" (side task, no batch tag) and "Test Quality Rules" bind the work.
  ASCII only.
- Expected advisories, not defects: `ERROR WT012` and `WARNING WT010` from pre-commit; the root
  `BATCH23_DEFINITION.md` warning and `WARNING DOC024` from docsync.

## Frozen decisions

1. **Concurrency block**, at workflow level (indent 0, between `on:` and `jobs:`), exactly:

   ```yaml
   concurrency:
     group: ${{ github.workflow }}-${{ github.event_name == 'pull_request' && format('pr-{0}', github.event.pull_request.number) || github.run_id }}
     cancel-in-progress: ${{ github.event_name == 'pull_request' }}
   ```

   - Two pull requests never share a group (the number differs). A `pull_request` run and a push run never share
     one: the PR key carries the `pr-` prefix and a push key is the bare numeric `run_id`.
   - Push to `main` or `wip/**` and `workflow_dispatch`: `github.run_id` is unique per run, so the group holds one
     run and nothing is cancelled or queued. KISS note: a group keyed on `github.ref` for pushes would queue and
     drop pending `main` runs (a concurrency group keeps one pending run), which the ruling forbids; `run_id`
     avoids that without a second condition.
   - `cancel-in-progress` is false for every non-PR event, a second guard on "`main` is never cancelled".
   - Workflow level, not per job: a job-level group would cancel `checks` while leaving `quality-gate` to report
     on a half-cancelled run.
2. **`!cancelled()` steps in `checks`.** The steps after "Run pre-commit checks", each with
   `if: ${{ !cancelled() }}`:

   | Step | Takes it | Why |
   |---|---|---|
   | Print committed Tailwind CSS digest | yes | diagnostic; useful exactly when pre-commit's drift hook failed |
   | Run Tests with Coverage | yes | the point: a lint failure no longer hides a test failure |
   | Upload coverage report | yes | keeps the coverage of a run whose lint failed; `upload-artifact` warns, not fails, when `coverage.xml` is absent |
   | Security audit (pip-audit) | yes | advisory (`continue-on-error: true` stays); today it is silently skipped after any failure |

   The steps up to and including pre-commit (checkout, setup-python, Tailwind cache, install, docsync preflight,
   pre-commit) keep no `if`: the card scopes the guard to after pre-commit (settled ruling in the brief); a
   docsync preflight failure still hides pre-commit's result. `!cancelled()`, not `always()`: a run cancelled
   by a newer push stops at once instead of running pytest for a superseded commit.
3. **What a cancelled run reports.** On a cancelled run GitHub still starts jobs whose `if` is `always()`, so
   `quality-gate` runs, `ci_jobs.py aggregate` receives `cancelled` for `checks` or `browser` and exits 1
   ("checks did not succeed: cancelled"). The superseded commit shows `quality-gate` red with that message, and
   the run itself shows Cancelled in Actions; it never reads green. If the cancel reaches `quality-gate` itself,
   its result is `cancelled`, also not success. The pull request's required check follows the newest head, whose
   own run decides it, so the superseded red does not block the pull request. Changing `quality-gate` to
   `!cancelled()` is rejected: it would make the superseded check `skipped`, which branch protection counts as
   passing.

## Docs

Grepped `concurrency`, `cancel`, `quality-gate` across tracked Markdown outside the history: `DEVELOPMENT.md`
"Continuous integration" and `docs/architecture/development-cycle.md` describe the four jobs and the aggregator;
both stay true (development-cycle already says the aggregator "fails on any failed, cancelled or unexpectedly
skipped job"). Neither mentions concurrency; saying so is S2's choice, not this card's.

## Delivery sequence

- [ ] Commit this plan as `docs/superpowers/plans/2026-12-04-s4a-ci-quick-wins.md`, the first commit on
  `ci/s4a-quick-wins` (controller).
- [ ] Task 1: workflow edits and tests (code phase), landed by the controller with the bookkeeping.
- [ ] Acceptance (a): the pull request's CI on the landed head is green (`quality-gate` success).
- [ ] Acceptance (b): one cancellation observed in Actions (Task 1, last step).

## Task 1: Concurrency, `!cancelled()` and their tests

**Wave:** 1
**Touches:** `.github/workflows/test.yml`, `tests/test_ci_workflows.py`
**After:** the plan commit
**Mode:** code (the landing commit adds the shared bookkeeping)

This is the only task: the two edits share both files and are each too small for their own review.

- [ ] **Read.** `.github/workflows/test.yml` and `tests/test_ci_workflows.py` whole; `scripts/dev/ci_jobs.py`
  `aggregate` for decision 3.
- [ ] **Tests first (RED).** Add to `tests/test_ci_workflows.py`, each with a GIVEN / WHEN / THEN docstring:
  - A reader for a top-level block (`_top_level_block(text, key)`: the indent-2 lines under `key:` at indent 0,
    failing with an assertion naming the key when absent), built like `_job_lines`; values read with `_value`.
  - `test_concurrency_cancels_only_a_superseded_pull_request_run`, parametrized over `(key, expected)` data read
    from the `concurrency` block with `_value`, one equality assertion and no branch in the body. Two cases, ids
    naming the property: `group-keys-pr-by-number-and-others-by-run` (`group` equals decision 1's whole
    expression) and `cancel-only-on-pull-request` (`cancel-in-progress` equals
    `${{ github.event_name == 'pull_request' }}`, never a bare `true`). One group case, not two: both former
    cases (PR key, fallback key) read the same `group` value, and exact equality on the whole expression fails
    every swap (`run_id` for the PR number, `github.ref` or `github.sha` for `run_id`, `push` for
    `pull_request`), so a second case would add no failure the first lacks.
  - `test_quality_gate_still_runs_after_a_cancel` (GIVEN a run cancelled by a newer push / WHEN GitHub decides
    which jobs still start / THEN `quality-gate` starts and reports the cancel, never a skipped pass):
    `_value` of `quality-gate`'s `if` equals `always()` (decision 3). A guard on unchanged code: it is green at
    BASE, not red; its failing proof is the bite edit below.
  - `test_checks_steps_after_pre_commit_run_unless_cancelled`: derive from the file the `checks` steps after
    "Run pre-commit checks", assert the list is non-empty, and assert each has `if: ${{ !cancelled() }}`. No
    step-name constant: a step added later without the guard fails, with no second assertion. Example of the
    form:

    ```python
    def test_checks_steps_after_pre_commit_run_unless_cancelled():
        """GIVEN the checks job
        WHEN a step before it has failed but the run was not cancelled
        THEN every step after pre-commit still runs, so one run reports every failure."""
        steps = list(_steps(WORKFLOW.read_text(encoding="utf-8"), "checks").items())
        names = [name for name, _ in steps]
        after = steps[names.index("Run pre-commit checks") + 1 :]
        assert after
        for name, step in after:
            assert _value(step, "if") == "${{ !cancelled() }}", name
    ```

    (`_steps` returns a dict of name -> lines in file order, per its docstring at BASE.)
  - Run the file against BASE: every new case except the guard fails (no `concurrency` block; no `if` on the
    steps after pre-commit). Keep the command and output.
- [ ] **Workflow (GREEN).** Add decision 1's block with its comment, and decision 2's `if` lines. Re-run the file
  to green.
- [ ] **Bite check.** One temporary edit per decision, each shown failing then undone: `cancel-in-progress: true`;
  the fallback changed to `github.ref`; the `if` removed from "Run Tests with Coverage"; `quality-gate`'s
  `if: always()` changed to `!cancelled()` (the guard's failing proof). No `mutate.py` (no
  `tests/mutants/*.json` edited).
- [ ] **Pre-commit** on the two files (its `check yaml` hook parses the workflow).
- [ ] **Landing (controller).** Commit `ci: Cancel superseded pull request runs and report every checks failure`,
  body saying why (a newer push frees the runner instead of finishing a dead run; a lint failure no longer hides
  test results). The side-task entry goes directly after `<!-- DOCSYNC:CURRENT-BATCH-END -->`, untagged, with
  `doc_state_sync.py --fix --test-count N` (N measured), shared files staged by name.
- [ ] **Acceptance (b), owner-visible.** On this pull request, push a commit while its run is in progress: the
  earlier run shows Cancelled in Actions and its head's `quality-gate` is red or cancelled, never success (record
  which; red is expected to name `cancelled`); the newer run
  completes and decides the check. Record both run ids in the PLAYBOOK entry or the pull request.

**Acceptance (task level):** every new case except the `quality-gate` guard was red at BASE, and all are green;
the guard fails under its bite edit; each bite edit fails a named case; `check yaml` passes; the diff touches only
the two files and adds only the block, its comment, four `if` lines and the tests.

## Dispatch

| Wave | Task | Mode | Agents |
|---|---|---|---|
| 1 | Task 1 | code, then controller landing | 1 implementer, 1 reviewer |

- Peak agents: 1 implementer (plus its nested gate-runner), then 1 reviewer.
- Landing order: Task 1 alone. Until S3 lands, this pull request merges one at a time and merges `main` first
  (constraints.md "Shared files").
- Gates for Task 1 (this workspace's constraints.md Gates block, by name): `suite-core` (holds
  `tests/test_ci_workflows.py`; `.github/workflows/` is in its `when:`), `pre-commit`, `docsync-check`. No
  `frontend-gate`, `suite-subdirs` or `suite-docsync`: no template, static, script or docsync file changes.

## Definition of done

- Acceptance (a) and (b) hold; the run ids of (b) are recorded.
- `tests/test_ci_workflows.py` green, its new cases except the guard shown red at BASE; pre-commit and `doc_state_sync.py --check`
  pass with only the expected advisories.
- `quality-gate` is still the one required check, its `if: always()` unchanged.
