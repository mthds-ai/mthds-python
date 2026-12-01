# Developing mthds-python

## The Python interpreter

The development environment in `.venv` runs the Python version that `.python-version`, at the repository root, names. The Makefile reads that file and hands the version to every uv command it runs, and uv reads the same file on its own when you call it outside the Makefile, so the terminal, the editor and CI agree on one interpreter. An environment built on another Python moves back to the pinned one at the next `make install`, whose `uv sync` replaces a `.venv` that runs a version other than the one requested; the targets that only run tools out of `.venv`, such as `make test`, use it as they find it.

To try another version that `requires-python` in `pyproject.toml` allows, run `PYTHON_VERSION=3.11 make install`, or set `UV_PYTHON`, which the Makefile honours the same way, and a plain `make install` afterwards returns the environment to the pin. CI tests every supported version: each job of the lint and test matrices sets `UV_PYTHON` to its version for the whole job and ends by checking that `.venv` ran that version.

## Running the tests

In this public repository an agent does not run the full test suite on the laptop: no `make agent-test`, no `make gha-tests` and no `make test` without `TEST=`. GitHub-hosted runners cost nothing for a public repository, and `tests-check.yml` runs the whole suite (`make gha-tests`) on every supported Python for every pull request, drafts included, so the laptop's run only duplicates it while slowing every other session on the machine.

- **A focused run stays local.** While writing or debugging a change, run the test file, the test or the few tests you are iterating on: `make test TEST=<expression>`, which hands the expression to `pytest -k`, or `.venv/bin/pytest tests/unit/test_<module>.py`. It still goes through the workspace's `test-gate` when the gate asks.
- **`make agent-check` runs locally before every push.** It fixes unused imports, formats, lints and type-checks, the fixing counterparts of what `lint-check.yml` runs read-only on the pull request.
- **The draft pull request's CI is the validation.** Push the branch, open the pull request into `dev` as a draft, and let the run GitHub starts on it test the change; its green `Tests (all)` is what the landing relies on.
- **A release follows the same rule.** The `/release` skill runs no local suite; the release pull request's green CI, the full matrix on its last head, is the gate before its merge into `main`.

CI runs every test the suite holds; none is held back from it. The method-tree cases that need a case-sensitive file system are skipped on macOS and run on Linux, so CI covers what a Mac cannot (see [method-tree.md](method-tree.md)). A human contributor may still run `make test` before opening a pull request, as `CONTRIBUTING.md` describes.
