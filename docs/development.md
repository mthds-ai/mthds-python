# Developing mthds-python

## The Python interpreter

The development environment in `.venv` runs the Python version that `.python-version`, at the repository root, names. The Makefile reads that file and hands the version to every uv command it runs, and uv reads the same file on its own when you call it outside the Makefile, so the terminal, the editor and CI agree on one interpreter. An environment built on another Python moves back to the pinned one at the next `make install`, whose `uv sync` replaces a `.venv` that runs a version other than the one requested; the targets that only run tools out of `.venv`, such as `make test`, use it as they find it.

To try another version that `requires-python` in `pyproject.toml` allows, run `PYTHON_VERSION=3.11 make install`, or set `UV_PYTHON`, which the Makefile honours the same way, and a plain `make install` afterwards returns the environment to the pin. CI tests every supported version: each job of the lint and test matrices sets `UV_PYTHON` to its version for the whole job and ends by checking that `.venv` ran that version.

## Running the tests

In this public repository an agent does not run the full test suite on the laptop: no `make agent-test`, no `make gha-tests` and no `make test` without `TEST=`. GitHub-hosted runners cost nothing for a public repository, and `tests-check.yml` runs the whole suite (`make gha-tests`) on every supported Python for every pull request, drafts included, so the laptop's run only duplicates it while slowing every other session on the machine.

- **A focused run stays local.** While writing or debugging a change, run the test file, the test or the few tests you are iterating on: `make test TEST=<expression>`, which hands the expression to `pytest -k`, or `.venv/bin/pytest tests/unit/test_<module>.py`. It still goes through the workspace's `test-gate` when the gate asks.
- **`make agent-check` runs locally before every push.** It fixes unused imports, formats, lints and type-checks, the fixing counterparts of what `lint-check.yml` runs read-only on the pull request.
- **`make local-test` runs beside it, before every push.** It runs exactly the tests CI never runs, and nothing else, so they still run on every change although CI cannot run them. It is a small, focused selection, not the suite, and it goes through `test-gate` like any other local run.
- **The draft pull request's CI is the validation.** Push the branch, open the pull request into `dev` as a draft, and let the run GitHub starts on it test the change; its green `Tests (all)` is what the landing relies on.
- **A release follows the same rule.** The `/release` skill runs no local suite, only `make local-test`; the release pull request's green CI, the full matrix on its last head, is the gate before its merge into `main`.

CI runs every test on Linux (`ubuntu-latest`), so a test that only a Mac can run skips there every time. Those tests are the set `make local-test` runs, listed by node id in the Makefile's `LOCAL_TEST_SELECTION`: today, the method-tree lister's test that a lone file named in another letter case lists as held, which needs a file system that folds letter case, as macOS's default one does. On Linux it skips with its own reason, which is expected. The inverse holds for the method-tree corpus cases that need a case-sensitive file system: they skip on a Mac and run on Linux, so CI covers what a Mac cannot (see [method-tree.md](method-tree.md)). A test joins `LOCAL_TEST_SELECTION` when it runs on a developer's Mac and skips on every CI runner; a test needing a model or a hosted plane never does. A human contributor may still run `make test` before opening a pull request, as `CONTRIBUTING.md` describes.

## The dependency canary

The committed `uv.lock` hides a dependency release that breaks a fresh install: pull request CI runs on the locked versions, while an installed package gets the newest ones its ranges allow. `dependency-canary.yml` upgrades to those every day, runs the whole suite, then uses the built package in a clean environment. It also runs on a pull request that changes the workflow itself, and is not a required check.

When it is red, a fresh install may be broken today:

1. **Find the package.** The upgrade step prints every version that moved. Compare it with the last green run, or upgrade one suspect at a time with `uv lock --upgrade-package <package>`. A test that also fails on the locked versions has nothing to do with a dependency.
2. **Adapt the code** when the fix is small and works on both the locked and the newest version. **Otherwise cap the range** just below the release that breaks, with a comment beside it saying what fails and what lifting the cap takes.
3. **Release.** Published versions keep their ranges, so only a new release repairs a fresh install.

## Branches and publishing

Work lands on `dev`, the repository's default branch, and only a `release/vX.Y.Z` branch merges into `main`, as `guard-branches.yml` enforces. The push that merge makes to `main` is the one event that publishes: `publish.yml` builds the package from that commit, uploads it to PyPI, and creates the GitHub Release with its `vX.Y.Z` tag. The tag is created by `gh release create` with `--target "$GITHUB_SHA"`, so it names the merge commit on `main` that was built and published; without that flag GitHub would place a new tag at the head of the default branch, `dev`, which holds work that is not in the release.

Because `dev` is the default branch, the workflows started by `pull_request_target` and `issue_comment` events, `guard-branches.yml` and `cla.yml`, run the version of their file that is on `dev`, whatever the pull request's base: a change to either takes effect as soon as it merges into `dev`.
