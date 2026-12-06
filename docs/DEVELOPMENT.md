# How I build ScrobbleScope with coding agents

I've worked on ScrobbleScope on and off for about a year and a half, usually in short bursts, and I leaned heavily on LLM coding agents the whole way through. The app itself is around 9,500 lines of Python. The tooling around it is much larger, mostly as a side effect of working with those agents. Coding agents forget everything between sessions and usually can't see what another agent did unless you wire that up yourself, so this repo keeps its memory in tracked files and uses scripts to check them.

This page explains how that setup grew into a small control plane for the repository, driven by the problems I kept hitting: agents drifting off task, losing context between sessions, onboarding different tools to the same codebase, and getting them to actually follow repo conventions. The rules themselves live in [AGENTS.md](../AGENTS.md), though writing rules down was often not enough on its own. If you just want to run the app, run the tests, or try out the local dev setup, see the [developer guide](DEVELOPER_GUIDE.md).

## Where it started

ScrobbleScope started as a single Flask file. The first commit (`0ea23135`, May 2025) is just one 906-line `app.py`. I originally built it for myself so I could look up my top albums for any given year from Last.fm, and it grew from there. As coding agents came out that spring, I started using Codex and Claude Code on it, and added `AGENTS.md` in June 2025 to write down basic conventions for them.

Early on I hit a thundering-herd bug. Because everything lived in one big `.py` file, every edit felt risky, so I put the project down for a while. I came back to it in February 2026 for a short sprint. Rate-limiter changes fixed the herd bug, and Batch 8 broke up the monolith into an application factory, Flask Blueprints, and the `scrobblescope/` package (`7737f753`). Over about seven to ten days of active work, it went from a fragile prototype to a tested, deployed, multi-module service.

Most of that speed came from running several tools at once: Claude in Claude Code, Codex, and Gemini reviewing pull requests. That same setup also made their limits hard to ignore, because I had to re-onboard them at the start of every session and keep spelling out what another agent had just done.

## The problem: every session starts from zero

Because LLMs have a finite context window and no real memory across sessions, an agent that wrote a clean refactor yesterday won't remember doing it today, and a model from another vendor certainly won't know about it. Working with coding agents during that stretch felt a lot like working with a team of engineers who all had amnesia and couldn't talk to one another.

Without some structure around that, I kept running into the same four problems:

- **Drift:** two agents editing related files with different assumptions about the current state of the repo.
- **Regressions:** an agent redoing finished work, or undoing a deliberate fix, because nothing explains why the code was written that way.
- **Token bloat:** a single catch-up document growing until it eats up the context window before the agent even starts reading code.
- **Lost reasoning:** an automated reviewer flagging working code as a bug because it has no access to the history behind it.

## Keeping the memory in the repository

My solution was to move project memory out of chat transcripts and into a small set of tracked files. Each file has one job, and I try to keep each fact in only one place, since any duplicated note eventually went stale:

- **`AGENTS.md`** holds the rules: commit format, test standards, how to start a session, and what counts as batch work. There's no project state or history in it, and it rarely changes. The wording is intentionally blunt ("Must", "Do not") because agents don't handle ambiguity well and a bad guess can easily derail a commit.
- **`docs/agents/PLAYBOOK.md`** is the work order: what's in progress, what comes next, and a short dated log of recent changes.
- **`.claude/SESSION_CONTEXT.md`** is a quick snapshot of the repo's current state: branch, test count, open risks, and module layout. A script regenerates its status block from the playbook, so a missed manual update gets fixed automatically.
- **`docs/agents/AGENT_NOTES.md`** covers my personal preferences and local setup details, so any agent on any machine starts with the same context.
- **`docs/agents/HANDOFF_PROMPT.md`** covers only the mechanics of starting and wrapping up a session. It used to include a summary of the rules, but every summary eventually went out of date, so now it just links back to `AGENTS.md`.
- **`docs/agents/FINDINGS.md`** tracks open defects and my decisions on them by ID.
- **`docs/history/` and `docs/logarchive/`** store finished batch definitions, rotated log entries, and resolved findings. Nothing gets deleted, so an agent can grep for older decisions when needed without loading all of them up front.

The log is what makes work portable across tools. I can open a fresh session with any agent from any vendor, tell it to bootstrap, and it reads what changed recently and why before touching any code. It does cost some extra tokens at session start, which I think is a fair trade-off. Over time I also started running multiple agents side by side on separate tasks, each picking up from the others' playbook entries while following the same rulebook in `AGENTS.md`.

