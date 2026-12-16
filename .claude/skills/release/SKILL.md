---
name: release
description: >
  Cut a release of mthds-python, the `mthds` Python package published to PyPI:
  the release/vX.Y.Z worktree, the pyproject.toml bump and the uv.lock that
  follows, the changelog entry, the lint and type gates, make local-test, the corpus parity check
  against mthds-js, one commit, and a pull request to main whose green CI
  is the test gate. Use when the user
  says "release", "cut a release", "bump version", "prepare a release", "make a
  release", "ship it", "create release branch", "promote dev to main", "tag a
  version", or any variation of shipping a new version of the mthds Python
  package. Changelog content passed inline ("/release Added a base runner
  option") becomes the entry. The merge is landed by /ledger-land, never by this
  skill.
---

# Releasing mthds-python

The procedure is the workspace release play, [`docs/workspace/releasing.md`](../../../../docs/workspace/releasing.md) at the workspace root — read it first, then run it with what follows. The repo key is `mthds-python`, the base is `dev`, and the pull request targets `main`: `guard-branches.yml`'s `gate-main` job refuses any head branch but `release/vX.Y.Z` into `main`, so there is no other way in. The release worktree is `_mthds-python--release`, made with `wt add mthds-python release --branch release/vX.Y.Z`. The repo declares neither `.worktree.toml` nor `.worktreeinclude`, so `wt` resolves the base from `origin/dev` and provisions with the Makefile's `install` target, which is what creates the `.venv` every gate below runs out of.

## What ships

The merge to `main` publishes, from `publish.yml`, which fires on the push (`on: push: branches: [main]`) — so the run is keyed to `main` and its `headSha` is the merge commit itself:

- **The `mthds` package on PyPI.** The `build` job runs `python3 -m build`, and the `publish-to-pypi` job uploads the dists by trusted publishing into the `pypi` environment, <https://pypi.org/p/mthds>. The upload passes no `skip-existing`, so a push to `main` carrying a version PyPI already holds fails there — and nothing else stands between an unbumped push and that failure, since `version-check.yml` runs on pull requests only.
- **The GitHub Release and the `vX.Y.Z` tag**, by the same workflow's `github-release` job, which needs both of the others. The notes are the changelog section for the version read out of `pyproject.toml` — everything from its `## [vX.Y.Z] - ` heading down to **two** lines above the next `## [v…] - ` heading, with blank lines dropped and each line's leading and trailing whitespace stripped — handed to `gh release create` alongside `--generate-notes`. The slice stops two lines short rather than one because the workflow subtracts a line twice, so the line sitting directly above the next heading never reaches the notes: harmless while that line is the blank separator the changelog format puts there, and a silently missing last bullet if an entry is ever written flush against the heading below it. Keep the blank line between sections. When no such heading is found the step warns, leaves the notes empty and exits 0, so the Release ships carrying the bare line `Release vX.Y.Z` instead of failing. The tag exists only as a side effect of `gh release create`, which the workflow calls with `--target "$GITHUB_SHA"` so that the tag lands on the merge commit the run published rather than on the head of the default branch, which is `dev`; nothing in the workflow runs `git tag -a`, so the tag is lightweight and `git describe` reads it only with `--tags`.
- **Nothing else.** No documentation site is deployed: `docs/` ships inside the repo and no workflow publishes it anywhere.

Sigstore signing runs **before** the Release is created and carries no `continue-on-error`, so a signing outage leaves the version published on PyPI with no tag and no GitHub Release at all. The cure is to re-run that run's **failed jobs**, which keeps the successful upload; a fresh full run would fail at the upload over the files already on PyPI. No workflow in this repo declares `workflow_dispatch`, so the run the push to `main` created is the only run there is.

The landing verifies the publish — the run, the registry's answer, the tag:

```bash
gh run list --workflow=publish.yml --branch main --limit 3 --json conclusion,headSha,url  # the run whose headSha is the merge commit: success
curl -s https://pypi.org/pypi/mthds/json | jq -r .info.version                            # the registry's answer: X.Y.Z
git fetch --tags --prune origin && git tag --list vX.Y.Z                                  # the tag
```

`gh release view vX.Y.Z` confirms the Release and its notes. The registry can equally be read with `pip index versions mthds` where a `pip` is on the PATH — the worktree's uv-made venv has none.

## Version files and the lock

- **`pyproject.toml`** — the `[project]` table's `version`, and nothing else in the file. Keep it the file's **first** `version = ` line and keep it starting at column zero: `changelog-check.yml` and `publish.yml` both read it with `grep -m 1 'version = '`, and `version-check.yml` with `grep '^version'`.
- **`uv.lock`** — regenerated by `make li` (`make lock` then `make install`, that is `uv lock` followed by `uv sync --all-extras`), run after the bump so the lockfile records the new number. If it fails, stop and report it rather than committing a stale lock: `package-check.yml` runs `uv lock --locked` and diffs the file on every pull request.
- **Also stamped: nothing.** The release number lives in `pyproject.toml` alone — no `__version__`, no README badge, no literal in `docs/`. The other version numbers the package declares are **not** this one, and a release never touches them: `MTHDS_STANDARD_VERSION` in `mthds/package/manifest/schema.py` and `PROTOCOL_VERSION` in `mthds/protocol/protocol.py` are copies of cuts made by the MTHDS standard, moved when the standard moves and never because this library is shipping. `docs/versioning.md` is the account of every number in play and which of them this repo owns.

## Gates

Run in the worktree, in this order, before the commit:

1. **`make agent-check`** — unused imports, ruff format, ruff lint, pyright, mypy. **It rewrites files** (`fix-unused-imports`, `format`, and `lint`, which is `ruff check --fix`), so whatever it touches joins the release commit. These are the fixing counterparts of exactly what `lint-check.yml` runs read-only on the pull request — `merge-check-ruff-format`, `merge-check-ruff-lint`, `merge-check-pyright`, `merge-check-mypy` — across every supported Python, so a red one here is a red pull request there. Red blocks the release: fix the code, never loosen the target. `make check` additionally runs pylint, which no workflow does; it is not part of this flow.
2. **`make local-test`** — the tests CI never runs, because they need macOS while CI runs on Linux: a small selection listed in the Makefile's `LOCAL_TEST_SELECTION`, not the suite. Red blocks the release like any other gate.
3. **The protocol fixture corpus, against `mthds-js`.** `tests/fixtures/protocol/` is committed byte-identically in this repo and in `mthds-js`, and `protocol-corpus-parity.yml` checks the sibling out on every pull request and fails on any difference, so a release promoting a one-sided recapture opens red. Read the sibling's checkout before committing, with the workflow's own exclusions:

   ```bash
   diff --recursive --brief -x README.md -x '*.fixture.ts' tests/fixtures/protocol ../mthds-js/tests/fixtures/protocol
   ```

   That reads `mthds-js`'s main checkout, which under the main-checkout invariant sits on `dev` — the branch CI falls back to — so bring it current before trusting a green result, and treat the CI job as the authority. A difference is never repaired on the release branch: the capture is regenerated from `pipelex` and copied into both mirrors at once, which is the `projection-corpus-update` skill's job and a separate pull request in each repo, and the release waits for both. The mechanics are `tests/fixtures/protocol/README.md`, and the cross-repo authority is `conformance/scripts/check-protocol-fixture-parity.py`.

**No local test suite.** In this public repository the release does not run `make agent-test` or any other full pytest run on the laptop; `make local-test` is the only local test run. The tests run in CI: `tests-check.yml` runs `make gha-tests` (`pytest --exitfirst --quiet`) on every supported Python on the release pull request, and its green `Tests (all)`, together with every other check below, on the pull request's last head is the gate before the merge into `main`. A red test there is fixed on the release branch and pushed, which starts the next run by itself; the merge waits for that run to go green.

## The release commit

`pyproject.toml`, `uv.lock`, `CHANGELOG.md`, and each file `make agent-check` rewrote — staged by name.

## CI on the release pull request

- **`guard-branches.yml`** (`gate-main`) — the head branch into `main` matches `^release/v[0-9]+\.[0-9]+\.[0-9]+$` exactly. Its `protect-workflows` job additionally refuses a change under `.github/workflows/` from an author whose effective repository permission is not `write` or `admin`.
- **`version-check.yml`** — the `pyproject.toml` version equals the version in the branch name. A head that does not match the release form does not slip past it: the first step calls a non-match "skipping" and exits 0, but that ends the step alone, and the comparison in the last step then runs against an empty branch version and fails.
- **`changelog-check.yml`** — `CHANGELOG.md` carries a `## [vX.Y.Z] - ` heading for the version in `pyproject.toml`. It asserts nothing about `[Unreleased]`; leaving none behind is the play's rule, not CI's.
- **`package-check.yml`** (`uv-lock-check`, on every pull request) — `uv lock --locked` leaves `uv.lock` unchanged.
- **`lint-check.yml`** — the merge checks on every supported Python; the aggregator job `Lint (all versions)` is the single required status.
- **`tests-check.yml`** — `make gha-tests` on every supported Python; the aggregator job `Tests (all)` is the single required status, and since no local suite runs before the release, this is where the release is tested.
- **`protocol-corpus-parity.yml`** — `tests/fixtures/protocol/` byte-identical with `mthds-js`, excluding `README.md` and the `*.fixture.ts` twins. It prefers the sibling's branch of the same name as the head and falls back to the sibling's `dev`. A `release/vX.Y.Z` head therefore reaches `dev` only when `mthds-js` holds no branch of that exact name: a release branch left on the sibling's origin after its own merge would be matched instead, and the two repos' version lines are independent but not disjoint. The job's `Resolve the sibling ref` step prints the ref it chose — read that rather than assuming `dev`.
- **`cla.yml`** — the CLA assistant, allowlisted through the `CLA_ALLOWLIST` repository variable.

Nothing in CI compares the new version against the one already on `main`: `version-check.yml` checks equality with the branch name and no more, so a version that is not an increase passes the pull request and fails after the merge, at the PyPI upload.

## Particulars

- **No pre-release form reaches `main`.** `publish.yml` does detect a PEP 440 `a`, `b` or `rc` suffix and marks the GitHub Release a pre-release, which reads like permission — but nothing can carry such a version through: `guard-branches.yml` refuses a `release/v0.6.0rc1` head into `main` outright, and `version-check.yml` fails on the mismatch between a suffixed `pyproject.toml` version and the plain number in a `release/vX.Y.Z` branch name. Ship a plain `X.Y.Z`. The `pre-release/v*` base branch that `guard-branches.yml`'s `gate-release` job tolerates publishes nothing either, since `publish.yml` fires only on the push to `main`.
- **The changelog heading carries the `v`** — `## [vX.Y.Z] - YYYY-MM-DD`, which is exactly what `changelog-check.yml` greps for and what `publish.yml` slices the Release notes out of. No `[Unreleased]` heading is left behind; the next change re-creates one.
- **The fixture corpus is half of a pair.** A capture lands in `mthds-python` and `mthds-js` or in neither, so a release is also a statement that the sibling's `dev` carries the same bytes. That is what gate 3 and `protocol-corpus-parity.yml` are for.
- **A release arms no follow-ups on its own.** A release files nothing in the ledger, so anything that must happen after this version ships is filed by hand in the play's step 3 with `ledger new --owner <repo> … --after-release mthds-python@X.Y.Z`, or put on an item already open with `ledger link <id> --after-release mthds-python@X.Y.Z`, and it becomes ready by itself once the `vX.Y.Z` tag is in this repo's checkout.
- **The back-merge is a merge commit.** `dev` carries a `Merge main into dev after the vX.Y.Z release` commit after each release rather than a fast-forward; `/ledger-land` makes it, and `CHANGELOG.md` is the one conflict it expects.
