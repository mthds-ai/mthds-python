import os

import pytest

from mthds.method_tree.gitignore import GitPattern, PatternList, check_exclude_patterns, wildmatch


class TestMethodTreeGitignore:
    @pytest.mark.parametrize(
        ("gitignore", "tree_path", "is_dir", "is_excluded"),
        [
            pytest.param(b"*.log\n", "logs/run.log", False, True, id="a pattern without a slash matches a name at any depth"),
            pytest.param(b"/build\n", "src/build", True, False, id="a leading slash anchors the pattern to its file's directory"),
            pytest.param(b"build/\n", "build", False, False, id="a trailing slash matches a directory only"),
            pytest.param(b"build/\n", "build", True, True, id="a trailing slash matches the directory"),
            pytest.param(b"a/**/c\n", "a/x/y/c", False, True, id="a double star crosses directories"),
            pytest.param(b"a/*/c\n", "a/x/y/c", False, False, id="a single star does not cross a slash"),
            pytest.param(b"a/foo**/x\n", "a/fooz/y/x", False, True, id="git's literal-prefix shortcut lets a double star after it cross a slash"),
            pytest.param(b"caf?.txt\n", "caf\u00e9.txt", False, False, id="a question mark matches one byte, not one character"),
            pytest.param(b"caf??.txt\n", "caf\u00e9.txt", False, True, id="two question marks match the two bytes of a composed letter"),
            pytest.param(b"*.PY\n", "a.py", False, False, id="letter case is matched exactly"),
            pytest.param(b"secret.txt \n", "secret.txt", False, True, id="a trailing space is trimmed"),
            pytest.param(b"secret.txt\\ \n", "secret.txt ", False, True, id="an escaped trailing space is kept"),
            pytest.param(b"notes.txt\r\n", "notes.txt", False, True, id="a carriage return before the line feed is dropped"),
            pytest.param(b"\xef\xbb\xbfnotes.txt\n", "notes.txt", False, True, id="a leading byte order mark is skipped"),
            pytest.param(b"#notes.txt\n", "#notes.txt", False, False, id="a line starting with a hash is a comment"),
            pytest.param(b"\\#notes.txt\n", "#notes.txt", False, True, id="an escaped hash starts a pattern"),
            pytest.param("cafe\u0301.txt\n".encode(), "caf\u00e9.txt", False, True, id="a decomposed pattern is normalized to NFC"),
            pytest.param(b"**/**/**/c\n", "c", False, True, id="repeated double stars may all match no directory"),
            pytest.param(b"**/**/**/c\n", "a/b/c", False, True, id="repeated double stars cross directories"),
            pytest.param(b"a/**/**/c\n", "a/c", False, True, id="repeated double stars after a prefix may match no directory"),
            pytest.param(b"a/**/x/**/c\n", "a/y/c", False, False, id="a literal between double stars must still be matched"),
            pytest.param(b"a/**/x/**/c\n", "a/y/x/z/c", False, True, id="a literal between double stars is found at any depth"),
        ],
    )
    def test_pattern_matches_as_git_does(self, gitignore: bytes, tree_path: str, is_dir: bool, is_excluded: bool):
        """The matcher answers as `git check-ignore` does with core.ignoreCase off."""
        pattern_list = PatternList.make_from_bytes(gitignore, base="")
        matched = pattern_list.last_match(tree_path, is_dir=is_dir)
        assert (matched is not None and not matched.negative) is is_excluded

    def test_negation_later_in_a_file_wins(self):
        pattern_list = PatternList.make_from_bytes(b"*.txt\n!keep.txt\n", base="")
        kept = pattern_list.last_match("keep.txt", is_dir=False)
        assert kept is not None
        assert kept.negative
        dropped = pattern_list.last_match("drop.txt", is_dir=False)
        assert dropped is not None
        assert not dropped.negative

    def test_patterns_apply_relative_to_their_file(self):
        pattern_list = PatternList.make_from_bytes(b"/draft.txt\n", base="docs")
        assert pattern_list.last_match("docs/draft.txt", is_dir=False) is not None
        assert pattern_list.last_match("docs/sub/draft.txt", is_dir=False) is None

    def test_bytes_that_are_not_utf8_are_refused(self):
        with pytest.raises(UnicodeDecodeError):
            PatternList.make_from_bytes(b"caf\xe9.txt\n", base="")

    @pytest.mark.parametrize(
        ("pattern", "text", "pathname", "is_match"),
        [
            pytest.param(b"*", b"a/b", True, False, id="a star stops at a slash"),
            pytest.param(b"*", b"a/b", False, True, id="a star crosses a slash when it is an ordinary byte"),
            pytest.param(b"a/**/b", b"a/b", True, True, id="a double star matches no directory"),
            pytest.param(b"a/**/b", b"a/b", False, False, id="a double star is a star when a slash is an ordinary byte"),
            pytest.param(b"[a-c]x", b"bx", True, True, id="a range"),
            pytest.param(b"?", b"/", True, False, id="a question mark does not match a slash"),
            pytest.param(b"?", b"/", False, True, id="a question mark matches a slash when it is an ordinary byte"),
            pytest.param(b"[!a]", b"/", True, False, id="a negated set does not match a slash"),
            pytest.param(b"[!a]", b"/", False, True, id="a negated set matches a slash when it is an ordinary byte"),
            pytest.param(b"*a*a*", b"aaaa", False, True, id="stars that can each take the same bytes"),
            pytest.param(b"a*b*c", b"aXbYc", True, True, id="stars that each take a byte"),
            pytest.param(b"a*b*c", b"abbbc", True, True, id="a star that takes what the next literal names"),
            pytest.param(b"a*b*c", b"a/b/c", True, False, id="stars that would have to cross slashes"),
            pytest.param(b"", b"", True, True, id="nothing matches nothing"),
            pytest.param(b"*", b"", True, True, id="a star matches nothing"),
        ],
    )
    def test_wildmatch_reads_a_slash_as_it_is_told(self, pattern: bytes, text: bytes, pathname: bool, is_match: bool):
        assert wildmatch(pattern, text, pathname=pathname) is is_match

    def test_no_path_outside_the_base_is_judged(self):
        pattern_list = PatternList.make_from_entries(["*"], base="src")
        assert pattern_list.last_match("src/a", is_dir=False) == GitPattern(negative=False, line=1)
        for tree_path in ["lib/a", "srcx/a", "src", "src/"]:
            assert pattern_list.last_match(tree_path, is_dir=False) is None

    @pytest.mark.parametrize(
        ("entries", "tree_path", "expected"),
        [
            pytest.param(["a", "!a", "a"], "a", GitPattern(negative=False, line=3), id="a line repeated after its negation"),
            pytest.param(["a", "a", "!a"], "a", GitPattern(negative=True, line=3), id="a negation after a line repeated"),
            pytest.param(["/a", "a"], "x/a", GitPattern(negative=False, line=2), id="the same name anchored and not"),
        ],
    )
    def test_the_later_of_two_equal_lines_decides(self, entries: list[str], tree_path: str, expected: GitPattern):
        assert PatternList.make_from_entries(entries, base="").last_match(tree_path, is_dir=False) == expected

    def test_a_name_that_is_not_utf8_is_matched_byte_for_byte(self):
        """A file name the file system holds in no valid UTF-8 reaches the matcher with its bytes as lone surrogates."""
        name = os.fsdecode(b"caf\xe9.txt")
        assert PatternList.make_from_entries(["caf?.txt"], base="").last_match(name, is_dir=False) is not None
        assert PatternList.make_from_entries(["caf??.txt"], base="").last_match(name, is_dir=False) is None

    def test_an_entry_holding_a_line_break_is_named(self):
        check_exclude_patterns(["a", "b"])
        with pytest.raises(ValueError, match="holds a line break") as refused:
            PatternList.make_from_entries(["a", "b\nc", "d\re"], base="")
        assert str(refused.value) == "The exclude pattern 'b\\nc' at index 1 holds a line break; each entry is one pattern of one line."
        with pytest.raises(ValueError, match="at index 0"):
            check_exclude_patterns(["a\rb"])

    def test_a_long_pattern_matches(self):
        """A pattern of many segments matches through `wildmatch` and through a pattern list."""
        many_double_stars = b"**/" * 2000
        assert wildmatch(many_double_stars + b"b", b"a/b", pathname=True)
        assert not wildmatch(many_double_stars + b"b", b"a/c", pathname=True)
        pattern_list = PatternList.make_from_bytes(many_double_stars + b"b\n", base="")
        assert pattern_list.last_match("a/b", is_dir=False) is not None
