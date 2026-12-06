# S2 Documentation Accuracy and Root Hygiene Implementation Plan

> **For agentic workers:** steps use checkbox (`- [ ]`) syntax. Each task is executable from its own section
> plus the "Global Constraints" section, `.superpowers/sdd/2026-12-04-backlog-assessment/constraints.md` (when
> present) and `AGENTS.md`. The brief builder (`C:/ssw/tools/taskbrief.py`) carries exactly those two plan
> sections. The Dispatch section gives a Claude route and a Gemini (Orchestrator mode) route.

**Goal:** Make the repository's documentation true at the commit it ships with: README prose and screenshots,
the Mermaid diagrams (streamgraph, precheck limiter, refused branch), `DEVELOPMENT.md`'s lost control-plane
story, four root files moved out of the root, and PLAYBOOK Section 3 cleared of merged work.

**Architecture:** Docs only, plus four PNG files and two comment lines in `fly.toml`. Six tasks in three waves,
then the pull request. Wave 1 moves the files (T1) and captures screenshots (T2) in parallel. Wave 2 rewrites
three disjoint documents (T3 `docs/DEVELOPMENT.md`, T4 `README.md`, T5 the architecture diagrams). Wave 3 is
bookkeeping (T6). The controller then runs "Pull request and merge" (no task, no code).

**Branch:** `docs/s2-readme-diagrams`, cut from `main` at BASE `2a19317bc72bddb57378ae9bf13677a4a3e1a356`. This
plan is its first commit, as `docs/superpowers/plans/2026-12-05-s2-docs-and-root-hygiene.md`. Side task: no
batch tag, no batch renumbering.

## Out of scope

- Any code, template, static or test change. If a task finds the code wrong, it records the defect in its
  report; it does not fix it.
- Old plans and specs under `docs/superpowers/plans/` and `docs/superpowers/specs/`. They are point-in-time
  records. Settled 1 shows docsync does not flag them after the moves.
- Edits to `BATCH23_DEFINITION.md` (held batch; owner ruling O-S2-6). See Settled 3.
- The six unreferenced 2560-wide PNGs in `docs/images/`. They are reported, not deleted.
- A tracked screenshot tool. The capture script lives in scratch and is deleted (KISS: four images, captured
  once per README rewrite; a tracked tool would need its own tests and maintenance).
- A larger image or a video recording of the pipeline to the results page, or of the streamgraph and heatmap,
  below the README screenshot table. The owner has planned it for later (O-S2-6).

## Global Constraints

- Owner rulings O-S2-2..6 (2026-12-05) are settled. Scope per O-S2-2; root moves per O-S2-3; screenshots:
  account `flounder14`, real key, higher resolution, **no compression**; the owner's two README sections keep
  the owner's wording with exactly two claim changes (O-S2-5); PR #292's two-column screenshot table stays and
  `BATCH23_DEFINITION.md` is not edited (O-S2-6).
- `AGENTS.md` binds: "Commit Rules", "Side-Task Handling", "Markdown Authoring Rules" (ASCII only, straight
  quotes, `...`), and `docs/agents/global-rules.md`. Stage paths by name. Never stage `.superpowers/`. Never
  edit a file in place with `sed -i`.
- Every Mermaid sequence diagram uses commas, never `;`, in message text.
- Every changed file that carries a `Last updated:` line gets the commit date in the same commit (AGENTS.md
  "Commit Rules", the documentation list). At BASE those files among this plan's targets are `README.md:8` and
  `docs/architecture/heatmap-sequence.md:3`; `.claude/SESSION_CONTEXT.md:3` is written by T6.

### Moved paths (T1 produces them; every later task uses them)

- `CONTRIBUTING.md` -> `.github/CONTRIBUTING.md`
- `CODE_OF_CONDUCT.md` -> `.github/CODE_OF_CONDUCT.md` (moved together, so `CONTRIBUTING.md:58`'s relative
  `](CODE_OF_CONDUCT.md)` stays valid)
- `DEPLOY.md` -> `docs/DEPLOY.md`
- `DEVELOPMENT.md` -> `docs/DEVELOPMENT.md` (moved together with DEPLOY, so its `](DEPLOY.md)` links stay valid)
- Everything else stays at the root (O-S2-3 list).
- New text in a file docsync scans (AGENTS.md, PLAYBOOK, SESSION_CONTEXT, FINDINGS, AGENT_NOTES, the agent
  docs) cites the full new path in backticks, `docs/DEVELOPMENT.md`, `docs/DEPLOY.md`, never the bare name:
  DOC001 flags a backticked name that matches a tracked file only by a different path
  (`scripts/docsync/integrity.py:1046-1076`).

### Shared files and the landing commit

Every task's landing commit writes the shared files; no task lists them in its Touches. The shared files are
`docs/agents/PLAYBOOK.md`, `.claude/SESSION_CONTEXT.md`, `docs/agents/FINDINGS.md`, the archives and the
`[test_count]` pin in `config/docsync.toml`. A code phase never touches them. Every commit this plan makes
(each task landing and the execution-record commit) runs AGENTS.md "Procedure before every commit" in full,
in this order. The lander:

- [ ] adds a dated entry directly after `<!-- DOCSYNC:CURRENT-BATCH-END -->` in PLAYBOOK Section 4, untagged
  (AGENTS.md "Side-Task Handling")
- [ ] runs `"C:/Users/peter/Python Projects/ScrobbleScope/.venv/Scripts/python.exe" -m pytest -q` (the full
  suite, about 2.5 minutes: `3136 passed in 149.03s` at the plan commit) and notes the count N
- [ ] runs `python scripts/doc_state_sync.py --fix --test-count N` when N differs from the pin (`3136` at
  `config/docsync.toml:742`), bare `--fix` otherwise
- [ ] stages the shared files by name with the task's files
- [ ] runs `pre-commit run --all-files` (not `--files`); re-stages by name any path a hook rewrote
- [ ] runs `python scripts/doc_state_sync.py --check`: exit 0
- [ ] makes one commit

A code-phase task drafts the entry text in its report's Handoff section; the lander pastes it. A harness
without landing scripts does the same by hand, in the order above.

### Gates and expected advisories

Two levels, so a code phase stays fast and every commit still meets AGENTS.md:

- **Code phase** (a scratch worktree, no commit): run the two scoped checks below on the files it changed.
- **Landing** (every commit): the full procedure in "Shared files and the landing commit" above, which
  includes `pytest -q` and `pre-commit run --all-files`.

```bash
"C:/Users/peter/Python Projects/ScrobbleScope/.venv/Scripts/pre-commit.exe" run --files <changed files>
"C:/Users/peter/Python Projects/ScrobbleScope/.venv/Scripts/python.exe" scripts/doc_state_sync.py --check
```

These advisories are expected and are not defects: `WARNING: Root BATCH file detected: BATCH23_DEFINITION.md`,
the two `WARNING DOC024` lines (findings archive pages) from `doc_state_sync.py --check`, and `ERROR WT012` /
`WARNING WT010` from the worktree hook in `pre-commit` when it runs in a detached scratch worktree. The
post-landing gate-runner (Claude route) stays scoped: it runs `pre-commit` and `docsync-check` and not
`suite-core`, `suite-subdirs`, `suite-docsync` or `frontend-gate`, because no task changes a path in their
`when:`. The full `pytest -q` in the landing procedure still runs on every commit.

### Link check (`linkcheck`)

docsync does not check Markdown link targets (a scratch move at plan time left eight broken relative links
unflagged by `doc_state_sync.py --check`), so every task that edits Markdown runs this check on
the files it changed. Save it once as `<scratch>/linkcheck.py`, then run
`python <scratch>/linkcheck.py <file> ...` from the repository root. It prints each relative Markdown link,
`src=` or `href=` target outside fenced code whose file does not exist, and exits 1 if any:

```python
import re, sys, pathlib
bad = 0
for f in sys.argv[1:]:
    p = pathlib.Path(f)
    fenced = False
    for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        targets = re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", line)
        targets += re.findall(r'(?:src|href)="([^"#]+)"', line)
        for t in targets:
            if "://" in t or t.startswith("mailto:"):
                continue
            if not (p.parent / t).exists():
                bad += 1
                print(f"{f}:{n}: missing {t}")
sys.exit(1 if bad else 0)
```

Expected: exit 0.

### Mermaid validation

Every edited Mermaid block is validated before its task commits:

- Claude: the controller runs `validate_and_render_mermaid_diagram` on each edited block and reads `valid`.
- Any other harness: save the block's body (without the fences) as `<scratch>/<name>.mmd` and run, under the
  browser lock because Mermaid CLI drives a headless browser:

```bash
"C:/Users/peter/Python Projects/ScrobbleScope/.venv/Scripts/python.exe" C:/ssw/tools/with_browser_lock.py npx.cmd -y -p @mermaid-js/mermaid-cli mmdc -i <scratch>/<name>.mmd -o <scratch>/<name>.svg
```

  On Windows the lock starts the command without a shell, so name `npx.cmd`, not `npx`. "Valid" means `mmdc`
  exits 0. Acceptance lines that say "valid" mean either form.

### Prose rules for rewritten paragraphs (T3, T4, T5)

Source: the vercel-labs writing-guidelines skill (`command.md`, fetched 2026-12-05), filtered for this
repository. Where it conflicts with `AGENTS.md` "Markdown Authoring Rules", the repository wins.

