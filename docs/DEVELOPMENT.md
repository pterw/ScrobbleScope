# How I build ScrobbleScope with coding agents

I have built ScrobbleScope for about a year and a half, almost entirely with LLM coding agents. The application is about 9,500 lines of Python. The tooling around it is about 24,700 lines, and this page explains why. Coding agents forget everything between sessions and cannot see each other's work, so the project keeps its memory in the repository and uses scripts to check that memory.

This page is the reasoning, written for anyone curious about how agentic coding behaves on a real project over a long time: where it drifts, what it forgets, and what I built to stop both. The rules that agents follow live in [AGENTS.md](../AGENTS.md), and nothing here overrides them. To set up, run and test the project, read the [developer guide](DEVELOPER_GUIDE.md).

## Where it started

ScrobbleScope began as one Flask file. The first commit, `0ea23135` in May 2025, holds a single 906-line `app.py`. I adopted coding agents as they came out that spring, Codex and Claude Code first, and added `AGENTS.md` in June 2025 to give them house rules.

The project stalled once. A thundering-herd bug and the size of that one file made every change risky, and I set it aside. In February 2026 I came back to it in a compressed sprint. Rate-limiter changes fixed the herd, and Batch 8 replaced the monolith with an application factory, Flask Blueprints and the `scrobblescope/` package (`7737f753`). The app went from a fragile prototype to a deployed, tested, multi-module service in about seven to ten days of active work.

That speed came from running several agents at once: Claude in Claude Code, Codex, and Gemini reviewing pull requests. It also made the agents' limits obvious.

## The problem: every session starts from zero

An LLM has a finite context window and no memory between sessions. A model that produced a clean refactor yesterday does not know it did so today, and a model from another vendor never knew. I was working with a team of engineers who all had amnesia and could not talk to each other.

Left unmanaged, that produced four failures:

- **Drift**: two agents edit related files with different ideas of the current state
- **Regression**: an agent redoes finished work, or reverses a deliberate fix, because no record says why the code looks the way it does
- **Token bloat**: one catch-up file grows until it fills the context window before any work starts
- **Lost reasoning**: a review tool flags code as wrong because it cannot see the bug history behind it

## Keeping the memory in the repository

The answer was to move the project's memory out of chat transcripts and into a small set of tracked files. Each file has one concern, and each fact lives in exactly one place, because every copy I allowed drifted from its original:

- **`AGENTS.md`** holds the rules: commit format, test quality, how to start a session, what counts as batch work. It holds no state and no history, and it rarely changes. Its language is strict ("Must", "Do not") because an agent handles ambiguity badly and a wrong guess can scope a commit wrongly.
- **`docs/agents/PLAYBOOK.md`** holds the work order: what is in progress, what is next, and a short dated log of recent work.
- **`.claude/SESSION_CONTEXT.md`** is a dashboard of current state: branch, test count, risks, module structure. A script rebuilds its status block from the PLAYBOOK, so a forgotten update corrects itself.
- **`docs/agents/AGENT_NOTES.md`** holds my preferences and the local setup, so every agent on every machine reads the same ones.
- **`docs/agents/HANDOFF_PROMPT.md`** holds only what is unique to starting and ending a session. It used to summarise the rules, and every summary drifted, so it now points at `AGENTS.md` instead.
- **`docs/agents/FINDINGS.md`** tracks open defects and my rulings on them by ID.
- **`docs/history/` and `docs/logarchive/`** hold finished batch definitions, rotated log entries and resolved findings. Nothing is deleted, so an agent can search past decisions without loading them into its context.

The log is what makes the work transferable. I can ask any agent, from any vendor, to bootstrap, and it reads what was done recently and why before it touches anything. Claude and Gemini now work on this repository side by side on separate tasks, and each picks up from the other's PLAYBOOK entries. The house rules stay the same for every agent because they live in one file that every agent reads first.

Most agentic workflows treat the conversation as the memory: whoever holds the longest transcript knows the project. That works until the session ends. A tool switch, a context compaction or a gap of a few weeks loses it, and this project has gone through all three many times. Today's agents keep better memory of a repository on their own, but handing work from one agent to another still needs a record that sits outside any one tool.