Most agent workflows still treat the chat transcript as the source of truth: whichever window has the longest history knows the project. That breaks down as soon as you close the session, switch tools, compact the context, or take a few weeks off, and this project has been through all of those many times. Newer agents are better at keeping their own memory of a repo, but handing work from one vendor's tool to another still requires a record that lives outside any single tool.

## Batches and work packages

Work is grouped into batches, and each batch is broken into smaller work packages (WPs). Before a batch begins, I commit a `BATCHN_DEFINITION.md` file at the repo root with its acceptance criteria. Having a written target in the repo kept agents focused and curbed scope creep much better than prompt instructions ever did. Once a batch wraps up, that file moves to `docs/history/definitions/`.

Looking back, the whole setup maps pretty cleanly onto a normal software delivery process:

| Software process | ScrobbleScope |
|---|---|
| Sprint or milestone | Batch (for example, Batch 7: persistent metadata layer) |
| Definition of done | The batch definition's acceptance criteria |
| Stand-up | `.claude/SESSION_CONTEXT.md` Section 1 |
| Retrospective | Each PLAYBOOK entry's deviations and lessons |
| Continuous integration gate | The GitHub Actions Quality Gate |
| Code review | Review of each task, plus automated reviewers on the pull request |
| Release | A merge to `main`, which deploys to Fly.io |

The main difference from a human team is the lack of continuity between sessions. That forced me into much stricter documentation habits than I'd bother with on a solo project otherwise, simply because every undocumented decision tended to cost me later when a new session reopened a settled question or refactored code that was working fine.

## Why a script rotates the log

The playbook log has to stay short, otherwise it runs right back into the token-bloat problem. Early on I let agents trim PLAYBOOK Section 4 by hand, and every one of them did it a little differently. I tried manual rotation three times and it broke in a new way each time: entries archived that should have stayed active, entries duplicated across files, and stray notes left behind after the section they referred to had moved. Worse, these mistakes were easy to miss because the Markdown still rendered fine unless you sat down and read every line. Leaning on a single source of truth helped cut down on repetition, but the rotation itself needed to be automated.

You can't keep asking LLMs to shuffle fifty-line Markdown blocks between files and expect them not to corrupt something eventually, and it's a waste of tokens for work a plain script can do. I wrote the first version of `doc_state_sync.py` (`a7f2dc05`) in February 2026. It parses Section 4 of `PLAYBOOK.md` into typed entries with a fingerprint for each one, keeps the current batch's entries in place, moves older ones to the archive without deleting anything, and deduplicates them by fingerprint. Archive pages cap out at 500 lines so searches return readable chunks instead of one giant file.

That script eventually grew into the `scripts/docsync/` package. As new failure modes popped up, I added checks across the live docs for dead links, contradictions between the playbook and the dashboard, and shared values that need to stay in sync. Each check emits a stable diagnostic code like `DOC001`, and blocking codes fail the pre-commit hook and CI.

