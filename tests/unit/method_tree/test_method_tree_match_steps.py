import os
from pathlib import Path
from time import thread_time
from typing import IO, Any

import pytest
from pytest_mock import MockerFixture

from mthds.method_tree import lister
from mthds.method_tree.exceptions import MatchStepLimitError, TreeLimitError
from mthds.method_tree.gitignore import PatternList, StepCounter, wildmatch
from mthds.method_tree.lister import list_method_tree
from mthds.method_tree.models import TreeLimits
from mthds.method_tree.vocabulary import TreeLimitKind

SHORT_PATHS = [f"methods/sub{index_path}/bundle.mthds" for index_path in range(10)]
# How many times longer the longer of two patterns or paths is, and the most its steps may grow
# when they grow in proportion.
GROWTH = 16
LINEAR_GROWTH = 1.2 * GROWTH
# A limit a caller may choose for a hosted listing, and the part of it an ordinary tree may take.
GENEROUS_LIMIT = 50_000_000
ORDINARY_LIMIT = GENEROUS_LIMIT // 20

MANIFEST_TEXT = '[package]\naddress = "github.com/acme/letters"\nversion = "1.0.0"\ndescription = "Letters"\n'


def _steps_of(pattern: str, tree_paths: list[str], *, line: int | None) -> int:
    """The steps one pattern takes over some paths, each of which it matches when `line` is 1 and refuses when it is None."""
    pattern_list = PatternList.make_from_entries([pattern], base="")
    counter = StepCounter()
    for tree_path in tree_paths:
        matched = pattern_list.last_match(tree_path, is_dir=False, counter=counter)
        assert (matched.line if matched is not None else None) == line
    return counter.steps


def _source_of_brackets(*, shift: int) -> bytes:
    """A source of many lines, each a bracket expression of 16 members listing a set of its own, some members moved up by `shift`."""
    lines: list[str] = []
    for number in range(16_000):
        members = [f"\\{chr(40 + index + shift * (number >> index & 1))}" for index in range(16)]
        lines.append(f"[{''.join(members)}]x")
    return "\n".join(lines).encode()


def _reading_time(source: bytes) -> float:
    """The processor time this thread takes to read a source, which must count one step for each byte."""
    counter = StepCounter()
    start = thread_time()
    PatternList.make_from_bytes(source, base="", counter=counter)
    elapsed = thread_time() - start
    assert counter.steps == len(source)
    return elapsed


