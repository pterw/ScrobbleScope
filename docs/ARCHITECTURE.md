# ScrobbleScope: development cycle and runtime architecture

Canonical index for the development, runtime, pipeline, and repository-tooling
diagrams. Each linked document owns one diagram so corrections have one place
to land. The code remains authoritative when a diagram and implementation
disagree.

Last verified against the tree on 2026-12-05 (every module-level import in
`scrobblescope/`, `scripts/docsync/`, and the worktree guard compared with
the drawn edges, and the call paths in the two sequence diagrams read against
`orchestrator/`, `heatmap.py`, `routes/`, `lastfm.py`, and `static/js/heatmap.js`;
`documentation-tooling.md` was left untouched and omits three `frontend-gate`
slice imports).

**Arrow semantics.** Solid arrows between Python modules are imports. Between
documents they show which file owns or feeds another. Elsewhere they are
requests, calls, or containment. Dotted arrows are edges that are not imports:
responses, polls, deployment, dispatch through an injected callable, and one
annotation pointer that marks the current work order. Sequence arrows are calls
and returns. Each detail document calls out omitted import edges.

## 1. AI-driven development cycle

Bootstrap, bounded work, validation, review, merge, and post-merge realignment:
[AI-driven development cycle](architecture/development-cycle.md).

## 2. Full-stack application architecture

Browser, Flask runtime, background pipelines, state, external services, and
deployment: [Full-stack application architecture](architecture/runtime-system.md).

## 3. Top Albums request and enrichment sequence

Job admission, Last.fm retrieval, Spotify enrichment with a Deezer fallback,
the deferred MusicBrainz correction pass, result storage, and polling:
[Top Albums sequence](architecture/top-albums-sequence.md).

## 4. Heatmap request and rendering sequence

Job admission, partial-data handling, UTC aggregation, polling, and rendering:
[Heatmap sequence](architecture/heatmap-sequence.md).

## 5. Documentation and tooling architecture

Canonical documents, docsync, the worktree guard, pre-commit, and CI:
[Documentation and tooling architecture](architecture/documentation-tooling.md).

## Source references

- Rules and bootstrap order: `AGENTS.md`
- Active work and handoff state: `docs/agents/PLAYBOOK.md`, Sections 3 and 4
- Batch scope: the active `BATCHN_DEFINITION.md` named in `docs/agents/PLAYBOOK.md`
  Section 3 (repo root while active; `docs/history/definitions/` once closed)
- Complete module graph: `.claude/SESSION_CONTEXT.md`, Section 4
- Product overview: `README.md`, Architecture
- CI gate: `.github/workflows/test.yml`
- Diagram workflow: `.github/instructions/mermaid.instructions.md`
- Agent-skill configuration: `docs/agents/`
- Declared duplicated facts and retired claims: `config/docsync.toml`
- Open defects and their status: `docs/agents/FINDINGS.md`
- Job state, key runtime facts, and architecture: `README.md`