Writes go through a small transaction layer. A lock ensures only one run writes at a time; before touching disk, the script verifies none of the files it read have changed, saves the originals to a journal, and swaps each file in atomically. If a run gets killed mid-write, the journal stays behind and the next run either recovers from it or refuses to proceed, so the docs won't be left half-written. It isn't full ACID (the lock only covers one filesystem and there's no fsync after each write), just atomic swaps with invariant checks.

## Rebase merges and the worktree guard

To keep active work from messing up my main checkout, I run longer batches in linked git worktrees. That ran into an annoying quirk with GitHub's rebase merges: once a PR merges, `main` has the changes under new commit SHAs while the local branch still points to the old ones. Git reports the branch as both ahead and behind even though the files are identical. That bit me after PRs #163, #165, and #168, and twice the stale branch ended up producing a phantom or reverse-direction follow-up PR.

To catch that early, `scripts/dev/check_worktree_alignment.py` checks both commit ancestry and file trees. If a branch has diverged from `main` but the trees are identical, it's almost certainly leftover state from a rebase merge; if the trees actually differ, there's real unmerged work that needs a different fix. The script is read-only and never resets or switches branches on its own, since rewriting history should require explicit approval. It runs as an advisory pre-commit hook rather than a blocking one, otherwise it would block normal commits on feature or stacked review branches.

## A browser gate that measures the page

Checking screenshots or inspecting class names doesn't catch much when a page is actually broken; a test that looks for a `className` will happily pass even if the stylesheet failed to load. Instead, `scripts/dev/frontend_gate.py` spins up the real Flask app on a free loopback port, drives Chromium and Firefox, and inspects computed styles and rendered geometry directly.

It checks colour contrast after alpha compositing against every background surface a foreground colour can sit on, verifies touch targets are at least 44 px on touch profiles, and checks layout across mobile, 1080p, 1440p, 4K, and wide-touch viewports. It also checks that each page loads only one framework stylesheet, because daisyUI, Tailwind, and an older Bootstrap file all define `.btn` and `.card` and silently clobber each other if more than one loads. When something fails, the output reports the browser, the check, the viewport profile, and the measured value against the expected limit. The goal was to get deterministic checks for accessibility rules and keep the frontend from drifting once the design was settled.

## Judging review suggestions against history

Automated reviewers only see a snapshot of the diff, so they have no way of knowing when an odd-looking line is there to fix a real bug. After the Batch 12 audit, for instance, Gemini flagged a `getComputedStyle` call in `results.js` as redundant. That line was actually working around a dark-mode bug in the `html2canvas` JPEG export, where saved images came out with the wrong background without it. The reviewer couldn't see the bug history, the session that fixed it, or the test covering it, so I declined the comment, noted why in the log, and left the code alone.

The same thing comes up with constants that look like arbitrary magic numbers but match the Fly.io setup, or tests that look redundant on the surface while guarding a specific production failure. Because of that, every review suggestion gets weighed against the repo's history, and whether I apply it or turn it down, the reason goes into the log so the next agent or reviewer doesn't raise the same point again.

## What did not work at first

A few early ideas didn't hold up:

- **One long status file:** early sessions relied on a single `STATUS.md` that ballooned to around 400 lines and chewed through the context budget before any code got read. Splitting it into the playbook, the dashboard, and the archive solved that.
- **Unwritten rules:** before `AGENTS.md`, agents routinely skipped tests before committing, missed the commit format, or wrote "Added X" instead of "Add X". Writing the rules down gave me something concrete to point at and eventually enforce.
- **Hand-managed archives:** letting agents trim the log manually led to duplicate entries and broken section markers. The pre-commit hook now catches those mistakes before they get committed.
- **A thread that started a thread:** the original background runner spawned a thread whose job was to spawn another thread for the asyncio event loop, which behaved unpredictably under load. Batch 3 ripped it out under its own batch definition and acceptance criteria.

## How the workflow changed as the agents changed

As the agents gained new features, the workflow shifted with them. Once agents could spawn subagents, I moved to a single controller session that farms out small, scoped jobs to separate helpers: one implements a task from the plan, another reviews it, another runs the local gates, and another watches CI. Plans get broken into chunks small enough to review on their own, and every task gets an independent pass before landing. For larger changes I bring in other models as outside reviewers, and a script checks CI status directly instead of relying on an agent to eyeball the logs.

The test suite needed a similar cleanup after getting tangled over time. In late 2026, Gemini went through it module group by module group and rewrote it around a simpler rule: one test per intended behaviour (PRs #296 to #302 and #305).

## What it costs

The overhead isn't small: there is now more code in the tooling than in the app itself. Here are the line counts across tracked files at commit `c6b32444` (measured in December 2026):

| Part | Lines |
|---|---|
| Application (`scrobblescope/` and `app.py`) | 9,450 |
| Documentation sync (`scripts/docsync/`, its wrapper, the commit preflight and the hook installer) | 9,479 |
| Worktree guard | 1,187 |
| Frontend browser gate | 14,044 |
| Tests for those three tools | 21,618 |

On top of that, every session spends tokens reading the bootstrap docs, and every commit requires a log entry and a full validation pass. The payoff is that I can open a fresh session with any tool, point it at a handful of files, and have it pick up work it never saw, with the reasoning behind months-old decisions still sitting right there in the repo.

## Where it goes next

Eventually I want to pull this workflow out of ScrobbleScope so I can reuse it on other projects. That's why I've kept hardening it gradually rather than patching things with one-offs, and why repo-specific settings live in config files (`config/docsync.toml` and `config/frontend_gate_checks.toml`) instead of being hardcoded. A sibling project, `font-kit-studio`, already runs a port of the browser gate in its CI, though without the docsync or worktree-guard pieces.

Pulling the rest out will be its own future batch whenever I get around to it. Two deferred plans sketch out the work: `docs/superpowers/plans/2026-09-12-repository-agnostic-plan-spec-guards.md` and `docs/superpowers/plans/2026-09-12-reusable-frontend-ci-verification-components.md`. In the meantime, keeping repo-specific details in config files should make that extraction straightforward when the time comes.

## Tracing a decision

If you want to trace why something in this repo was built a particular way:

1. Check the batch definition in `docs/history/definitions/` for the acceptance criteria written before work started.
2. Search `docs/agents/PLAYBOOK.md` Section 4 and `docs/logarchive/` for dated entries around that period.
3. Search `docs/history/logs/` and `docs/history/findings/` for older logs and resolved defects.
4. Check `AGENTS.md` for the rules that applied to those commits.
