# S0 Housekeeping Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan
> task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The live rules stop calling the GitHub `finding` issues a frozen snapshot and say the mirror is closed;
outside reporters get a bug form and a feature form; Dependabot keeps the workflow actions current, monthly. Work
order: `docs/superpowers/specs/2026-12-04-backlog-assessment-design.md`, section 4 "S0 Housekeeping", decisions D3
and D6, lane A of section 6a.

**Out of scope:** scheduled pip version updates (D3); turning on Dependabot alerts and security updates (owner, in
settings, admin scope); any `.github/workflows/` change (S4a owns `test.yml`); a form for findings; contact links;
`CONTRIBUTING.md` (stays true, see "Docs"); history pages, dated old plans and the work order's own quotes (its
lines about the snapshot are evidence, not live rules); the bot-PR exemption from the entry rule (S3).

**Architecture:** One task, one commit: rewrite four sentences in three rule documents and add four new YAML files
under `.github/`. No code, no test, no workflow changes, so the test count stays as it is.

**Tech Stack:** Markdown, GitHub issue forms YAML, Dependabot v2 YAML.

## Already done by the controller (no task)

- [x] S0 Task 1 of the card: the previous ledger's RESUME HERE block (2026-10-31-ui-bugfix, untracked) keeps one
  `through:` line.