## Batches and work packages

Work happens in batches, and each batch is split into work packages (WPs). Before a batch starts, its `BATCHN_DEFINITION.md` is committed at the repository root with its acceptance criteria. That gives a later agent an unambiguous target and stops scope creep halfway through. It anchored the agents far more solidly than instructions in a prompt did. At close-out the definition moves to `docs/history/definitions/`.

Looking back, the structure maps onto an ordinary delivery process:

| Software process | ScrobbleScope |
|---|---|
| Sprint or milestone | Batch (for example, Batch 7: persistent metadata layer) |
| Definition of done | The batch definition's acceptance criteria |
| Stand-up | `.claude/SESSION_CONTEXT.md` Section 1 |
| Retrospective | Each PLAYBOOK entry's deviations and lessons |
| Continuous integration gate | The GitHub Actions Quality Gate |
| Code review | Review of each task, plus automated reviewers on the pull request |
| Release | A merge to `main`, which deploys to Fly.io |

The difference from a human team is the amnesia. It forced an unusually strict documentation discipline, and the reason was cost: an undocumented decision meant a later session reopened a solved problem or refactored working code.

## Why a script rotates the log

The log has to stay short or it becomes the token-bloat failure. Early on, agents trimmed PLAYBOOK Section 4 by hand, and each did it differently. I tried manual rotation three times, and each attempt failed in a new way: an entry archived that should have stayed, an entry duplicated across the boundary, and a stale remark left behind after the text it described had moved. All three failures were silent, because the document still rendered and nothing told the reader it was now wrong.

You cannot ask an LLM to move fifty-line Markdown sections between files indefinitely without getting corruption, so I stopped asking for care and built a mechanism. The first version of `doc_state_sync.py` (`a7f2dc05`) arrived in February 2026. It parses Section 4 into typed entries with a fingerprint each, keeps the current batch's entries, moves older ones to the archive without deleting anything, and removes duplicates by fingerprint. Archive pages are capped at 500 lines, so a search returns readable Markdown instead of one enormous file.

The script grew into the `scripts/docsync/` package. It now also checks the live documents against each other: dead references, contradictions between the PLAYBOOK and the dashboard, and declared values that must match across files. Each problem has a stable code, such as `DOC001`, and a blocking code stops the commit. It runs as a pre-commit hook and in CI.

Every write goes through a small transaction layer. A lock allows one writer. The run proves that every file it read is unchanged, records the original content in a journal before the first write, and replaces each file atomically. A run killed halfway leaves the journal, and the next run either replays it or refuses. A crash can lose a whole run, but it cannot leave the documents half written. I describe this as atomic and invariant-checked, and I stop short of calling it ACID: the lock covers one filesystem, and there is no fsync after each write.

## Rebase merges and the worktree guard

I work in linked git worktrees, so a long batch stays apart from my main checkout. After a GitHub rebase merge, `main` holds the work under new commit IDs while the branch still points at the old ones. Git then reports the branch as both ahead and behind, even when its files are identical to `main`. This happened after PRs #163, #165 and #168, and on two of those cycles the stale branch led to a phantom or reverse-direction follow-up PR.

The guard, `scripts/dev/check_worktree_alignment.py`, compares two things: commit ancestry and file trees. Divergence with identical trees is usually what a rebase merge leaves behind. Divergence with different trees is real work and needs a different remedy. The guard reads and reports only. It never resets or switches a branch, because those actions rewrite history and need my approval. It runs as an advisory pre-commit hook, because a blocking gate would refuse every commit on a feature or stacked review branch.

## A browser gate that measures the page

Screenshots and class-name checks pass while a page is wrong. A probe that reads a `className` passes against a stylesheet that never loaded. So the frontend gate, `scripts/dev/frontend_gate.py`, starts the real Flask app on a free loopback port, drives Chromium and Firefox, and reads computed values and real geometry instead.

It checks contrast after alpha compositing against every surface a colour can sit on, requires touch targets of at least 44 px on touch profiles, and lays the page out at mobile, 1080p, 1440p, 4K and wide-touch sizes. It also requires each page to load exactly one framework stylesheet, because daisyUI, Tailwind and an old Bootstrap file all define `.btn` and `.card`, and when two load, one wins silently. A failure names the browser, the check, the profile and the measured value against its limit.