Apply:
- Active voice. Address the reader as "you"; steps are imperative.
- Sentences under about 20 words. Present tense. "We" only for a deliberate project choice.
- No rhetorical questions. Each sentence parses on one read.
- Banned words: easy, simple, simply, quick, very, just, really. Replace weasel words (significantly, many,
  often, typically, generally) and vague quantifiers with a measured figure and its source.
- Literal verbs, not metaphor verbs (moves through, lands, carries, hits).
- No recap transitions, stop-start fragments, spec-sheet voice (provides, is configurable, employs), cold-open
  paragraphs, personified artifacts or template framing.
- Headings in sentence case and descriptive (no bare "Overview", "Notes", "Caveats").
- Every page opens with a short summary paragraph; every major section opens with a summary sentence.
- Spell out acronyms and define terms on first use.
- Paragraphs of 2 to 4 sentences, one idea each.
- Three or more list-shaped items become a list introduced with a colon; no period after a fragment item;
  `- **Term**: description` form.
- Code blocks carry a language tag and a prose line saying what they do; at most about 25 lines.
- Units: a space and an uppercase unit (`64 KB`, `200 ms`); seconds bare (`30s`).
- Bold only for a UI element or a critical fact. Inline code for paths, identifiers and commands.
- Anchor text names the destination; no bare URLs, no "here".
- No `---` horizontal rules between sections.

Repository overrides:
- ASCII only: straight quotes, `...` not the ellipsis character.
- No dash as punctuation: rephrase with a colon, comma or full stop. No `--` in new prose.
- Keep the hard-wrapped Markdown; do not reflow untouched paragraphs.
- The owner's two README sections (in T4) are exempt apart from the two changed claims.

## Frozen interfaces between tasks

For reviewers; each task restates what it needs, so a task brief does not depend on this section.

1. **Moved paths:** Global Constraints, "Moved paths".
2. **Screenshots (T2 produces; T4 consumes):** the four file names, PNG only, device scale factor 2, every IHDR
   width at least 1280 px, README display `width="400"` inside PR #292's two-column table, each image a link to
   itself. The full rules are written out, identically, in T2 and T4 under "Screenshot rules".
3. **Diagram files (T5 owns; T4 owns the README block):** `docs/architecture/runtime-system.md`,
   `docs/architecture/heatmap-sequence.md`, `docs/architecture/top-albums-sequence.md`, `docs/ARCHITECTURE.md`
   (date line only). `README.md` L60-85 Mermaid block belongs to T4. `development-cycle.md` and
   `documentation-tooling.md` cite neither moved file at BASE and stay unchanged.

## Settled questions (answered at plan time, with evidence)

1. **Old plans and specs need no repointing.** Scratch clone at BASE, `git mv` of the four files, then
   `.venv/Scripts/python.exe scripts/doc_state_sync.py --check`: exit 1 with exactly one error,
   `ERROR DOC001 AGENTS.md:500 -- Concrete Markdown reference `DEPLOY.md` names a tracked file.` After changing
   that line to `docs/DEPLOY.md`: exit 0, `doc_state_sync check passed (current_batch_entries=0,
   kept_non_current=4, rotated=0).` The 40+ hits in dated plans and specs raise nothing; they stay as written.
   The mechanism: DOC001 scans only AGENTS.md, the four agent documents, SESSION_CONTEXT and the active batch
   definition (`scripts/docsync/integrity.py:1046`, `documents_to_scan`); `docs/superpowers/` is never scanned.
2. **docsync does not check Markdown link targets.** In the same clone the moved state left broken links
   unflagged: `README.md:38`, `:217`, `:350` `](DEPLOY.md)`; `docs/DEVELOPMENT.md:3` `](README.md)` and
   `](docs/ARCHITECTURE.md)`, `:23` `](README.md#getting-started)`, `:65` `](docs/agents/AGENT_NOTES.md)`,
   `:80` `](docs/ARCHITECTURE.md)`;
   `.github/CONTRIBUTING.md:48` `](README.md#getting-started)`. `docs/README.md` does not exist, so a stale
   `](README.md)` in `docs/` is a dead link, not a wrong one. Hence the link check in Global Constraints.