- [x] S0 Task 2 of the card, closures: the 40 open `finding` issues are closed, each with a comment linking its
  exact F-ID record at `b45a0d72` (13 still active link `docs/agents/FINDINGS.md`, reason "not planned"; 27
  archived link their archive page, reason "completed"), per D6. The 5 `[aw] Repo Assist failed` issues
  (#246-#250) are closed too. Evidence in the workspace: `s0-issue-map.tsv`, `s0-issue-links.tsv`,
  `s0-closures.log` (45 `CLOSED` lines).
- [x] Checked at BASE `3d675f2b`: `gh issue list --label finding --state open` returns nothing.

## Global Constraints

- Settled (card, D3, D6; not reopened): the mirror is closed, `docs/agents/FINDINGS.md` is the one record;
  github-actions monthly, no pip ecosystem; a finding needs no form.
- `AGENTS.md` "Commit Rules", "Side-Task Handling" (side task, no batch tag), "Markdown Authoring Rules" bind the
  work. ASCII only (`--`, straight quotes).
- `AGENTS.md` is read by every agent: impersonal voice; cite headings by name, never by line number (DOC010
  matches the heading text, e.g. "Session Bootstrap (in order)").
- None of the three edited documents carries a `Last updated:` line (grepped at BASE), so none gains one.
- `docs/agents/FINDINGS.md` is a Shared file (constraints.md) and needs no word anyway (see "Docs").
- No comment in a repository file cites a work-order decision id (D3, D6); give the reason in words or none.
- Expected advisories, not defects: `ERROR WT012` and `WARNING WT010` from pre-commit; the root
  `BATCH23_DEFINITION.md` warning and `WARNING DOC024` from docsync.

## Frozen decisions

1. **Mirror wording.** The replacement says the same thing in each place: every `finding` issue on GitHub is
   closed and links its F-ID record; `docs/agents/FINDINGS.md` is the record. No date in a live sentence (the F-ID
   links carry the record). Target sentences (the implementer may adjust line wrapping, not meaning):
   - `AGENTS.md` "Session Bootstrap (in order)" step 8, replacing "Not mirrored to GitHub: the `finding` issues
     are a frozen 2026-08-22 snapshot.": "Not mirrored to GitHub: the old `finding` issues are all closed, each
     linking its F-ID record."
   - `docs/agents/issue-tracker.md` "Relationship to GitHub", replacing "The issues labelled `finding` are a frozen
     2026-08-22 snapshot, and this file wins over them.": "The issues labelled `finding` are all closed, each
     linking its F-ID record."
   - `docs/agents/global-rules.md` owner table, "Open defect status" row, replacing "The GitHub issue mirror is a
     convenience index and is not maintained; `docs/agents/FINDINGS.md` wins on any disagreement.": "The GitHub
     issue mirror is closed: every `finding` issue is closed with a link to its F-ID record."
2. **Issues from the forms.** `docs/agents/issue-tracker.md` opens "Issues for this repo are **findings**." Once the
   forms exist, GitHub issues also carry outside reports. The task adds one sentence of fact to "Relationship to
   GitHub": "GitHub issues may also be bug or feature reports from outside; they are not findings." The opening
   sentence stays (it names the agents' tracker, which is still true).
3. **`config.yml`** is `blank_issues_enabled: true` and nothing else, as deeper-reading's. Blank issues are on by
   default, so the file only makes that choice explicit. EXPRESSION has none; neither model has `contact_links` or a
   findings pointer, so none is invented. Blank issues stay on so `CONTRIBUTING.md`'s "open an issue and tag it with
   question" route still works.
4. **Bug form fields** (source: `CONTRIBUTING.md` "Reporting Bugs", shaped like the models): a short top-level
   `description`; the first `body` element is `type: markdown` warning "Do not paste API keys, secrets or `.env`
   values." (a top-level `description` shows only in the template chooser, not on the form). Fields: `page` dropdown
   (required): home/search form, loading/progress, album results, listening heatmap, other; `steps` textarea
   (required); `expected` textarea (required); `actual` textarea (required; error messages, screenshots);
   `environment` input (optional; browser and OS). No Last.fm username field, no API-key field. `labels: [bug]`
   (label exists).
5. **Feature form fields** (source: `CONTRIBUTING.md` "Suggesting Enhancements or New Features"): `problem`
   textarea (required), `proposal` textarea (required), `context` textarea (optional; page or view affected).
   `labels: [enhancement]` (label exists).
6. **`dependabot.yml`**, exactly:

   ```yaml
   version: 2
   updates:
     - package-ecosystem: github-actions
       directory: /
       schedule:
         interval: monthly
       commit-message:
         prefix: "chore(deps)"
   ```

   `commit-message: prefix: "chore(deps)"` makes the bump commits follow AGENTS.md "Commit Rules". One comment line
   above may say why in words (keeps the workflow actions current; pip is covered by security updates); it cites no
   decision id. Do not copy deeper-reading's "pins actions by commit SHA" comment: here the actions use major tags
   (`actions/checkout@v7`, `actions/cache@v6`) and only `pypa/gh-action-pip-audit` is SHA-pinned.
7. **What a Dependabot PR meets here** (recorded in the plan and the log entry; no file change):
   - CI path filter: `scripts/dev/ci_jobs.py` treats only `docs/`, `.superpowers/`, `*.md` and
     `config/docsync.toml` as docs, so a workflow bump is not docs-only and `checks` and `browser` both run. Same
     for this S0 pull request.
   - Secrets: `test.yml` reads no `secrets.` value, so a bot-triggered run (which gets no Actions secrets) behaves
     as any run; the "Failed to fetch Spotify token" line stays an expected advisory.
   - Tests: `tests/test_ci_workflows.py` checks the cache actions with `startswith("actions/cache/restore@")`, so a
     version bump does not break it.
   - Entry rule (decided by the owner): the PLAYBOOK entry rule is not enforced by CI, so a Dependabot PR can be
     green without the entry; the owner's commit is what meets the rule. Until S3 exempts bot PRs, the owner adds one
     commit to each Dependabot PR carrying an untagged side-task PLAYBOOK entry and runs `doc_state_sync.py --fix`,
     merges `main` first, and merges it one at a time like every other PR.

## Docs

- Made untrue by this change and fixed in the task: the three mirror sentences (decision 1) and the
  "Issues for this repo" scope (decision 2).
- Read and left alone: `BATCH23_DEFINITION.md` "Owner rulings, 2026-09-25" and `docs/agents/FINDINGS.md` (the
  F-B21-9 block) say findings are not mirrored and the sync is not built; both stay true with the mirror closed.
  `AGENTS.md` "Agent skills" / "Issue tracker" ("Issues are findings in `docs/agents/FINDINGS.md`") stays true: it
  names the agents' tracker and points at `docs/agents/issue-tracker.md`.
- `CONTRIBUTING.md` "Reporting Bugs" lists what a report needs; the bug form asks for the same, so it stays true.
- README, DEVELOPMENT, `docs/ARCHITECTURE.md`, `docs/architecture/*.md`: grepped for `ISSUE_TEMPLATE`,
  `dependabot`, issue mirror; no hit. Whether DEVELOPMENT mentions Dependabot is S2's choice.

## Delivery sequence

- [ ] Commit this plan as `docs/superpowers/plans/2026-12-04-s0-housekeeping.md`, the first commit on
  `chore/s0-housekeeping` (controller).
- [ ] Task 1 code phase (wave 1), then its landing.
- [ ] Acceptance: the pull request's CI is green (`quality-gate` success).

## Task 1: Mirror sentences, issue forms and Dependabot

**Wave:** 1
**Touches:** `AGENTS.md`, `docs/agents/issue-tracker.md`, `docs/agents/global-rules.md`,
`.github/ISSUE_TEMPLATE/bug_report.yml` (new), `.github/ISSUE_TEMPLATE/feature_request.yml` (new),
`.github/ISSUE_TEMPLATE/config.yml` (new), `.github/dependabot.yml` (new)
**After:** the plan commit
**Mode:** code (the landing commit adds the shared bookkeeping)

- [ ] **Read** each target sentence with its whole paragraph (decisions 1 and 2); `AGENTS.md` "Agent skills" for
  any further mirror claim. Read both models' `.github/ISSUE_TEMPLATE/` and `dependabot.yml` (deeper-reading and
  EXPRESSION, read only); `CONTRIBUTING.md`.
- [ ] **Edit** the three sentences to decision 1's wording and add decision 2's sentence. Nothing else changes in
  those documents.
- [ ] **Write** the four YAML files per decisions 3-6.
- [ ] **Sweep:** `git grep -n "frozen 2026-08-22"` in the three documents returns nothing (the remaining live hits
  are only the work order and dated plans, not edited), and
  `git grep -n -E "convenience index|not maintained" docs/agents/global-rules.md` returns nothing.
- [ ] **Parse:** pre-commit's `check-yaml` hook (`files: ^.*\.(yaml|yml)$`, `.github/` not excluded) parses all
  four. Also check each form's schema: `name` and `description` present; every body `type` is one of `dropdown`,
  `input`, `textarea`, `markdown`; a dropdown has non-empty `options`; each required field sets
  `validations.required`; `id`s are unique.
- [ ] **Pre-commit** on the seven files.
- [ ] **Landing (controller):** commit `chore(github): Close the findings mirror, add issue forms and Dependabot`,
  body: every `finding` issue is now closed with a link to its F-ID record, so "frozen snapshot" no longer
  describes it; outside reporters get structured forms that never ask for a key; Dependabot keeps the workflow
  actions current, pip stays on security updates. The untagged side-task entry goes directly after
  `<!-- DOCSYNC:CURRENT-BATCH-END -->` and records decision 7 and the owner's settings step; then bare
  `doc_state_sync.py --fix` (the test count does not change; AGENTS.md "Side-Task Handling"), shared files staged
  by name.

**Acceptance:** no live rule document calls the mirror a snapshot or an unmaintained index (the Sweep greps); the
three documents say the same thing; DOC010 and DOC001 pass (`docsync-check`); `check-yaml` and the schema check
pass; after merge, GitHub's "New issue" page offers both forms and a blank issue, and the Insights > Dependency
graph > Dependabot tab lists the github-actions ecosystem.

## Dispatch

| Wave | Task | Mode | Agents |
|---|---|---|---|
| 1 | Task 1 | code, then controller landing | 1 implementer, 1 reviewer |

- Peak agents: 1 implementer (with its nested gate-runner), then 1 reviewer.
- One landing. Until S3 lands, this pull request merges one at a time and merges `main` first.
- Gates (this workspace's constraints.md Gates block, by name): `pre-commit`, `docsync-check`. No `suite-core`: no
  test reads `ISSUE_TEMPLATE` or `dependabot` (grepped `tests/`), and `.github/workflows/` is unchanged. No
  `suite-subdirs`, `suite-docsync` or `frontend-gate`.

## Definition of done

- `doc_state_sync.py --check` and pre-commit pass with only the expected advisories.
- Owner, outside the plan: turn on Dependabot alerts and security updates in the repository settings.