class TestMethodTreeMatchSteps:
    def test_reading_a_source_takes_a_step_for_each_byte(self):
        counter = StepCounter()
        PatternList.make_from_bytes(b"?" * (1 << 20) + b"\n", base="", counter=counter)
        assert counter.steps == (1 << 20) + 1
        PatternList.make_from_entries(["*.log", "build/"], base="", counter=counter)
        assert counter.steps == (1 << 20) + 1 + len("*.log") + len("build/") + 2

    @pytest.mark.parametrize(
        ("entries", "steps"),
        [
            pytest.param(["é" * 100], 201, id="two bytes for each character"),
            pytest.param(["€", "😀", "a"], 3 + 4 + 1 + 3, id="several entries of characters of several lengths"),
            pytest.param(["é\udce9"], 2 + 1 + 1, id="a byte that is not UTF-8"),
            pytest.param(["#\ud800"], 1 + 1 + 1, id="a comment holding a surrogate that stands for no byte"),
        ],
    )
    def test_reading_entries_takes_a_step_for_each_utf8_byte_and_each_entry(self, entries: list[str], steps: int):
        counter = StepCounter()
        PatternList.make_from_entries(entries, base="", counter=counter)
        assert counter.steps == steps

    def test_reading_many_brackets_takes_the_same_time_whatever_they_list(self):
        """The two sources have the same length and as many sets; each time is the best of three, and the margin is wide."""
        sources = [_source_of_brackets(shift=shift) for shift in (30, 61)]
        assert len(sources[0]) == len(sources[1])
        times = [[_reading_time(source) for source in sources] for _ in range(3)]
        reference, other = map(min, zip(*times, strict=True))
        assert other < 4 * reference

    def test_a_long_pattern_refuses_a_short_path_in_the_steps_a_short_one_takes(self):
        short = _steps_of("*" + "a" * 6_250, SHORT_PATHS, line=None)
        assert short == sum(map(len, SHORT_PATHS)) + len(SHORT_PATHS)
        assert _steps_of("*" + "a" * 100_000, SHORT_PATHS, line=None) == short

    def test_a_bracket_of_many_members_costs_what_a_short_one_does(self):
        """Each name holds the bracket's one member only as its last byte, so every byte is tested against it."""
        last_byte = [f"{tree_path[:-1]}xa" for tree_path in SHORT_PATHS]
        assert _steps_of("*[" + "a" * 1_000_000 + "]*", last_byte, line=1) == _steps_of("*[a]*", last_byte, line=1)

    @pytest.mark.parametrize(
        ("pattern", "path", "line"),
        [
            pytest.param("*a", "a", 1, id="stars each followed by a letter the path holds"),
            pytest.param("*ab", "acb", None, id="stars each followed by letters the path never holds together"),
        ],
    )
    def test_many_stars_take_steps_in_proportion_to_the_path(self, pattern: str, path: str, line: int | None):
        """Nothing cheaper than the walk decides these paths, which hold every byte of the pattern in order and end as it does."""
        small, large = (_steps_of(pattern * count, [f"dir/{path * count}{pattern[1:]}"], line=line) for count in (64, 64 * GROWTH))
        assert small < large <= LINEAR_GROWTH * small

    @pytest.mark.parametrize(
        ("ending", "name", "line"),
        [
            pytest.param("b", "b", 1, id="a last name the path ends with"),
            pytest.param("b", "c", None, id="a last name the path does not end with"),
            pytest.param("b*", "bc", 1, id="a last name the walk finds"),
            pytest.param("b*", "ab", None, id="a last name the walk never finds"),
        ],
    )
    def test_repeated_double_stars_take_the_steps_of_one(self, ending: str, name: str, line: int | None):
        """As many `**/` as the path has directories cost what a single one does, in proportion to the path."""
        small, large = (_steps_of("**/" * count + ending, ["a/" * count + name], line=line) for count in (18, 18 * GROWTH))
        assert small == _steps_of("**/" + ending, ["a/" * 18 + name], line=line)
        assert small < large <= LINEAR_GROWTH * small

    @pytest.mark.parametrize(
        ("letter", "last", "line"),
        [
            pytest.param("a", "b", 1, id="letters the path ends with"),
            pytest.param("a", "c", None, id="letters the path does not end with"),
            pytest.param("?", "b", 1, id="question marks"),
        ],
    )
    def test_a_long_fixed_tail_takes_steps_in_proportion_to_the_path(self, letter: str, last: str, line: int | None):
        small, large = (_steps_of("*" + letter * count + "b", ["a" * 2 * count + last], line=line) for count in (1_000, 1_000 * GROWTH))
        assert small <= large <= LINEAR_GROWTH * small

    @pytest.mark.parametrize(
        ("pattern", "text"),
        [
            pytest.param(b"*" + b"?" * 250 + b"b*", b"a" * 1_000 + b"b" + b"a" * 100, id="a long stretch of question marks between two runs"),
            pytest.param(b"**/" + b"*/" * 200 + b"x*y*", b"a/" * 500 + b"xzy/b", id="many segments after a double star"),
        ],
    )
    def test_no_question_takes_more_than_the_product_of_the_two_lengths(self, pattern: bytes, text: bytes):
        counter = StepCounter()
        wildmatch(pattern, text, pathname=True, counter=counter)
        assert len(pattern) + len(text) < counter.steps <= len(pattern) * len(text)

    def test_a_counter_stops_one_long_match_on_its_way(self):
        """The walk stops within the steps of one byte of the path, far from the steps the whole match takes."""
        question_marks = 250
        pattern_list = PatternList.make_from_entries(["*" + "?" * question_marks + "b*"], base="")
        tree_path = "a" * 10_000 + "b" + "a" * 100
        whole = StepCounter()
        assert pattern_list.last_match(tree_path, is_dir=False, counter=whole) is not None
        limit = 100_000
        assert whole.steps > 20 * limit
        counter = StepCounter(limit=limit)
        with pytest.raises(MatchStepLimitError) as stopped:
            pattern_list.last_match(tree_path, is_dir=False, counter=counter)
        assert stopped.value.limit == limit
        assert limit < stopped.value.reached <= limit + question_marks + 3

    def test_patterns_that_match_nothing_are_counted(self):
        pattern_list = PatternList.make_from_entries([f"z{index_pattern}" for index_pattern in range(1_000)], base="")
        counter = StepCounter(limit=2_000)
        assert pattern_list.last_match("a", is_dir=False, counter=counter) is None
        assert counter.steps == 1_001
        with pytest.raises(MatchStepLimitError):
            pattern_list.last_match("a", is_dir=False, counter=counter)

    def test_a_listing_stops_during_one_long_match(self, tmp_path: Path, mocker: MockerFixture):
        """One pattern asked about one file passes the limit before the match ends, and no file is hashed."""
        (tmp_path / ".gitignore").write_text("*" + "?" * 100 + "b*\n", encoding="utf-8")
        (tmp_path / ("a" * 230 + "b" + "a" * 20)).write_text("a", encoding="utf-8")
        (tmp_path / "z.txt").write_text("z", encoding="utf-8")
        assert list_method_tree(tmp_path, limits=TreeLimits(max_match_steps=GENEROUS_LIMIT)).tree_paths == ["z.txt"]
        hash_spy = mocker.spy(lister, "hash_file")
        with pytest.raises(TreeLimitError) as stopped:
            list_method_tree(tmp_path, limits=TreeLimits(max_match_steps=5_000))
        assert stopped.value.kind == TreeLimitKind.MATCH_STEPS
        assert stopped.value.limit == 5_000
        assert 5_000 < stopped.value.reached <= 5_000 + 103
        assert stopped.value.root == tmp_path.resolve()
        assert "steps spent matching exclusion patterns" in stopped.value.message
        hash_spy.assert_not_called()

    @pytest.mark.parametrize("depth", [19, 200])
    def test_a_deep_tree_under_repeated_double_stars_takes_few_steps(self, tmp_path: Path, depth: int):
        """Every directory on the way down is asked about, so the steps grow with the square of the depth and no faster."""
        (tmp_path / ".gitignore").write_text("**/" * depth + "b\n", encoding="utf-8")
        deepest = tmp_path.joinpath(*["a"] * depth)
        deepest.mkdir(parents=True)
        (deepest / "main.mthds").write_text("a", encoding="utf-8")
        (deepest / "b").write_text("b", encoding="utf-8")
        tree = list_method_tree(tmp_path, limits=TreeLimits(max_match_steps=20 * depth * depth))
        assert tree.tree_paths == ["a/" * depth + "main.mthds"]
        assert list(tree.excluded_files) == [".gitignore", "a/" * depth + "b"]

    def test_a_listing_stops_across_many_entries(self, tmp_path: Path):
        """The steps of every entry add up, directories included, across every pattern source of the tree."""
        (tmp_path / "METHODS.toml").write_text(f'{MANIFEST_TEXT}exclude = ["*.psd"]\n', encoding="utf-8")
        for index_directory in range(20):
            directory = tmp_path / f"directory{index_directory}"
            directory.mkdir()
            (directory / ".gitignore").write_text("*.log\n", encoding="utf-8")
            for index_child in range(10):
                (directory / f"child{index_child}").mkdir()
        assert list_method_tree(tmp_path, limits=TreeLimits(max_files=1, max_match_steps=20_000)).tree_paths == ["METHODS.toml"]
        with pytest.raises(TreeLimitError) as stopped:
            list_method_tree(tmp_path, limits=TreeLimits(max_files=1, max_match_steps=3_000))
        assert stopped.value.kind == TreeLimitKind.MATCH_STEPS
        assert 3_000 < stopped.value.reached < 3_100

    def test_the_limit_is_the_last_number_of_steps_allowed(self, tmp_path: Path):
        """The three bytes of the pattern file, the five of the path and the one pattern looked at make nine steps."""
        (tmp_path / ".gitignore").write_text("zz\n", encoding="utf-8")
        (tmp_path / "a.txt").write_text("a", encoding="utf-8")
        assert list_method_tree(tmp_path, limits=TreeLimits(max_match_steps=9)).tree_paths == ["a.txt"]
        with pytest.raises(TreeLimitError) as stopped:
            list_method_tree(tmp_path, limits=TreeLimits(max_match_steps=8))
        assert stopped.value.reached == 9

    @pytest.mark.parametrize("name", [".gitignore", "METHODS.toml"])
    def test_a_pattern_source_longer_than_the_limit_is_not_read(self, tmp_path: Path, mocker: MockerFixture, name: str):
        (tmp_path / "main.mthds").write_text('domain = "letters"\n', encoding="utf-8")
        (tmp_path / name).write_text("#" * 2_000, encoding="utf-8")
        open_spy = mocker.spy(Path, "open")
        with pytest.raises(TreeLimitError) as stopped:
            list_method_tree(tmp_path, limits=TreeLimits(max_match_steps=1_000))
        assert stopped.value.kind == TreeLimitKind.MATCH_STEPS
        assert stopped.value.reached == 2_000
        open_spy.assert_not_called()

    @pytest.mark.parametrize("name", [".gitignore", "METHODS.toml"])
    def test_a_pattern_source_that_grows_once_sized_is_counted_as_read(self, tmp_path: Path, mocker: MockerFixture, name: str):
        """The limit holds for the bytes read, not for the size the file had just before."""
        (tmp_path / "main.mthds").write_text('domain = "letters"\n', encoding="utf-8")
        source = tmp_path / name
        source.touch()
        open_file = Path.open

        def open_once_grown(location: Path, mode: str) -> IO[Any]:
            if location.name == name:
                os.truncate(location, 0)
                with open_file(location, "ab") as stream:
                    stream.write(b"#" * 2_000)
            return open_file(location, mode)

        mocker.patch.object(Path, "open", open_once_grown)
        with pytest.raises(TreeLimitError) as stopped:
            list_method_tree(tmp_path, limits=TreeLimits(max_match_steps=1_000))
        assert stopped.value.kind == TreeLimitKind.MATCH_STEPS
        assert stopped.value.reached == 2_000

    def test_a_large_ordinary_tree_takes_few_steps(self, tmp_path: Path):
        lines = [
            *[f"*.ext{index_line}" for index_line in range(70)],
            *[f"build_{index_line}/" for index_line in range(70)],
            *[f"/out{index_line}/**/*.tmp" for index_line in range(30)],
            *[f"**/cache{index_line}/*.bin" for index_line in range(30)],
        ]
        (tmp_path / ".gitignore").write_text("\n".join(lines), encoding="utf-8")
        for index_directory in range(40):
            directory = tmp_path / f"area{index_directory % 4}" / f"topic_{index_directory}"
            directory.mkdir(parents=True)
            for index_file in range(50):
                (directory / f"invoice_letter_{index_file}.mthds").touch()
        tree = list_method_tree(tmp_path, limits=TreeLimits(max_match_steps=ORDINARY_LIMIT))
        assert len(tree.files) == 2_000