3. **`BATCH23_DEFINITION.md:273`** is a ticked WP-0 checkbox ("Root cleanup ... Done 2026-09-24") that lists
   `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `DEVELOPMENT.md` and `DEPLOY.md` among files that "stay at the
   root". It records what that cleanup did, not a standing rule; O-S2-3 supersedes it for these four files.
   Owner ruling O-S2-6: no edit there; T1's log entry says O-S2-3 supersedes it. Consequence: DOC001 scans the
   active batch definition (`scripts/docsync/integrity.py:1046-1076`), so when Batch 23 is un-held its line
   273 raises four DOC001 errors until it cites the moved paths. T6 records that precondition in PLAYBOOK
   Section 3's Batch 23 hold bullet (`docs/agents/PLAYBOOK.md:120-124` at BASE).
4. **CI docs-only classification** (`scripts/dev/ci_jobs.py:14-24`: a path is docs if it starts with `docs/` or
   `.superpowers/`, equals `config/docsync.toml`, or ends with `.md`). Run in the scratch clone,
   NUL-separated paths on stdin to `python scripts/dev/ci_jobs.py docs-only`:
   - the four moves plus `AGENTS.md`, `README.md` -> `true` (`.github/*.md` count through the `.md` rule)
   - `README.md` plus a `docs/images/*.png` -> `true`
   - `DEPLOY.md`, `docs/DEPLOY.md`, `fly.toml` -> `false`

   So T1's `fly.toml` comment edit makes the whole pull request non-docs-only, and the `browser` job runs on
   every head (about 5 minutes more per run). It does not affect S4a acceptance (b) (cancel-in-progress). It
   does mean this PR cannot serve as the ci-parallel-jobs plan's acceptance (b2) ("first docs-only pull
   request", `docs/superpowers/plans/2026-10-31-ci-parallel-jobs.md:50`, already ticked). Accepted: keeping
   `fly.toml`'s comments true outweighs 5 minutes.
5. **`AGENTS.md:500`** (Anti-pattern 16), **`docs/AGENT_DOC_MAP.md:93`** (the root sentence) and
   **`:99-104`** (four table rows and one prose line) are live and change in T1. **`fly.toml:10`** and **`:16`**
   comments cite `DEPLOY.md` and change in T1.
6. **No test reads a moved path.** `git grep -lE 'DEVELOPMENT\.md|DEPLOY\.md|CONTRIBUTING\.md|CODE_OF_CONDUCT\.md'
   -- tests scripts config .github .pre-commit-config.yaml Dockerfile .dockerignore pyproject.toml` returns only
   `tests/test_docsync_integrity.py` (line 104, a fixture URL `https://example.com/CONTRIBUTING.md`).
7. **README declared value site:** `config/docsync.toml:535-538` declares `README.md` pattern `last (\d+) days`
   expect `365`. At BASE it matches `README.md:79`, `:111`, `:366`. `docs/architecture/heatmap-sequence.md` is
   declared at `config/docsync.toml:546` (its "365 days" at `:70`). Every match must keep saying 365.
   `scripts/dev/_frontend_gate_layout.py` reads nothing from `README.md` (its only "README" is a comment about
   `docs/design/README.md`), so no README edit triggers the frontend gate.
8. **The Pro note is already on `main`:** `README.md:256-258`, commit `df9daf2f` (2026-12-05, "fix(routes):
   Refuse a refused key and note the Pro key in docs"). The card's "Add the Pro note" needs no work.
9. **PR #292 is CLOSED, unmerged** (`gh pr view 292`: state CLOSED). Its commit `9c6c57b7` (2026-11-10, branch
   `origin/docs/readme-update`, README only, +27/-13) has parent `b45a0d72`. `git merge-tree --write-tree
   --merge-base b45a0d72 HEAD 9c6c57b7` reports `CONFLICT (content): Merge conflict in README.md` (the date line:
   BASE has `Last updated: 2026-12-05`). `git show 9c6c57b7 -- README.md | grep -nE '^\+.*[ \t]+$'` prints
   three added lines that end in whitespace, at output lines 57, 59 and 67.
10. **Playwright browsers (re-check at execution).** `playwright==1.62.0` pins firefox revision 1538 and
    chromium 1234 (`.venv/Lib/site-packages/playwright/driver/package/browsers.json:5-6`, `:33-34`), and at plan
    time `%LOCALAPPDATA%/ms-playwright` holds `firefox-1538` and `chromium-1234`. T2 captures with Firefox.
11. **The README already names the streamgraph as a data-viz output.** Prose at BASE: `README.md:23-25` ("three
    views: ... a heatmap of every day of the last year, and a streamgraph of your top artists week by week"),
    the `### Streamgraph` subsection at `:121-123`, and the Tech stack row at `:230`; the Mermaid block has
    `Weekly --> Stream[[Streamgraph]]` at `:83`. T4 adds nothing for it.
12. **T2's local cache use is accepted (outside read S2-07):** the cache only prunes expired rows and upserts
    public album metadata, so a capture run against `ss-postgres` changes nothing personal.
13. **T3's `facts.py` shape is accepted (S2-08):** only deliberately misleading text passes it; every task is
    reviewed.
14. **T4's keyword predicates are accepted (S2-12):** only deliberately misleading text passes them; every task
    is reviewed.
15. **T5's substring checks are accepted (S2-16):** only deliberately misleading text passes them; every task is
    reviewed.
16. **PR #292's commit stays reachable (S2-11):** `9c6c57b7` is on `origin` and on `refs/pull/292/head`; its
    branch is deleted only after merge.

## Outside reads

Two outside models read this plan at the plan commit `042ef707` before execution: Codex
(`outside-s2-codex.md`, 22 findings, S2-01..S2-22) and DeepSeek (`outside-s2-deepseek.md`, a citation
fact-check: 97 citation rows, 25 coverage rows, 19 route rows, 11 line-count rows, 6 image rows, 4 overlap rows
and 7 README-grep rows, with wrong rows at its lines 67, 138 and 148-150). Two independent verifications
checked every row against the source before fix round 3 changed this plan; Settled 12-16 record the rows
judged not defects.

## Tasks

### Task 1: Root moves and live citation repoint

**Wave:** 1
**Mode:** serial
**After:** the plan commit
**Touches:** `git mv` of the four files (Global Constraints, "Moved paths"); `AGENTS.md:500`; `README.md` link
lines only (`:38`, `:217`, `:248`, `:343`, `:350`, `:352`, `:354`, `:355`) and `README.md:8` date;
`docs/AGENT_DOC_MAP.md:93` and `:99-104`; `docs/architecture/runtime-system.md:256`; `fly.toml:10`, `:16`
(comments only); the moved files' own relative links (`docs/DEVELOPMENT.md:3`, `:23`, `:65`, `:80`;
`.github/CONTRIBUTING.md:48`).

- [ ] **Confirm the hit list at the working head.** Run
  `git --no-pager grep -n -I -E 'DEVELOPMENT\.md|DEPLOY\.md|CONTRIBUTING\.md|CODE_OF_CONDUCT\.md' HEAD -- . ':!docs/history' ':!docs/logarchive' ':!docs/superpowers' ':!BATCH23_DEFINITION.md'`.
  At BASE the live hits are the lines in Touches above, plus `tests/test_docsync_integrity.py:104` (a fixture
  URL, not a citation) and the moved files' links to each other, which stay valid. Two more hits are
  point-in-time and stay as written: `.superpowers/cloud-kit/constraints.md:224` (a past review lesson, outside
  docsync's scan) and the plan commit's own dated PLAYBOOK Section 4 entry (`docs/agents/PLAYBOOK.md:248-250`
  at the plan commit). A new live hit is in scope; record it.
- [ ] **Move.** `git mv CONTRIBUTING.md CODE_OF_CONDUCT.md .github/` and `git mv DEPLOY.md DEVELOPMENT.md docs/`
  (`.github/` and `docs/` both exist).
- [ ] **Repoint live citations** (edit by hand or with an editor tool, never `sed -i`):
  - `AGENTS.md:500` `` `DEPLOY.md` `` -> `` `docs/DEPLOY.md` ``
  - `README.md`: every `](DEPLOY.md)` -> `](docs/DEPLOY.md)`, `](DEVELOPMENT.md)` -> `](docs/DEVELOPMENT.md)`,
    `](CONTRIBUTING.md)` -> `](.github/CONTRIBUTING.md)`, `](CODE_OF_CONDUCT.md)` ->
    `](.github/CODE_OF_CONDUCT.md)`; bare "DEVELOPMENT.md" prose at `:343` becomes `docs/DEVELOPMENT.md`.
    Link text may keep the file name.
  - `docs/AGENT_DOC_MAP.md:93` "Some documents at the repository root are for people" becomes "Some documents
    are for people" (only `README.md` of the five stays at the root). `:99-102`: the four table rows for the
    moved files carry the new paths (`README.md` row unchanged). `:104` `` `DEVELOPMENT.md` `` ->
    `` `docs/DEVELOPMENT.md` ``.
  - `docs/architecture/runtime-system.md:256` `` `DEPLOY.md` `` -> `` `docs/DEPLOY.md` ``
  - `fly.toml:10` and `:16`: `DEPLOY.md` -> `docs/DEPLOY.md` (comment text only; nothing else in the file)
  - `docs/DEVELOPMENT.md`, every occurrence (at BASE lines 3, 23, 65, 80; the link check is the acceptance):
    `](README.md)` -> `](../README.md)`, `](README.md#getting-started)` -> `](../README.md#getting-started)`,
    `](docs/ARCHITECTURE.md)` -> `](ARCHITECTURE.md)`, `](docs/agents/AGENT_NOTES.md)` ->
    `](agents/AGENT_NOTES.md)`; `](DEPLOY.md)` (lines 3, 295) stays.
  - `.github/CONTRIBUTING.md:48`: `](README.md#getting-started)` -> `](../README.md#getting-started)`
  - `README.md:8` `Last updated:` -> the commit date.
- [ ] **Link check** (Global Constraints, "Link check") on `README.md AGENTS.md docs/AGENT_DOC_MAP.md
  docs/DEVELOPMENT.md docs/DEPLOY.md .github/CONTRIBUTING.md .github/CODE_OF_CONDUCT.md
  docs/architecture/runtime-system.md`. At plan time the same eight files at their root paths at BASE gave exit
  0, so any failure after the move is the move's. Expected: exit 0.
- [ ] **Docsync.** `python scripts/doc_state_sync.py --check`: exit 0 with only the expected advisories.
- [ ] **Landing** per Global Constraints, "Shared files and the landing commit". The Section 4 entry says:
  "O-S2-3 supersedes the root list in `BATCH23_DEFINITION.md` Root cleanup (line 273) for these four files;
  that definition is not edited (owner ruling O-S2-6)", and names the moved files by their new paths in
  backticks (`docs/DEVELOPMENT.md`, `docs/DEPLOY.md`, `.github/CONTRIBUTING.md`, `.github/CODE_OF_CONDUCT.md`).
  Stage by name: the four old and four new paths, each edited file, the shared files.

**Commit subject (frozen):** `docs: Move the contributor and deploy guides out of the repository root`
**Acceptance:** `git ls-files CONTRIBUTING.md CODE_OF_CONDUCT.md DEPLOY.md DEVELOPMENT.md` prints nothing;
`git ls-files .github/CONTRIBUTING.md .github/CODE_OF_CONDUCT.md docs/DEPLOY.md docs/DEVELOPMENT.md` prints four
lines; the link check exits 0; `--check` exits 0; `git show <T1 sha> --stat -- fly.toml` (T1's own commit, not
`HEAD~1`) ends `1 file changed, 2 insertions(+), 2 deletions(-)`; `grep -c 'docs/DEPLOY\.md' fly.toml` prints 2;
`grep -n 'repository root' docs/AGENT_DOC_MAP.md` no longer prints line 93's sentence; and these two stale-name
greps over named live files (DOC001 does not scan them) print nothing:
`git grep -nE '(^|[^/A-Za-z_.[])(DEVELOPMENT|DEPLOY|CONTRIBUTING|CODE_OF_CONDUCT)\.md' -- README.md docs/AGENT_DOC_MAP.md 'docs/architecture/*.md' fly.toml AGENTS.md`
(a root path left unprefixed) and
`git grep -nE '\]\((README\.md|docs/)' -- docs/DEVELOPMENT.md docs/DEPLOY.md .github/CONTRIBUTING.md .github/CODE_OF_CONDUCT.md`
(a moved file still linking as if from the root).
**Gates:** `pre-commit`, `docsync-check` (post-landing gate-runner). No scoped suite gate: no tracked test reads
a moved path (`git grep` over `tests/` finds only the fixture URL at `tests/test_docsync_integrity.py:104`), and
`fly.toml` is in no gate's `when:`. The landing procedure's full `pytest -q` still runs.

### Task 2: Screenshots

**Wave:** 1
**Mode:** code
**After:** the plan commit
**Touches:** `docs/images/results_light_top_albums.png`, `docs/images/unmatched_light_reasons.png`,
`docs/images/loading_light_albums.png` (overwritten), `docs/images/listening_light_export.png` (new). Nothing
else; the `.jpg` stays until T4.

Everything, app included, runs inside the scratch worktree (WORKTREE). Facts at BASE: the four README images
come from `2728d4e8` (2026-10-31) at 640x400, 640x400, 640x363 (JPEG) and 640x400 (IHDR read with Python
`struct`). No capture script is tracked (`git ls-files | grep -iE 'screenshot|capture'` is empty). `.env` is
git-ignored (`.gitignore:2`) and exists only in the main checkout. `app.py:12` loads `.env` beside itself,
without `override`, and tolerates a missing file; `app.py:191` builds the app at import time, and
`scrobblescope/cache.py:16` reads `DATABASE_URL` at import, so the environment must be set before the import.
Flask's `app.run` loads the nearest `.env` unless `load_dotenv=False` (`flask/app.py:551`, `:623-624`, Flask
3.1.3 in the venv).

**Screenshot rules** (identical in T2 and T4):

| File | Page and state |
|---|---|
| `docs/images/results_light_top_albums.png` | Top Albums results, light theme, Artist Spotlight visible |
| `docs/images/unmatched_light_reasons.png` | Unmatched report grouped by reason, light theme |
| `docs/images/listening_light_export.png` | Heatmap plus streamgraph, light theme (new `.png`, replaces the `.jpg`) |
| `docs/images/loading_light_albums.png` | Loading page mid-fetch, progress bar and search settings, light theme |

- PNG only, written once by the browser, never re-encoded or optimised (owner: no compression).
- Device scale factor 2. Each image is one content region `W` CSS px wide, so its IHDR width is `2W`.
- Loading: viewport 830 CSS px wide, `640 <= W <= 830`.
- Results: the Artist Spotlight side rail renders beside the leaderboard only at `lg:grid-cols-12`
  (`@media (width >= 64rem)` = 1024 CSS px, `templates/results.html:133`, `static/css/tailwind.css:1982`,
  `static/css/results.css:40`), so the viewport is 1024 CSS px wide and `640 <= W <= 1024`.
- Unmatched: two reason panels render side by side only at `@media (min-width: 1280px)`
  (`static/css/unmatched.css:36`), so the viewport is 1280 CSS px wide and `640 <= W <= 1280`.
- Listening: the streamgraph draws only at `window.innerWidth >= MOBILE_MAX_WIDTH` (860 CSS px,
  `static/js/heatmap.js:47`, `:1675`), so the viewport is 1024 CSS px wide and `640 <= W <= 1024`.
- So every IHDR width is at least 1280 px (twice the old 640). Pick each crop so the text reads at full size.
- README display (O-S2-6): PR #292's two-column table, each cell
  `<a href="docs/images/<file>"><img src="docs/images/<file>" alt="..." width="400"></a>`, so a click opens the
  image at full size. The display width is derived from the committed PNG: `D = min(400, IHDR width / 2)`,
  which is 400 for every image that meets the 1280 floor.

- [ ] **Check the browser.** `ls "$LOCALAPPDATA/ms-playwright"` lists `firefox-1538` (the revision
  `playwright==1.62.0` pins: `.venv/Lib/site-packages/playwright/driver/package/browsers.json:33-34`). Capture
  with Firefox. Only if it is missing, use Chromium and say so in the report.
- [ ] **Write the launcher** `<scratch>/launch.py` (not tracked). It holds no secret; it reads four keys from the
  main checkout's `.env` at run time and never writes or logs them:

```python
import os, socket, subprocess, sys
from pathlib import Path
from dotenv import dotenv_values

worktree, scratch = sys.argv[1], Path(sys.argv[2])
sys.path.insert(0, worktree)
values = dotenv_values("C:/Users/peter/Python Projects/ScrobbleScope/.env")
for key in ("LASTFM_API_KEY", "SPOTIFY_CLIENT_ID", "SPOTIFY_CLIENT_SECRET", "SECRET_KEY"):
    if values.get(key):
        os.environ[key] = values[key]
os.environ.pop("DATABASE_URL", None)
try:
    names = subprocess.run(["docker", "ps", "--format", "{{.Names}}"],
                           capture_output=True, text=True, timeout=30).stdout.split()
except (OSError, subprocess.TimeoutExpired):
    names = []
if "ss-postgres" in names:
    os.environ["DATABASE_URL"] = "postgresql://postgres:postgres@localhost:5432/scrobblescope"
sock = socket.socket()
sock.bind(("127.0.0.1", 0))
port = sock.getsockname()[1]
sock.close()
(scratch / "port.txt").write_text(str(port))
from app import app
app.run(host="127.0.0.1", port=port, debug=False, use_reloader=False, load_dotenv=False)
```

  It never takes `DATABASE_URL` from `.env`; the local container URL is `docs/agents/AGENT_NOTES.md:56`. Without
  `ss-postgres` running the app runs without the cache. The OS picks the port; never 5000 (AGENTS.md
  Anti-pattern 5, `AGENTS.md:442-446`). No `run.py`, no `webbrowser`. If `create_app` refuses to start (it
  validates `SECRET_KEY` and the three API keys, `app.py:141-145`), stop and report; do not read more keys.
- [ ] **Start the app under the guard, from WORKTREE**, in the background, and write the guard's PID to
  `<scratch>/guard.pid`. The guard puts its child in a Windows job object with kill-on-close
  (`C:/ssw/tools/guard.py:117-118`, `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`), so stopping the guard stops the app:
  `"<venv python>" C:/ssw/tools/guard.py --name s2-web --cwd <WORKTREE> --dir <scratch> --max-procs 40
  --max-total 300 --max-mem-gb 10 -- "<venv python>" <scratch>/launch.py <WORKTREE> <scratch>`.
  The capture script reads the port from `<scratch>/port.txt` and polls `http://127.0.0.1:<port>/` for up to
  60 s before it starts.
- [ ] **Capture** with a scratch Playwright script run as
  `"<venv python>" C:/ssw/tools/with_browser_lock.py "<venv python>" <scratch>/capture.py`. The script drives
  both jobs itself, in one browser session (one context, light theme, `device_scale_factor=2`), inside the lock.
  Its whole body sits in `try:` / `finally:`; the `finally` closes the browser and runs
  `subprocess.run(["taskkill", "/PID", <guard.pid>, "/T", "/F"], timeout=30)`, so the guard and the app stop
  even when a capture step fails or times out:
  1. At an 830 px viewport, submit the Top Albums form for `flounder14` (default thresholds, listening year
     2025).
  2. On the loading page, wait until the progress bar shows a value above 0 and below 100, then screenshot
     `loading_light_albums.png` while the job runs.
  3. Wait (bounded, up to 10 minutes) for the results page, set the viewport to 1024 px so the side rail
     renders beside the leaderboard, wait for album artwork and the Artist Spotlight card to load, and
     screenshot `results_light_top_albums.png`.
  4. Open the unmatched view from the results page, set the viewport to 1280 px so two reason panels render
     side by side, wait for artwork to load, and screenshot `unmatched_light_reasons.png`.
  5. Set the viewport to 1024 px, submit the Listening (heatmap) form for `flounder14`, wait (bounded) for the
     streamgraph to draw; screenshot `listening_light_export.png`.

  Each screenshot is `page.screenshot(path=<WORKTREE>/docs/images/<file>, clip=..., type="png")`; no re-save
  through PIL or any optimiser. The script prints each file's clip width `W` as it saves it; copy those four
  numbers into the report before the scratch directory goes.
- [ ] **Stop check.** Confirm the guard PID in `<scratch>/guard.pid` is gone (`tasklist /FI "PID eq <pid>"`);
  if not, stop it by PID. Delete any `__pycache__` the run left in WORKTREE that git does
  not ignore. Delete the scratch directory.
- [ ] **Read dimensions:** for each file,
  `python -c "import struct,sys; b=open(sys.argv[1],'rb').read(24); print(b[:8]==b'\x89PNG\r\n\x1a\n', struct.unpack('>II', b[16:24]))" <file>`.
  Record `W`, the IHDR width and height in the report table.
- [ ] **Look** at each image and confirm the text is legible, no personal data beyond the public
  `flounder14` profile shows, and each shows its state: loading, a job in progress with its progress bar;
  results, the album table; unmatched, the reasons; listening, the heatmap and the streamgraph. A harness
  that cannot view images says so in the report and leaves this check to the reviewer.

**Commit subject (frozen):** `docs(images): Recapture the README screenshots at twice the resolution`
**Acceptance:** each of the four files starts with the PNG signature; every IHDR width is at least 1280 and
equals `2W` for the `W` recorded while capturing; the listening image shows the streamgraph;
`git status --short` lists only the four frozen image paths.
**Gates:** `pre-commit`, `docsync-check` (no `check-added-large-files` hook exists in `.pre-commit-config.yaml`).

### Task 3: The control-plane story in `docs/DEVELOPMENT.md`

**Wave:** 2
**Mode:** code
**After:** T1
**Touches:** `docs/DEVELOPMENT.md` only.

Behaviour: the page keeps its contributor's guide (setup, run, test, each tool running) and gains one section,
"How agents and tools keep this repository on track" (title may change, sentence case), placed after the tool
walkthroughs. It explains why the control plane exists and how big it is. It links to
`docs/architecture/documentation-tooling.md` for the DOC catalogue and does not restate it.

Sources (each claim in the new section cites one):
- The pre-rewrite page `git show 3ca1f53b:DEVELOPMENT.md` (1,009 lines); PR #291 (`fb4c96db`, 2026-10-31, "docs:
  Rewrite the README and DEVELOPMENT") cut it to 323 lines. Earlier versions `18d95ae6` (2026-09-27), `a7897bf0`
  (2026-03-05). Dropped sections worth restoring in short form: "The Core Problem: Collaborating With Amnesiac
  Engineers" (L34), "`doc_state_sync.py`: Why a Script, Not a Prompt" (L191), "Publication is crash-safe" (L355;
  L377 `"ACID" is shorthand here, not a claim`), "Archives are bounded" (L389), "Worktrees, Rebase Merges, and
  Branch Lineage" (L415; L482 "a gate would refuse every commit"; L446 standard library only), "What makes it a
  gate rather than a screenshot run" (L619), "This Repository Is Also a Template Being Extracted" (L721),
  "The Batch Structure as a Lightweight SDLC" (L868), "How This Differs From Typical Agentic Coding / AIDD"
  (L890), "What Did Not Work Initially" (L966).
- The owner's account (2026-12-05), stated as the owner's account, not as fact: began spring 2025, before IDE
  coding agents; agents needed onboarding and drifted, hence spec-driven work with BATCH definitions and work
  packages "to keep them on rails"; PLAYBOOK, work packages and specs are cross-agent memory; docsync is
  deterministic and rotates records into a held archive on purpose; part of the development process, not a
  product; the frontend gate was reused in font-kit-studio's CI; docsync and the guard outweigh the app by line
  count.
- Dates: first commit `0ea23135` 2025-05-19 ("Fresh start: ScrobbleScope restored", so earlier history is not in
  this repository); `doc_state_sync.py` `a7f2dc05` 2026-02-20; package `9151b61f` 2026-02-25 (PR #49); guard
  `65a8200c` 2026-08-05; frontend gate `20dfe0d7` 2026-08-23. PRs (titles from `gh pr view`): #38, #49, #52,
  #169 "Fix repository integrity and worktree safety", #170, #171, #217, #234, #235, #239/#240 (the gate split;
  #239 and #240 carry the same title), #284, #290.
- Why the guard: rebase merges left branches both ahead and behind (PRs #163, #165, #168); advisory, not a gate;
  first launch uses the standard library only; local, not a CI topology gate.
- docsync: 24 codes (`DOC001`-`DOC020`, `DOC023`-`DOC026`; `git grep -ohE 'DOC0[0-9]{2}' -- scripts/docsync`);
  `DOC024`, `DOC025` and part of `DOC023` warn (`docs/architecture/documentation-tooling.md:183-185`). Archive
  pages page at 500 lines; an entry is never split (`config/docsync.toml:65` `max_lines = 500`).
- Reuse: `font-kit-studio/.github/workflows/quality-gate.yml:161` runs
  `python scripts/dev/frontend_gate.py --engines chromium,firefox`; added in that repo's `d2fd669` (2026-10-02);
  a port with 9 `_frontend_gate_*` modules and no docsync or guard files. Cite it as a sibling repository by
  name, not by local path.
- Extraction intent: `docs/agents/AGENT_NOTES.md:171` "This repository is also a template being extracted";
  plans `docs/superpowers/plans/2026-09-12-repository-agnostic-plan-spec-guards.md` and
  `docs/superpowers/plans/2026-09-12-reusable-frontend-ci-verification-components.md`; the work order makes it
  S5b, its own batch (D2). State it as a plan, not a promise.
- Real hiccups (pick two to four; archive pages verified at BASE): F-WORKTREE-1 and F-WORKTREE-5
  (`docs/history/findings/pages/FINDINGS_ARCHIVE_0001.md`), F-DOCSYNC-17 (`..._0005.md`), F-DOCSYNC-11 and
  F-DOCSYNC-15 (`..._0006.md`), F-DOCSYNC-19 (`..._0007.md`).

- [ ] **Measure line counts at execution.** At BASE:
  `git ls-files 'scripts/docsync/*.py' | xargs cat | wc -l` = 8,304; `scripts/doc_state_sync.py` 14;
  `scripts/dev/docsync_preflight.py` 685; `scripts/dev/install_docsync_hook.py` 476; guard
  (`scripts/dev/_worktree_guard_*`, `worktree_guard.py`, `check_worktree_alignment.py`) 1,187; frontend gate
  (`frontend_gate.py` plus 16 `_frontend_gate_*.py`) 14,044; app `git ls-files 'scrobblescope/*.py' | xargs cat
  | wc -l` 9,246 plus `app.py` 204. Tests: `tests/*docsync*` 13,747, `tests/*worktree*` 2,030,
  `tests/*frontend_gate*` 5,841. Use the measured numbers, not these.
- [ ] **Write the section** per the prose rules (Global Constraints). Every measured number appears in the
  frozen form `N lines (`<command>`)`, the command a single shell line whose output ends in that number, so
  the check below can re-run it. Every other figure carries its commit or PR.
- [ ] **Check numbers, commits and PRs.** Save as `<scratch>/facts.py` and run
  `python <scratch>/facts.py docs/DEVELOPMENT.md` from the repository root; it must exit 0:

```python
import re, subprocess, sys
text = open(sys.argv[1], encoding="utf-8").read()
bad = 0
measured = re.findall(r"([\d,]+) lines \(`([^`]+)`\)", text)
if len(measured) < 6:
    bad += 1
    print("measured numbers", len(measured), "below six")
for num, cmd in measured:
    out = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, timeout=60).stdout.split()
    if not out or out[-1] != num.replace(",", ""):
        bad += 1
        print("number", num, cmd, out[-1:] if out else "no output")
for sha in sorted(set(re.findall(r"`([0-9a-f]{7,40})`", text))):
    if subprocess.run(["git", "cat-file", "-t", sha], capture_output=True, text=True).stdout.strip() != "commit":
        bad += 1
        print("commit", sha)
for pr in sorted(set(re.findall(r"#(\d{2,4})\b", text))):
    if subprocess.run(["gh", "pr", "view", pr, "--json", "number"], capture_output=True, timeout=60).returncode:
        bad += 1
        print("pr", pr)
sys.exit(1 if bad else 0)
```

- [ ] **Check** `python scripts/doc_state_sync.py --check` and the link check (Global Constraints) on
  `docs/DEVELOPMENT.md`.

**Commit subject (frozen):** `docs(development): Restore why the control plane exists and its cost`
**Acceptance:** `facts.py` exits 0 (it exits 1 below six measured numbers); the page links
`documentation-tooling.md` and contains no DOC code table; the owner's account is attributed; no `--` or
non-ASCII in added lines (`git diff -U0 HEAD -- docs/DEVELOPMENT.md | grep -nP '^\+(?!\+\+).*(--|[^\x00-\x7F])'`
empty, outside code blocks; `HEAD` is the task's base, so staged and unstaged edits both show).
**Gates:** `pre-commit`, `docsync-check`.

### Task 4: README rewrite

**Wave:** 2
**Mode:** code
**After:** T1, T2
**Touches:** `README.md`; `git rm docs/images/listening_light_export.jpg`.

**Screenshot rules** (identical in T2 and T4):

| File | Page and state |
|---|---|
| `docs/images/results_light_top_albums.png` | Top Albums results, light theme, Artist Spotlight visible |
| `docs/images/unmatched_light_reasons.png` | Unmatched report grouped by reason, light theme |
| `docs/images/listening_light_export.png` | Heatmap plus streamgraph, light theme (new `.png`, replaces the `.jpg`) |
| `docs/images/loading_light_albums.png` | Loading page mid-fetch, progress bar and search settings, light theme |

- PNG only, written once by the browser, never re-encoded or optimised (owner: no compression).
- Device scale factor 2. Each image is one content region `W` CSS px wide, so its IHDR width is `2W`.
- Loading: viewport 830 CSS px wide, `640 <= W <= 830`.
- Results: the Artist Spotlight side rail renders beside the leaderboard only at `lg:grid-cols-12`
  (`@media (width >= 64rem)` = 1024 CSS px, `templates/results.html:133`, `static/css/tailwind.css:1982`,
  `static/css/results.css:40`), so the viewport is 1024 CSS px wide and `640 <= W <= 1024`.
- Unmatched: two reason panels render side by side only at `@media (min-width: 1280px)`
  (`static/css/unmatched.css:36`), so the viewport is 1280 CSS px wide and `640 <= W <= 1280`.
- Listening: the streamgraph draws only at `window.innerWidth >= MOBILE_MAX_WIDTH` (860 CSS px,
  `static/js/heatmap.js:47`, `:1675`), so the viewport is 1024 CSS px wide and `640 <= W <= 1024`.
- So every IHDR width is at least 1280 px (twice the old 640). Pick each crop so the text reads at full size.
- README display (O-S2-6): PR #292's two-column table, each cell
  `<a href="docs/images/<file>"><img src="docs/images/<file>" alt="..." width="400"></a>`, so a click opens the
  image at full size. The display width is derived from the committed PNG: `D = min(400, IHDR width / 2)`,
  which is 400 for every image that meets the 1280 floor.

- [ ] **Apply PR #292 by hand.** `git show 9c6c57b7 -- README.md` is the source. Take: tagline, centred "Try it
  live", the grouping paragraph (thresholds 10 plays and 3 unique tracks; check against
  `scrobblescope/album_request.py:66` `DEFAULT_MIN_PLAYS = 10` and the min-tracks default beside it before
  keeping the numbers), the `<h2 align="center">Screenshots</h2>` heading, the two-column screenshot table,
  Architecture as `<h2>`. Resolve the date line to the owner's centred form with the commit date:
  `<p align="center"><em>Last updated: <commit date></em></p>`. Strip the trailing whitespace on the three
  added lines that carry it (`git show 9c6c57b7 -- README.md | grep -nE '^\+.*[ \t]+$'` prints them at output
  lines 57, 59 and 67). Its "last 365 days" sentence is a new match of the declared value site
  (`config/docsync.toml:535-538`, pattern `last (\d+) days` expect `365`); keep 365.
- [ ] **Screenshots table** per the screenshot rules: read each PNG's IHDR width
  (`python -c "import struct,sys; print(struct.unpack('>II', open(sys.argv[1],'rb').read(24)[16:24]))" <file>`),
  set `width` to `D`, wrap each `<img>` in an `<a href>` to the same file, listening `src` now `.png`, alt text
  unchanged unless the image changed. Then `git rm docs/images/listening_light_export.jpg`.
- [ ] **Owner sections.** Insert the two sections below verbatim (source: the owner's message of 2026-12-05,
  ruling O-S2-5), as `##` headings placed directly after the `## The metadata cache` section and before
  `## Built for under $5 a month`, hard-wrapped like the rest of the README. That place, because the Security
  section restates the cache's 30-day expiry, so it reads after the section that explains the cache. Change
  exactly two claims:
  - "circuit breakers" -> "a circuit breaker on Spotify calls"
  - "Cached provider metadata expires after 30 days without renewal on access." -> "Cached provider metadata
    expires 30 days after it was last fetched; reading it from the cache does not extend that."

  Nothing else in those two sections changes; "process-wide provider throttling" stays (true since S1). The
  prose rules do not apply to these two sections. The owner's text, verbatim (in a fence so no check applies to
  it here):

```text
### API credential management

All provider credentials are managed server-side through environment variables, with local `.env` files excluded from version control and production credentials managed through Fly.io Secrets. Neither the Last.fm API key nor Spotify client credentials are exposed to the frontend. Provider requests originate from the backend, and centralized log redaction prevents API keys from appearing in diagnostic output. CI runs without production provider credentials, using mocks and placeholder values instead. Following Last.fm's December 2026 transition to Pro-gated API read access, this architecture allowed service to be restored by upgrading the API key owner's account, without credential rotation, code changes or redeployment.

### Security and data handling

ScrobbleScope employs defense-in-depth practices, including CSRF protection through Flask-WTF, production signing-key validation, safe server-to-client serialization through Jinja2's `tojson` filter, XSS-conscious DOM rendering, and external link isolation. Listener identifiers and listening activity are excluded from operational logs, while persistent PostgreSQL caching is restricted to shared album metadata rather than personal listening histories. Cached provider metadata expires after 30 days without renewal on access. Bounded job concurrency, process-wide provider throttling, controlled retries and circuit breakers mitigate resource exhaustion and upstream API abuse. Automated regression tests cover security boundaries, credential handling, provider failures and graceful degradation.
```

- [ ] **Correct stale lines** (verified at BASE):
  - `README.md:145-146` "Last.fm is down at the start" (under `## Graceful degradation`, `:130`): add the
    non-retryable case. When Last.fm refuses the API key itself, the form shows "ScrobbleScope's access to
    Last.fm is being refused..." (`scrobblescope/errors.py:34-37`, `lastfm_refused`, `retryable: False`), HTTP
    503, no job starts (`routes/album_flow.py:507-508`, `routes/heatmap_flow.py:96-106`, `routes/api.py:44`).
  - `README.md:214-215` "a per-job limiter": the limiter is per event loop (`scrobblescope/utils.py:28-31`,
    `_get_loop_limiter` `:97`). Each job runs on its own loop, and the precheck's two lookups (exists,
    public) each run on their own new event loop (`routes/precheck.py:85-120`, `routes/__init__.py:46-69`).
    Say "a per-loop limiter, one per running job".
  - `README.md:169-170` 30-day sentence: also name the 365-day original-release table
    (`original_release_cache`, `ORIGINAL_RELEASE_TTL_DAYS` default 365, `scrobblescope/config.py:110`,
    `cache.py:245-253`). `README.md:137` "per-job breaker" is correct (`spotify.py:99` `spotify_job_breaker`).
- [ ] **Mermaid block (`README.md` L60-85).** It already names the streamgraph (`Weekly --> Stream[[Streamgraph]]`,
  `:83`), and the prose names it at `:23-25` and `:121-123`; add nothing for it. Keep
  `Fetch2["Last.fm: pages of the last 365 days, throttled"]` (declared value site). If the block is edited,
  validate per Global Constraints, "Mermaid validation".
- [ ] **Prose** for every rewritten paragraph per the prose rules (Global Constraints); untouched paragraphs
  keep their wraps.
- [ ] **Check:** `doc_state_sync.py --check`; the link check (Global Constraints) on `README.md`;
  `grep -n 'last [0-9]* days' README.md` shows only 365; then save and run this content check from the
  repository root (it joins the hard-wrapped lines first); it must print nothing and exit 0:

```python
import re, sys
raw = open("README.md", encoding="utf-8").read()
flat = " ".join(raw.split())
def section(title):
    m = re.search(r"^## " + re.escape(title) + r"\n(.*?)(?=^## )", raw, re.S | re.M)
    return " ".join(m.group(1).split()) if m else ""
degrade = section("Graceful degradation")
cache = section("The metadata cache")
ttl = re.finditer(r"[^.]*30 days[^.]*\.[^.]*\.", cache)
checks = {
    "no per-job limiter": "per-job limiter" not in flat,
    "refused case in graceful degradation": "lastfm_refused" in degrade
    or "access to last.fm is being refused" in degrade.lower(),
    "365-day table beside the 30-day TTL in the cache section": any("365" in m.group(0) for m in ttl),
    "owner claim 1": "a circuit breaker on Spotify calls" in flat,
    "owner claim 2": "Cached provider metadata expires 30 days after it was last fetched; reading it from the cache does not extend that." in flat,
    "old owner claims gone": "circuit breakers mitigate" not in flat and "without renewal on access" not in flat,
}
failed = [k for k, ok in checks.items() if not ok]
print("\n".join(failed))
sys.exit(1 if failed else 0)
```

**Commit subject (frozen):** `docs(readme): Take the owner's edit, add security notes, fix old claims`
**Acceptance:** the content check exits 0; `test ! -e docs/images/listening_light_export.jpg`; the JPEG name
is gone from the live docs that could cite it (named files, so the plan and dated log entries cannot match):
`git grep -n 'listening_light_export\.jpg' -- README.md docs/DEVELOPMENT.md docs/ARCHITECTURE.md
docs/AGENT_DOC_MAP.md 'docs/architecture/*.md' .github/CONTRIBUTING.md` prints nothing; the table has exactly
four image cells: `grep -c '<img src="docs/images/' README.md` prints 4,
`grep -oE '<img src="docs/images/[a-z_]+\.[a-z]+"' README.md | sort -u` prints the four frozen PNG paths and
nothing else, and
`grep -cE '<a href="docs/images/([a-z_]+\.png)"><img src="docs/images/\1"[^>]*width="400"' README.md` prints 4
(each image links to itself at `width="400"`); the
two owner sections differ from the verbatim text above by exactly the two changed claims (ignoring line wraps;
`diff` of the whitespace-joined paragraphs); `<p align="center"><em>Last updated: ` appears once; no trailing
whitespace (`git diff --check`); the Mermaid block is valid if edited.
**Gates:** `pre-commit`, `docsync-check`. No `frontend-gate`: `scripts/dev/_frontend_gate_layout.py` reads
nothing from `README.md`.

### Task 5: Architecture diagrams

**Wave:** 2
**Mode:** code
**After:** T1
**Touches:** `docs/architecture/runtime-system.md`, `docs/architecture/heatmap-sequence.md`,
`docs/architecture/top-albums-sequence.md`, `docs/ARCHITECTURE.md` (the "Last verified" line, `:8`).

- [ ] **`runtime-system.md`** (Mermaid at L7):
  - `:31` `Heatmap[heatmap.py<br/>daily aggregation]`: add the weekly top-10 artists series for the streamgraph.
  - `:126-127` route lists. Missing at BASE (from `@bp.route` in `scrobblescope/routes/*.py`): JSON or GET API
    `/heatmap_data` (`heatmap_flow.py:158`), `/csrf-token` (`api.py:53`); POST form handlers `/results_loading`
    (`album_flow.py:486`), `/heatmap_loading` (`heatmap_flow.py:32`), `/results_complete` (`album_flow.py:359`),
    `/reset_progress` (`album_flow.py:131`), `/unmatched_view` (`album_flow.py:470`). Put each in the list that
    matches its handler (read it); add a "form POSTs" list if neither fits.
  - Add `routes/precheck.py` (Last.fm user check, verdicts incl. REFUSED) and `routes/admission.py` nodes, read
    from those files.
  - Show the provider limiters: each client takes a process-wide throttle plus a per-loop limiter
    (`utils.py` `get_lastfm_limiter` `:129`, Spotify `:149`, Deezer `:163`, MusicBrainz `:177`).
- [ ] **`top-albums-sequence.md`** and **`heatmap-sequence.md`**: `/csrf-token` is requested only by
  `static/js/heatmap.js:1502`, once, after the Listening POST to `/heatmap_loading` answers 400 with
  `error_code` `csrf_invalid` (retry once, `:1534-1540`). Draw it only in `heatmap-sequence.md`, as that
  conditional retry: inside an `alt` or `opt` block whose condition names `csrf_invalid`, or in a `Note` that
  names the retry and `csrf_invalid`. The albums sequence does not draw it: the albums form posts the token
  rendered in the page (`templates/index.html:131`). In both files the precheck's Last.fm call goes
  through the limiter (`lastfm.py:109`, inside `_call_lastfm`); add the refused branch
  (`Verdict.REFUSED` -> `lastfm_refused`, HTTP 503, non-retryable, no job) beside the existing 503
  "unavailable" branch (`top-albums-sequence.md:42`).
- [ ] **`heatmap-sequence.md`** also: client notes for the halo, the play-rank colours and the dismissible
  stream panel (read `static/js/heatmap.js`); keep `:70` "Fetch last 365 days" (declared site,
  `config/docsync.toml:546`); `Last updated:` (`:3`, BASE 2026-10-28) -> commit date.
- [ ] **`docs/ARCHITECTURE.md:8`** "Last verified against the tree on 2026-09-30" -> the execution date, only
  after re-checking the import claims that line covers.
- [ ] **Validate** every edited diagram per Global Constraints, "Mermaid validation".
- [ ] **Check** the link check (Global Constraints) on the four touched files, `doc_state_sync.py --check`, and
  this content check from the repository root; it must print nothing and exit 0:

```python
import re, sys
def blocks(path):
    return re.findall(r"^```mermaid\n(.*?)^```", open(path, encoding="utf-8").read(), re.S | re.M)
bad = []
rs = " ".join(blocks("docs/architecture/runtime-system.md")) + open("docs/architecture/runtime-system.md", encoding="utf-8").read()
for need in ["/heatmap_data", "/heatmap_loading", "/results_loading", "/csrf-token", "/reset_progress",
             "/results_complete", "/unmatched_view"]:
    if need not in rs:
        bad.append("runtime-system route " + need)
rsm = " ".join(blocks("docs/architecture/runtime-system.md"))
for need in ["precheck.py", "admission.py"]:
    if need not in rsm:
        bad.append("runtime-system node " + need)
def csrf_lines(seq):
    # (inside a csrf_invalid alt/opt branch or a Note naming csrf_invalid) for each /csrf-token line
    found = []
    for b in seq:
        stack = []
        for line in b.splitlines():
            s = line.strip()
            if re.match(r"(alt|opt|loop|par|rect|critical|break)\b", s):
                stack.append(s)
            elif re.match(r"(else|and)\b", s) and stack:
                stack[-1] = s
            elif s == "end" and stack:
                stack.pop()
            if "/csrf-token" in s:
                note = s.startswith("Note") and "csrf_invalid" in s
                found.append(note or any("csrf_invalid" in h for h in stack))
    return found
for f in ["docs/architecture/top-albums-sequence.md", "docs/architecture/heatmap-sequence.md"]:
    seq = [b for b in blocks(f) if b.lstrip().startswith("sequenceDiagram")]
    if "lastfm_refused" not in " ".join(seq):
        bad.append(f + " lastfm_refused")
    found = csrf_lines(seq)
    if f.endswith("top-albums-sequence.md") and found:
        bad.append(f + " draws /csrf-token, which the albums flow never requests")
    if f.endswith("heatmap-sequence.md") and not (found and all(found)):
        bad.append(f + " /csrf-token missing or not inside the csrf_invalid retry")
    for b in seq:
        for line in b.splitlines():
            if ":" in line and ";" in line.split(":", 1)[1]:
                bad.append(f + " semicolon: " + line.strip())
print("\n".join(bad))
sys.exit(1 if bad else 0)
```

**Commit subject (frozen):** `docs(architecture): Draw the streamgraph, precheck limiter and refusal`
**Acceptance:** every edited block is valid; the content check above exits 0; `doc_state_sync.py --check`
exit 0.
**Gates:** `pre-commit`, `docsync-check`.

### Task 6: Bookkeeping

**Wave:** 3
**Mode:** serial
**After:** T3, T4, T5
**Touches:** `docs/agents/PLAYBOOK.md` Sections 2 and 3; `.claude/SESSION_CONTEXT.md` Section 1 (by hand) and
its `Last updated:`; its own Section 4 entry.

New text in PLAYBOOK and SESSION_CONTEXT cites moved files by their full path in backticks
(`docs/DEVELOPMENT.md`, `docs/DEPLOY.md`), never the bare name: DOC001 scans both files
(`scripts/docsync/integrity.py:1046-1076`).

- [ ] **Section 2:** one line: a held batch may be passed by side tasks; S5b opens as Batch 24 later.
- [ ] **Section 3:** remove five bullets for merged work, found by their bold first-line text (not by PR
  number; two carry none): "README and DEVELOPMENT rewrite side task", "CI parallel-jobs side task", "Archive
  pagination side task", "Deezer busy-service side task", "UI audit Minors side task" (`:72`, `:81`, `:92`,
  `:97`, `:103` at BASE). Remove each whole bullet, continuation lines included. Before deleting each, confirm
  its facts survive elsewhere: `git grep -nE '<PR number, branch name or F-ID>' -- docs/logarchive
  docs/superpowers ':!docs/superpowers/plans/2026-12-05-s2-docs-and-root-hygiene.md'` (this plan names the
  PR numbers, so it never counts), plus PLAYBOOK Section 4 entries dated before 2026-12-05, never counting
  the Section 3 bullet itself. Add one-line outcomes citing the merged PRs: S0 #303, S4a #304, S1 #307, S6
  the stack #296-#302 and #305 (all merged at BASE), and the S2 bullet, each a bullet whose first line
  starts `- **S0`, `- **S1`, `- **S4a`, `- **S6` or `- **S2` followed by a space, colon or `**`.
- [ ] **Section 3, Batch 23 hold bullet** (`docs/agents/PLAYBOOK.md:120-124` at BASE, "Batch 23 is on hold"):
  add one sentence: "Before Batch 23 is un-held, `BATCH23_DEFINITION.md:273` must cite `docs/DEVELOPMENT.md`,
  `docs/DEPLOY.md`, `.github/CONTRIBUTING.md` and `.github/CODE_OF_CONDUCT.md`, or DOC001 fails: it scans the
  active definition (`scripts/docsync/integrity.py:1046-1076`)."
- [ ] **SESSION_CONTEXT Section 1** batch-status row by hand; the test-count field is rendered, never hand-edited.
- [ ] `doc_state_sync.py --fix`, then `--check`.
- [ ] **Landing** per Global Constraints, "Shared files and the landing commit" (this task's own files are
  shared files).

**Commit subject (frozen):** `docs(playbook): Clear merged side tasks and record work order outcomes`
**Acceptance:** inside PLAYBOOK Section 3 only (from `## 3.` to `## 4.`), with
`B="awk '/^## 3\./{s=1} /^## 4\./{s=0} s && /^- \*\*/' docs/agents/PLAYBOOK.md"` (bullet first lines), each of
these prints 0, one per removed bullet:
`eval "$B" | grep -c 'README and DEVELOPMENT rewrite side task'`;
`eval "$B" | grep -c 'CI parallel-jobs side task'`; `eval "$B" | grep -c 'Deezer busy-service side task'`;
`eval "$B" | grep -c 'Archive pagination side task'`; `eval "$B" | grep -c 'UI audit Minors side task'`;
and each of these prints 1, one per one-liner:
`eval "$B" | grep -cE '^- \*\*S0( |:|\*\*)'`, and the same for `S1`, `S4a`, `S6` and `S2`;
the hold sentence sits in Section 3, not only in T1's Section 4 entry:
`awk '/^## 3\./{s=1} /^## 4\./{s=0} s' docs/agents/PLAYBOOK.md | grep -c 'BATCH23_DEFINITION.md:273'` prints 1;
`--check` exit 0.
**Gates:** `pre-commit`, `docsync-check`.

