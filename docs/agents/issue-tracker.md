# Issue tracker: docs/agents/FINDINGS.md

Issues for this repo are **findings**. They live in `docs/agents/FINDINGS.md`
and rotate to `docs/history/findings/FINDINGS_ARCHIVE.md`. Nothing is
deleted; the archive preserves grep history.

`AGENTS.md` -> "Finding-Writing Rules" owns the format. This file says where
the tracker is and how skills use it; it does not restate the rules.

## Locations

- Active: `docs/agents/FINDINGS.md`
- Archive: `docs/history/findings/FINDINGS_ARCHIVE.md`
- Format owner: `AGENTS.md`, "Finding-Writing Rules"

## Severity

| Level | Meaning |
|-------|---------|
| P0 | Fix before next deploy or next batch |
| P1 | Next batch |
| P2 | Scaling roadmap / future consideration |
| Info | Documented design choice, no action needed now |

## Creating a finding

Place it under the matching severity heading. The heading is
`### F-<context>-<N>: <title>`. Context is a batch tag (`B18`, `B19`, `B20`,
...) or one of the source tags (`MAS`, `DOCSYNC`, `AUDIT`, `LOAD`, `SWE`,
`WORKTREE`, `DATA`, `STYLE`, `FEATURE`, `OPS`). That tag list is complete;
extend it in `AGENTS.md` rather than coining a tag here.

Include the problem statement in one sentence, a `Status:` line, and a
`Source:` line when a named audit or session produced the finding.

**The lifecycle format the gate checks for rotation eligibility:** exactly
one checkbox-bearing `- [ ] **Status:** <outcome>` line (`- [x]` once
checked), and, only when checked, exactly one `**Completed:** YYYY-MM-DD`
line with a real calendar date. A finding written as free prose (no
checkbox) is not yet eligible to rotate; that is expected, not a defect, for
findings predating this format. See DOC013-DOC018 in
`docs/architecture/documentation-tooling.md` for what each code checks --
any one of them suppresses the whole rotation rather than guessing which
reading of a contradiction is correct.

## Reading a finding

Open `docs/agents/FINDINGS.md` on demand, for one of three reasons: the task names an
`F-*` ID, you are about to raise a defect, or you are reviewing a diff. It is
not part of the bootstrap set. An ID that is no longer active is in the
archive.

## When a skill says "publish to the issue tracker"

Add a new finding to `docs/agents/FINDINGS.md` under the matching severity heading,
following `AGENTS.md`. Do not add one as a side effect of another task.

## When a skill says "fetch the relevant ticket"

Read the named `F-*` entry in `docs/agents/FINDINGS.md`. If it is absent, grep the
archive.

## Rotation

Resolved and no-action items move to the archive with a `-- RESOLVED` or
`-- NO ACTION` suffix and keep their original ID. Standing design-decision
Info items stay active until superseded. A promoted or absorbed finding keeps
a one-line pointer in the "Deferred / future-batch candidates" block so its
old ID stays resolvable.

## Relationship to GitHub

Findings are not mirrored to GitHub (owner ruling, 2026-09-25): the
committed `docs/agents/FINDINGS.md` is the tracker. The issues labelled `finding` are
all closed, each linking its F-ID record. GitHub issues may also be bug or feature reports
from outside; they are not findings. GitHub pull requests are a **review**
surface, not a request surface: every change in this repo goes through a
reviewed PR, so PRs are not triaged here.
