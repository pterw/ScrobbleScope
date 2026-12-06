# Developer guide

This guide tells you how to set up ScrobbleScope, run it, test it and check a change before you commit. Each command has one line that says why you run it. The rules for commits and tests are in [AGENTS.md](../AGENTS.md). To learn why the tooling exists, read [How I build ScrobbleScope with coding agents](DEVELOPMENT.md).

## Set up

Follow [Getting Started in the README](../README.md#getting-started) for the clone, the virtual environment and the provider credentials. Then do these steps:

1. Install `requirements-dev.txt` instead of `requirements.txt`. It adds the test and lint tools.
2. Copy `.env.example` to `.env` and add the provider keys. The tests do not need real keys.
3. Install the browsers once, for the browser tests and the frontend gate:

```bash
python -m playwright install chromium firefox
```

A linked git worktree uses the `.venv` of the primary checkout. Do not make a second one. `AGENTS.md` ("Environment Setup") tells you how to find the correct Python path from a worktree. Ask the owner before you add a package.

## Start the app

```bash
python app.py
```

This starts the Flask debug server on `http://127.0.0.1:5000/`.

To use the Postgres cache, set `DATABASE_URL` in `.env`. Without it, the app runs and treats every album as a cache miss. [AGENT_NOTES.md](agents/AGENT_NOTES.md) gives the local container name and the connection string. When the `ss-postgres` container exists, this command starts it and then the app:

```bash
python scripts/dev/dev_start.py
```

`python init_db.py` creates the cache tables. Fly.io runs it as the release command. It does nothing when `DATABASE_URL` is not set, and it does not read `.env`, so export the variable in your shell first.

## Run the tests

Run the tests that do not need a browser. CI runs this set with a coverage floor of 70 percent:

```bash
python -m pytest -m "not browser" -q
```

Run the browser tests, after you install the browsers:

```bash
python -m pytest -m browser -q
```

`python -m pytest -q` runs both sets. To run part of the suite, give the file names, for example `python -m pytest tests/test_docsync_*.py -q`. Test files are named `test_<module>.py` after the module they cover. Each test names the behaviour it guards. `AGENTS.md` ("Test Quality Rules") gives the full rules.

## Check a change before you commit

The commit procedure is in `AGENTS.md` ("Commit Rules"). Write the PLAYBOOK log entry first, then run these checks.

Run every pre-commit hook on the whole tree:

```bash
pre-commit run --all-files
```

If `ruff format` or `end-of-file-fixer` changes a file, the hook fails. Stage the changed files and run it again.

Check that the state documents agree:

```bash
python scripts/doc_state_sync.py --check
```

A `WARNING` line is information, and the exit code stays 0. An `ERROR DOC...` line is a defect, and the command exits 1. [documentation-tooling.md](architecture/documentation-tooling.md) lists every code.

After a full test run, record the new test count. The script writes it to every place that repeats it:

```bash
python scripts/doc_state_sync.py --fix --test-count N
```

Replace `N` with the total from your own `python -m pytest -q` run. Do not run `--paginate-archives` or `--cold-storage` unless you intend to: they rewrite archive pages.

The commit hook refuses a commit that stages the docsync code itself, so a change to the tool cannot approve itself. To bypass the docsync hook for one commit, use `SKIP=doc-state-sync-check git commit`. Never use `--no-verify`.

## Check the worktree

The worktree guard checks that your branch is safe to work on. It only reads and reports. Run it before you start, and add `--offline` when you have no network:

```bash
python scripts/dev/check_worktree_alignment.py --base-ref main --offline
```

Each problem has a `WT` code and a `Remediation:` line that tells you what to do:

| Code | Meaning |
|---|---|
| `WT000` | All clear. The line also gives the Python, pytest and pre-commit paths to use. |
| `WT003` | A batch is active, and your branch is not the branch it names. |
| `WT010` | The worktree has uncommitted or untracked files. |
| `WT012` | `HEAD` is detached. Ask the owner which branch to use. |

The pre-commit hook runs the guard in advisory mode. It reports `Passed` even when it prints an error code.

## Build the stylesheet

The interface uses the standalone Tailwind CSS binary and daisyUI, with no Node project. The source is `static/css/tailwind.src.css`, and production serves the committed `static/css/tailwind.css`.

Build once before you commit a stylesheet or template change, or watch while you work:

```bash
python scripts/dev/tailwind_build.py
python scripts/dev/tailwind_build.py --watch
```

The first run downloads the pinned binary and two daisyUI files into the ignored `scripts/bin/` folder and checks their SHA-256 values. Stop watch mode before you run the one-shot build. Commit the source and the generated CSS together.

`--check` rebuilds the stylesheet and exits 1 if the result is different from the committed file. The `tailwind-css-drift` hook and CI run it. Do not edit the generated CSS by hand, because the check rebuilds it.

## Run the browser gates

Run only one browser job at a time on a machine. Parallel Playwright runs can fail with `ERR_NO_BUFFER_SPACE`.

Test the Results page scripts in an isolated Chromium, with a controlled clock and no server:

```bash
python scripts/dev/results_behavior_tests.py
```

Run the full-page gate. It starts the app on a free loopback port and stops it when it finishes:

```bash
python scripts/dev/frontend_gate.py
```

Read only three things in the output: the `checks selected` line, any `FAIL` line and the exit code. Ignore the Flask log lines, including `Failed to fetch Spotify token`, which comes from the placeholder credentials. A `FAIL` line names the browser, the check, the profile and the measured value against its limit. Fix the value in the source CSS, rebuild the stylesheet, and run the gate again. `--headed` shows the browser windows. `config/frontend_gate_checks.toml` selects the checks, and [ui-accessibility.md](agents/ui-accessibility.md) gives the rules they enforce.

## Continuous integration

The workflow is `.github/workflows/test.yml`, named Quality Gate. It runs on pull requests, on pushes to `main` and `wip/**`, and on manual dispatch. It has four jobs:

1. `changes` decides if a pull request changes only documentation.
2. `checks` runs the docsync preflight, `pre-commit run --all-files` and the tests that do not need a browser. An advisory `pip-audit` step scans both requirements files.
3. `browser` runs the browser tests, the Results behaviour tests and the frontend gate. A documentation-only pull request skips it.
4. `quality-gate` is the one required check. It passes when the other jobs pass, or when `browser` was skipped for a documentation-only change.

`scripts/dev/ci_jobs.py` holds the path rules and the aggregation rule. A merge to `main` deploys the app to Fly.io. [DEPLOY.md](DEPLOY.md) gives the release command, the machine settings and the recovery steps.

## Probe a running instance

Two scripts in `scripts/testing/` send real searches to a running instance:

- **`smoke_cache_check.py`**: runs the same search more than once (`--runs`) and reports if a later run found album metadata in the Postgres cache
- **`concurrent_users_test.py`**: sends searches at the same time (`--concurrency`, default 3) and reports each result against the job-slot limit

Both call the real providers through the instance. Point `--base-url` at a local instance. Do not point them at production without the owner's approval.

## Troubleshooting

- **The app does not start in production mode**: `SECRET_KEY` is weak or a provider key is missing. Development mode only shows a warning.
- **A browser test or the gate cannot start a browser**: run `python -m playwright install chromium firefox`, and run one browser job at a time.
- **`init_db.py` prints `skipping schema init`**: `DATABASE_URL` is not set in your shell.
- **`pre-commit` prints `ERROR WT003` but reports `Passed`**: the worktree hook is advisory. Read its `Remediation:` line and check your branch.
- **`doc_state_sync.py --check` prints `WARNING DOC024` or a root `BATCH` file warning**: these are information only, and the exit code stays 0.