## Pull request and merge

Controller work after T6, not a task (no code, no task brief). Its one tracked change is the Execution record
commit `docs(plan): Record the S2 execution`, which, like every commit, carries its own dated PLAYBOOK
Section 4 entry and runs the full procedure in Global Constraints, "Shared files and the landing commit".
Push only on the owner's instruction (AGENTS.md "Procedure before every commit", step 7).

- [ ] Prepare the Execution record commit locally (table filled, own Section 4 entry, full procedure) and do
  not push it yet.
- [ ] Push the branch with T6 at its head and open the PR from `.github/PULL_REQUEST_TEMPLATE.md` at once, so
  the first `pull_request` run starts (a push before the PR exists starts no run: `.github/workflows/test.yml`
  triggers push runs only for `main` and `wip/**`). Expect all four CI jobs (Settled 4: `browser` runs
  because of `fly.toml`).
- [ ] **S4a acceptance (b):** while that first PR run is still in progress, push the Execution record commit;
  the first run shows Cancelled and its head's `quality-gate` is never success. Record both run ids in the PR
  description (the record commit cannot hold its own run id). If the first run finished before the second
  push, record "not observed" there and observe on the next PR; never make a commit only to manufacture the
  demonstration.
- [ ] Watch CI to completion; triage bot comments.
- [ ] Merge on the owner's go-ahead (merge `main` first if it moved; one PR at a time until S3).
- [ ] Deploy check: `https://scrobblescope.fly.dev` answers 200 after the deploy.
- [ ] Delete `origin/docs/readme-update` (`git push origin --delete docs/readme-update`) only after merge.

