import os
import shutil
import subprocess  # ruff: ignore[suspicious-subprocess-import]

import pytest

from mthds.method_tree.gitignore import GitPattern, PatternList
from mthds.method_tree.tree_path import directories_of
from tests.unit.method_tree.test_data import GitPatternCases

GIT = shutil.which("git")
TOPICS = list(GitPatternCases.PATTERNS)
FIELDS_PER_PATH = 4


@pytest.fixture(scope="module")
def git_answers(tmp_path_factory: pytest.TempPathFactory) -> dict[str, dict[str, GitPattern | None]]:
    """For each case, the line `git check-ignore` names for each file, asked once for every case, each in a directory of its own."""
    if GIT is None:
        pytest.skip("git is not installed")
    home = tmp_path_factory.mktemp("home")
    repository = tmp_path_factory.mktemp("repository")
    env = {
        "PATH": os.environ["PATH"],
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(home),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
    }
    asked: list[str] = []
    for index_topic, topic in enumerate(TOPICS):
        directory = repository / f"case{index_topic}"
        for tree_path in GitPatternCases.FILES:
            location = directory / tree_path
            location.parent.mkdir(parents=True, exist_ok=True)
            location.touch()
            asked.append(f"case{index_topic}/{tree_path}")
        (directory / ".gitignore").write_bytes(GitPatternCases.PATTERNS[topic].encode())
    subprocess.run([GIT, "init", "-q", "--template=", str(repository)], env=env, check=True)  # ruff: ignore[subprocess-without-shell-equals-true]
    config = ["-c", "core.ignoreCase=false", "-c", "core.precomposeUnicode=false"]
    completed = subprocess.run(  # ruff: ignore[subprocess-without-shell-equals-true]
        [GIT, "-C", str(repository), *config, "check-ignore", "--no-index", "--verbose", "--non-matching", "-z", "--stdin"],
        env=env,
        input="\0".join(asked).encode(),
        capture_output=True,
        check=True,
    )
    fields = completed.stdout.decode().split("\0")[:-1]
    assert fields[FIELDS_PER_PATH - 1 :: FIELDS_PER_PATH] == asked
    answers: dict[str, dict[str, GitPattern | None]] = {topic: {} for topic in TOPICS}
    for index_path, path in enumerate(asked):
        directory_name, _, tree_path = path.partition("/")
        source, line, pattern, _ = fields[index_path * FIELDS_PER_PATH :][:FIELDS_PER_PATH]
        answer = GitPattern(negative=pattern.startswith("!"), line=int(line)) if source else None
        answers[TOPICS[int(directory_name.removeprefix("case"))]][tree_path] = answer
    return answers


def _verdict(pattern_list: PatternList, tree_path: str) -> GitPattern | None:
    """The pattern deciding a file as git tells it: the one keeping out the outermost directory above it kept out, or the file's own."""
    for directory in directories_of(tree_path):
        matched = pattern_list.last_match(directory, is_dir=True)
        if matched is not None and not matched.negative:
            return matched
    return pattern_list.last_match(tree_path, is_dir=False)


class TestMethodTreeGitignoreAgainstGit:
    @pytest.mark.parametrize("topic", TOPICS)
    def test_the_deciding_line_is_the_one_git_names(self, topic: str, git_answers: dict[str, dict[str, GitPattern | None]]):
        """Every file is decided by the line `git check-ignore --verbose` names, or by none where it names none."""
        pattern_list = PatternList.make_from_bytes(GitPatternCases.PATTERNS[topic].encode(), base="")
        assert {tree_path: _verdict(pattern_list, tree_path) for tree_path in GitPatternCases.FILES} == git_answers[topic]