## Judging review suggestions against history

Automated reviewers see a snapshot of the code. They cannot see which odd-looking line fixes a real bug. After the Batch 12 audit, Gemini's code review flagged a `getComputedStyle` call in `results.js` as redundant. The call patched a dark-mode bug in the `html2canvas` JPEG export: without it, the saved image came out with the wrong background. The reviewer had no access to the bug's history, the session where the fix was built, or the test that checked it. I rejected the suggestion and recorded why in the session log, and the code stayed.

The same thing happens with constants that look like magic numbers but match the Fly.io deployment, and with tests that look vacuous but guard against one specific production failure. So every review suggestion gets logged and judged against the recorded history, then applied or declined with the reason written down. The next agent, or the next reviewer, then finds the reasoning instead of repeating the suggestion.

## What did not work at first

Four approaches failed before the current one settled:

- **One long status file**: early sessions shared a single `STATUS.md` that grew to about 400 lines and used most of the context budget before any code was read. Splitting it into the PLAYBOOK, the dashboard and the archive fixed that.
- **Unwritten rules**: without `AGENTS.md`, agents committed without running tests, used the wrong commit format, or wrote "Added X" instead of "Add X". Written rules made these failures reproducible, and then preventable.
- **Hand-managed archives**: agents trimming the log by hand duplicated entries and moved them across the boundary markers. The pre-commit hook now catches this before it lands.
- **A thread that started a thread**: the original background task started a thread to start another thread for the asyncio event loop, and it behaved unpredictably under load. Batch 3 removed it, with its own definition and acceptance criteria.

## How the workflow changed as the agents changed

The control plane grew with the tools. Once agents could dispatch other agents, I moved to one controller session that hands small, scoped jobs to typed helpers: one writes a task from a plan, another reviews it, another runs the gates, and another watches CI. Plans are cut into tasks small enough to review on their own, and every task gets an independent review before it lands. Other models read large changes as outside auditors, and a script decides whether CI passed instead of an agent reading the logs.

The test suite went through the same correction. It had grown tangled. In late 2026 Gemini audited it and rewrote it module group by module group, aiming for one test per intended behaviour (PRs #296 to #302 and #305).

## What it costs

The tooling is larger than the application. These counts are lines in the tracked files at commit `c6b32444`, measured in December 2026:

| Part | Lines |
|---|---|
| Application (`scrobblescope/` and `app.py`) | 9,450 |
| Documentation sync (`scripts/docsync/`, its wrapper, the commit preflight and the hook installer) | 9,479 |
| Worktree guard | 1,187 |
| Frontend browser gate | 14,044 |
| Tests for those three tools | 21,618 |

Agents also spend tokens reading the bootstrap documents at the start of every session, and every commit pays for a log entry and a full validation run. In return, a session from any vendor can start cold, read a short list of files and continue work it never saw, and a decision made months ago still has its reason written down.

## Where it goes next

I want to lift this workflow out of ScrobbleScope and reuse it for other applications. That is why the hardening has been gradual instead of one-off, and why repository facts live in configuration files (`config/docsync.toml` and `config/frontend_gate_checks.toml`) instead of in the code. The sibling project font-kit-studio already reuses a port of the browser gate in its CI, without the docsync or worktree-guard parts.

The extraction is its own future batch and has no date yet. Two deferred plans describe it: `docs/superpowers/plans/2026-09-12-repository-agnostic-plan-spec-guards.md` and `docs/superpowers/plans/2026-09-12-reusable-frontend-ci-verification-components.md`. Until then, new tooling keeps its repository facts in configuration, so the extraction stays cheap.

## Tracing a decision

To find out why something in this repository is the way it is:

1. Read the batch definition in `docs/history/definitions/` for the acceptance criteria written before the work started.
2. Search PLAYBOOK Section 4 and `docs/logarchive/` for dated entries around that time.
3. Search `docs/history/logs/` and `docs/history/findings/` for older entries and resolved defects.
4. Read `AGENTS.md` for the rules that governed the commits.