## Resume from any state

- Done tasks: `git log --oneline --fixed-strings --grep '<frozen subject>' main..HEAD` for each task, then run
  that task's Acceptance commands. Both must hold. The match strings, one per task (each 72 characters or
  fewer):
  - T1 `docs: Move the contributor and deploy guides out of the repository root`
  - T2 `docs(images): Recapture the README screenshots at twice the resolution`
  - T3 `docs(development): Restore why the control plane exists and its cost`
  - T4 `docs(readme): Take the owner's edit, add security notes, fix old claims`
  - T5 `docs(architecture): Draw the streamgraph, precheck limiter and refusal`
  - T6 `docs(playbook): Clear merged side tasks and record work order outcomes`
- Half-done task (uncommitted changes): `git status` and `git diff`. If the changes match the task's Touches,
  finish the remaining unchecked steps. If they touch anything else, stop and ask the owner. Never `git
  checkout`, `restore`, `stash` or `reset` uncommitted work.
- T2 half-done: a running app or browser: stop it by PID (`C:/ssw/tools/guard.py` writes `<name>.csv` in
  `--dir`). Re-capture all four images; partial sets are not landed.
- Pull request half-done: `gh pr list --head docs/s2-readme-diagrams` and the Execution record show where it
  stopped.

## Dispatch

| Wave | Task | Mode | Agents |
|---|---|---|---|
| 1 | T1 root moves | serial | 1 implementer, 1 reviewer |
| 1 | T2 screenshots | code | 1 implementer (live browser, about 30 min), 1 reviewer |
| 2 | T3 DEVELOPMENT story | code | 1 implementer, 1 reviewer |
| 2 | T4 README | code | 1 implementer, 1 reviewer |
| 2 | T5 diagrams | code | 1 implementer, 1 reviewer |
| 3 | T6 bookkeeping | serial | 1 implementer, 1 reviewer |
| after 3 | Pull request and merge | controller | ci-watcher |

- Task metadata (`Wave`, `Mode`, `After`, `Touches`) sits on its own lines, ASCII only. This plan is not fed
  to `packet.py`: its one-line META form uses a middle dot (U+00B7), which AGENTS.md "Markdown Authoring Rules"
  forbids here.
- Peak agents: 3 implementers in wave 2 (plus their nested gate-runners).
- Wave 2 bases: T3, T4 and T5 start from the branch head after T1 and T2 have landed, never from `2a19317b`
  (T3 edits `docs/DEVELOPMENT.md`, which exists only after T1; T4 needs T2's PNGs).
- Landing order: T1, then T2; then T5, T3, T4 (T4 last in wave 2 because it removes the `.jpg` T2 left);
  then T6; then the pull request. Touches are pairwise disjoint within each wave (T1 `README.md` vs T2
  `docs/images/`; wave 2: three different file sets).
- Gates per task: Global Constraints, "Gates and expected advisories". Every commit runs the full landing
  procedure (`pytest -q`, `pre-commit run --all-files`, `--check`); only the post-landing gate-runner is
  scoped to `pre-commit` and `docsync-check`. Hosted CI still runs `browser` (Settled 4).

**Claude route.** Controller builds each brief with
`python C:/ssw/tools/taskbrief.py <plan> <N> <out> <header file>` (it carries "## Global Constraints" and
"### Task N" only); `sdd-implementer` (MODE serial for T1, T6; MODE code with WORKTREE and TASK for T2-T5);
`sdd-reviewer`; landing via `C:/ssw/tools/land.py`, with the controller running `pytest -q` (about 2.5
minutes) and `pre-commit run --all-files` on the staged landing before it commits, per Global Constraints,
"Shared files and the landing commit"; a scoped `gate-runner` after each landing; `ci-watcher` for the pull
request. Mermaid: the controller runs `validate_and_render_mermaid_diagram` on each edited block and reads
`valid`.

**Codex route.** Same scripts and typed agents as the Claude route.

**Gemini route (Antigravity Orchestrator mode; owner ruling O-S2-7).** The Gemini orchestrator dispatches its
own subagents; Claude reviews. No typed agents or landing scripts.

- **Briefs.** First create `.superpowers/sdd/2026-12-04-backlog-assessment/gemini/` (`mkdir -p`;
  `taskbrief.py` does not create it). For each task the orchestrator writes a header file
  `gemini/header-<N>.md` and runs `python C:/ssw/tools/taskbrief.py <plan> <N> gemini/brief-<N>.md
  gemini/header-<N>.md`, which writes the header, then Global Constraints, then that one task (the header
  file must exist; it is required). The header holds the rules and do-not list below, verbatim (Gemini
  has no hooks), then one line naming the plan path, the commit the wave starts from, the task's mode
  (serial for T1, T6; code with its worktree `C:/ssw/g<N>` for T2-T5), the report path
  `gemini/task-<N>-report.md` (its Handoff section drafts the Section 4 entry), and "follow the rules
  above". It dispatches one subagent per task with the brief file as its whole brief.
- **Parallel within a wave.** Each code-mode subagent (T2-T5) works in its own detached worktree
  `C:/ssw/g<N>` (`git worktree add --detach C:/ssw/g<N> HEAD`; check the path is free first; never
  `C:/ssw/t<N>`, `C:/ssw/u<N>` or `C:/ssw/u1`). It runs the code-phase checks and the Mermaid CLI check
  from Global Constraints, then, inside its own worktree only, `git add -- <each path in the task's
  Touches>` (by name, no commit; this stages new files such as T2's
  `docs/images/listening_light_export.png`) and
  `git diff --binary --cached HEAD > <gemini folder>/task-<N>.patch` (binary, so the PNGs travel), and
  writes a report file in the same folder. It never commits and never touches the shared files. Serial
  tasks (T1, T6) run in the branch checkout, one subagent at a time.
- **Only the orchestrator lands.** One task at a time, in the landing order above: `git apply --index
  <gemini folder>/task-<N>.patch` on the branch checkout, add the task's dated Section 4 entry, run the
  full procedure in Global Constraints, "Shared files and the landing commit", and commit with the frozen
  subject. After the patch has landed, remove that task's worktree with
  `git worktree remove --force C:/ssw/g<N>` (it is dirty by design).
- **Stop after each wave (AGENTS.md Commit Rules step 7; owner ruling O-S2-7).** The orchestrator lands
  every task of the wave, appends one line per task to `progress.md` in the `gemini/` folder (task,
  commit, gate result), then STOPS. Claude reviews each landed commit of that wave (one `sdd-reviewer` per
  commit) and returns findings to the owner; Gemini fixes any finding in a new commit, never an amend. The
  next wave starts only after Claude's reviews of the previous wave's commits pass. Nothing is pushed until
  every commit has passed and the owner says push.

Rules and do-not list, verbatim from constraints.md:

- Never `sed -i`; edit with the Edit tool.
- Never `git checkout` or `git restore` a file holding uncommitted work.
- Never `--amend`, rebase, reset, `--no-verify` or `git stash`.
- No attribution trailer or footer in a commit or PR body.
- Scratch goes in one directory you create (`mktemp -d`); delete that exact path before replying.
- Bound every long command with a timeout. Stop by PID anything you start.
- Every browser run goes through `C:/ssw/tools/with_browser_lock.py` with the venv interpreter's absolute path.
- Gemini's workstream (S6, ruling R8) is not ours: never edit its files, review its work, or touch `C:/ssw/u1`.

## Owner questions

- **Q1 Answered (O-S2-6).** `BATCH23_DEFINITION.md:273` lists the four files as staying at the root. Answer: no
  edit; T1's log entry says O-S2-3 supersedes it. T6 records in the Batch 23 hold bullet that the line must cite
  the moved paths before the batch is un-held (Settled 3).
- **Q2 Answered (O-S2-6).** PR #292 put the screenshots in a centred two-column table at `width="400"`.
  Answer: keep that table; the high-resolution captures fill it, and each image links to itself so a click
  shows it full size. A larger image or video below the table is planned for later, out of scope here.

## Addendum (2026-12-05, Task 2 screenshot viewport conflict)

Task 2's initial capture at `830 CSS px` showed that two constraints in the original Screenshot rules could
not hold simultaneously: `docs/images/results_light_top_albums.png` required Artist Spotlight to be visible
beside the Top Albums table, while `templates/results.html:133` places the side rail via `lg:grid-cols-12`
(`@media (width >= 64rem)` = `1024 px` in `static/css/tailwind.css:1982` and `static/css/results.css:40`),
stacking `#artist-spotlight-card` below the 54-row table at `830 px`. Similarly, `static/css/unmatched.css:36`
opens the two-column reason panel layout only at `@media (min-width: 1280px)`. Extending the breakpoint
pattern already used for Listening (`1024 px` for `MOBILE_MAX_WIDTH = 860`):

- Loading stays at viewport `830 CSS px` (`640 <= W <= 830`).
- Results uses viewport `1024 CSS px` (`640 <= W <= 1024`) so Artist Spotlight sits beside the leaderboard.
- Unmatched uses viewport `1280 CSS px` (`640 <= W <= 1280`) so two reason panels render side by side.
- Listening stays at viewport `1024 CSS px` (`640 <= W <= 1024`).

Unchanged: PNG only, uncompressed, `device_scale_factor=2`, `IHDR width == 2W >= 1280`, and README
`D = min(400, IHDR width / 2) = 400`.

## Execution record

| Task | Commit | Date | Gate result |
|---|---|---|---|
| T1 | `2f8129ed` | 2026-12-05 | `pytest -q` 3136 passed; `pre-commit` + `docsync --check` + `linkcheck` pass |
| T2 | `8519860d` (addendum `67757269`) | 2026-12-05 | `pytest -q` 3136 passed; `pre-commit` + `docsync --check` + PNG/IHDR checks pass |
| T3 | `3d206a43` | 2026-12-05 | `pytest -q` 3136 passed; `pre-commit` + `docsync --check` + `facts.py` + `linkcheck` pass |
| T4 | `1dbdfdd0` | 2026-12-05 | `pytest -q` 3136 passed; `pre-commit` + `docsync --check` + content check + `linkcheck` pass |
| T5 | `f27ec8fc` | 2026-12-05 | `pytest -q` 3136 passed; `pre-commit` + `docsync --check` + `mmdc` + content check + `linkcheck` pass |
| T6 | `437a8adc` | 2026-12-05 | `pytest -q` 3136 passed; `pre-commit` + `docsync --check` + `linkcheck` pass |
| Pull request | | | |
