r"""The exclusion patterns of a method tree, with git's pattern semantics.

Reads a `.gitignore` file, or the manifest's `[package] exclude` entries, into a list of patterns,
and says which pattern of the list decides one path.

This is a Python port of the clean-room matcher of the `mthds` JavaScript package, which was
written from git's user documentation, the manual pages gitignore(5) and git-check-ignore(1), and
from the answers measured on the installed `git` program.

A pattern is compiled into steps over UTF-8 bytes: a byte that must appear, a reference to a set
of bytes, one of two kinds of run, or a fork that reads nothing. A set is one integer holding a bit
for each byte value, so a byte is tested against it in constant time whatever the pattern lists. A
list keeps the steps of all its patterns in one array and a few small numbers per pattern in
others, so what it holds is proportional to its source's length.

A pattern is tried on a path only once cheap checks have let the path through: it holds as many
bytes as the pattern must read, a byte of the narrowest span a name pattern needs one of, and as
many slashes as a pattern with no `**` reads. The steps after the pattern's last run, its fixed
tail, are then compared with the path's last bytes; the bytes the rest of the pattern names must
appear in the rest of the path in their order; and only then is the rest walked over it, once,
against the sorted positions still alive, a position that a later run of the same segment reaches
as well being dropped.

What a question costs: time in proportion to the pattern's length plus the path's length times the
number of positions alive at once. For each segment of the pattern that the path may be in at once,
which is one unless a `**` came before, that number is at most three more than the longest stretch
of steps that each read one byte between two runs, the fixed tail left out. So it stays a few, and
a question costs about the path's length plus the pattern's, except in two shapes: a run followed
by a long stretch of such steps and then by a further run (`*` + 250 `?` + `b*` against a path of
`a`), and a `**` followed by many segments (`**/` + `*/` repeated, against a deep path). There a
question costs up to the path's length times the pattern's, and never more.

A `StepCounter` counts that work in steps and stops it at a limit. One step is one byte of a
pattern source read, one byte of a path asked about, one pattern looked at, one step of a pattern
or byte of a path compared, or one live position examined during the walk. The walk's steps are
counted before they are taken, byte by byte, so a limit stops one long match on its way.
"""

from __future__ import annotations

import sys
from array import array
from codecs import BOM_UTF8
from typing import TYPE_CHECKING, NamedTuple

from mthds.method_tree.exceptions import MatchStepLimitError
from mthds.method_tree.tree_path import nfc

if TYPE_CHECKING:
    from collections.abc import Sequence

ASTERISK = ord("*")
BACKSLASH = ord("\\")
CARET = ord("^")
CLOSING_BRACKET = ord("]")
COLON = ord(":")
DASH = ord("-")
EXCLAMATION_MARK = ord("!")
OPENING_BRACKET = ord("[")
QUESTION_MARK = ord("?")
SLASH = ord("/")
GLOB_CHARACTERS = frozenset({ASTERISK, QUESTION_MARK, OPENING_BRACKET, BACKSLASH})

# The kinds of step. A step from 0 to 255 reads that byte, and one from `FIRST_SET` up reads a byte
# of the set it numbers.
FIRST_SET = 256
# The end of a program; also what a glob answers past its last byte.
END = -1
# A step that reads nothing, written before the `SPAN` of a `**` followed by a `/`: go on to that
# span, or skip both it and the `/` after it.
FORK = -2
# A step that reads any run of bytes, slashes included.
SPAN = -3
# A step at or below `FIRST_STAR` reads any run of bytes holding no `/`. It is written
# `FIRST_STAR - 1 - slash`, where `slash` is the index of the last `/` step before it in its
# program, or -1 for none.
FIRST_STAR = -4

# The steps kept before a list's first program, so that looking back from it finds no fork.
PADDING = (END, END, END)

EVERY_BYTE = (1 << 256) - 1


def _byte_range(low: int, high: int) -> int:
    """The set of the bytes from `low` to `high`, a bit for each."""
    return ((2 << (high - low)) - 1) << low


def _character_class(ranges: str) -> int:
    """The set of an ASCII character class, given as pairs of first and last character."""
    byte_set = 0
    for first, last in zip(ranges[::2], ranges[1::2], strict=True):
        byte_set |= _byte_range(ord(first), ord(last))
    return byte_set


CHARACTER_CLASSES: dict[bytes, int] = {
    b"alnum": _character_class("09AZaz"),
    b"alpha": _character_class("AZaz"),
    b"blank": _character_class("\t\t  "),
    b"cntrl": _character_class("\0\x1f\x7f\x7f"),
    b"digit": _character_class("09"),
    b"graph": _character_class("!~"),
    b"lower": _character_class("az"),
    b"print": _character_class(" ~"),
    b"punct": _character_class("!/:@[`{~"),
    b"space": _character_class("\t\n\r\r  "),
    b"upper": _character_class("AZ"),
    b"xdigit": _character_class("09AFaf"),
}


class StepCounter:
    """Counts the steps the matcher takes, and stops it once they pass a limit.

    One counter may be shared by every pattern list of a listing. It belongs to one thread.

    Attributes:
        limit: The number of steps allowed, or None for any number.
        steps: The steps counted so far.
    """

    def __init__(self, *, limit: int | None = None) -> None:
        self.limit = limit
        self.steps = 0

    @property
    def remaining(self) -> int:
        """How many steps may still be counted before the limit is passed."""
        return sys.maxsize if self.limit is None else self.limit - self.steps

    def add(self, steps: int) -> None:
        """Count some steps.

        Raises:
            MatchStepLimitError: When the steps counted pass the limit.
        """
        self.steps += steps
        self.check(0)

    def check(self, steps: int) -> None:
        """Check that some steps may still be counted, without counting them, as before reading a source of a known size.

        Raises:
            MatchStepLimitError: When counting them would pass the limit.
        """
        reached = self.steps + steps
        if self.limit is not None and reached > self.limit:
            msg = f"Stopped matching patterns after reaching {reached} steps, past the limit of {self.limit}."
            raise MatchStepLimitError(msg, limit=self.limit, reached=reached)


class _Compiled(NamedTuple):
    """What `_Programs.compile` answers about the steps it wrote.

    `need` counts the bytes a match must read. `low` and `high` bound the narrowest span of byte
    values the text must hold one of. `slashes` counts the `/` steps, which are the text's slashes
    one for one when no `SPAN` is written, and is -1 when one is.
    """

    need: int
    low: int
    high: int
    slashes: int


class _Programs:
    """The steps of compiled globs, one after another, each followed by an `END`, and the sets they refer to."""

    def __init__(self, *, pathname: bool) -> None:
        self.pathname = pathname
        self.steps = array("i", PADDING)
        # In pathname mode no set reads a `/`, so none holds it.
        self.readable = EVERY_BYTE & ~(1 << SLASH) if pathname else EVERY_BYTE
        self.sets: list[int] = [self.readable]
        # Each set's number, keyed by the set's 32 bytes rather than by the integer, so that finding
        # one takes the same time whatever the sets hold.
        self._set_numbers: dict[bytes, int] = {self.readable.to_bytes(32, "little"): 0}

    def compile(self, glob: bytes, *, is_head_literal: bool) -> _Compiled | None:
        """Compile a glob and write its steps, or answer None and write nothing for one that can match nothing.

        Such a glob ends in a lone backslash, holds a bracket expression that never closes or
        reads no byte, or names an unknown character class.

        Args:
            glob: The pattern's bytes.
            is_head_literal: Where a run of asterisks counts as starting the pattern: at the
                glob's start when False, and when True where the literal text that opens the glob
                ends, at its first `*`, `?`, `[` or backslash.
        """
        origin = len(self.steps)
        compiled = self._write(glob, is_head_literal=is_head_literal)
        if compiled is None:
            del self.steps[origin:]
        else:
            self.steps.append(END)
        return compiled

    def _write(self, glob: bytes, *, is_head_literal: bool) -> _Compiled | None:
        steps = self.steps
        origin = len(steps)
        # Two bytes past the glob's end may be asked for, and are `END`.
        source = [*glob, END, END, END]
        length = len(glob)
        segment_start = -1 if is_head_literal else 0
        need = 0
        last_slash = -1
        slashes = 0
        holds_span = False
        low = 0
        high = 255
        # The first `]` at or after some position already passed, or -1 for none: searched again
        # only once reading has gone past it.
        close = 0
        index = 0
        while index < length:
            byte = source[index]
            if segment_start < 0 and byte in GLOB_CHARACTERS:
                segment_start = index
            if byte == ASTERISK:
                start = index
                while source[index] == ASTERISK:
                    index += 1
                after = source[index]
                is_whole_segment = (
                    self.pathname
                    and index - start > 1
                    and (start == segment_start or source[start - 1] == SLASH)
                    and (after in {END, SLASH} or (after == BACKSLASH and source[index + 1] == SLASH))
                )
                if is_whole_segment and after == SLASH:
                    # `**/` right after `**/` adds nothing to what the first one matches, so it is
                    # dropped together with its `/`.
                    if steps[-3] == FORK:
                        index += 1
                        continue
                    # The fork may skip the `/` that follows, so that `/` is not needed.
                    steps.append(FORK)
                    need -= 1
                if is_whole_segment or not self.pathname:
                    holds_span = True
                    steps.append(SPAN)
                else:
                    steps.append(FIRST_STAR - 1 - last_slash)
                continue
            index += 1
            need += 1
            # The span of byte values this step reads.
            first = byte
            last = byte
            step = byte
            if byte == BACKSLASH:
                if index == length:
                    return None
                step = first = last = source[index]
                index += 1
            elif byte in {QUESTION_MARK, OPENING_BRACKET}:
                byte_set = self.readable
                if byte == OPENING_BRACKET:
                    bracket = _read_bracket(glob, source=source, index=index, close=close)
                    if bracket is None:
                        return None
                    byte_set &= bracket.byte_set
                    index = bracket.after
                    close = bracket.close
                if not byte_set:
                    return None
                step = FIRST_SET + self._number_of(byte_set)
                first = (byte_set & -byte_set).bit_length() - 1
                last = byte_set.bit_length() - 1
            if step == SLASH:
                last_slash = len(steps) - origin
                slashes += 1
            # The narrowest span, among the steps no fork lets a match skip.
            if last - first < high - low and steps[-2] != FORK:
                low = first
                high = last
            steps.append(step)
        return _Compiled(need=need, low=low, high=high, slashes=-1 if holds_span else slashes)

    def _number_of(self, byte_set: int) -> int:
        """The number of a set, kept once however many patterns hold it."""
        number = self._set_numbers.setdefault(byte_set.to_bytes(32, "little"), len(self.sets))
        if number == len(self.sets):
            self.sets.append(byte_set)
        return number


class _Bracket(NamedTuple):
    """A bracket expression read: the bytes it holds, the index right after it, and the last `]` searched for."""

    byte_set: int
    after: int
    close: int


def _read_bracket(glob: bytes, *, source: list[int], index: int, close: int) -> _Bracket | None:
    """Read the bracket expression whose `[` lies right before `index`, or answer None when it never closes or names an unknown class.

    Args:
        glob: The pattern's bytes.
        source: The same bytes, followed by `END`.
        index: Where the expression's members start.
        close: The first `]` at or after some position already passed, or -1 for none.
    """
    byte_set = 0
    is_negated = source[index] in {EXCLAMATION_MARK, CARET}
    if is_negated:
        index += 1
    is_first = True
    while True:
        low = source[index]
        index += 1
        if low == END:
            return None
        if low == CLOSING_BRACKET and not is_first:
            break
        is_first = False
        # `[:` names a class when the first `]` after it follows a second `:`; otherwise the `[`
        # is an ordinary member.
        if low == OPENING_BRACKET and source[index] == COLON:
            if 0 <= close <= index:
                close = glob.find(CLOSING_BRACKET, index + 1)
            if close > index + 1 and source[close - 1] == COLON:
                named = CHARACTER_CLASSES.get(glob[index + 1 : close - 1])
                if named is None:
                    return None
                byte_set |= named
                index = close + 1
                continue
        if low == BACKSLASH:
            low = source[index]
            index += 1
            if low == END:
                return None
        high = low
        if source[index] == DASH and source[index + 1] != CLOSING_BRACKET:
            high = source[index + 1]
            index += 2
            if high == BACKSLASH:
                high = source[index]
                index += 1
            if high == END:
                return None
        # A range written backwards still holds its first byte.
        byte_set |= _byte_range(low, max(low, high))
    if is_negated:
        byte_set = EVERY_BYTE & ~byte_set
    return _Bracket(byte_set=byte_set, after=index, close=close)


def _reach(steps: array[int], *, live: list[int], position: int) -> None:
    """Add to the increasing `live` positions one more, and every position it reaches without reading a byte.

    A run reads whatever a position before it would read on its way there, unless that way holds a
    `/` step and the run reads no `/`, so as a run is added every position after the last `/` step
    before it is dropped, and as a `SPAN` or `FORK` is added, every position. What is left is, for
    each segment the text may be in, at most one position before its first run, a fork, the last run
    alive and the steps after that run up to the next one. Two of the positions a walk adds from
    never reach the same one: the first would have been dropped.
    """
    last = position
    while position <= last:
        step = steps[position]
        if step < END:
            last_slash = FIRST_STAR - 1 - step
            while live and live[-1] > last_slash:
                live.pop()
            last = max(last, position + (3 if step == FORK else 1))
        live.append(position)
        position += 1


def _run(programs: _Programs, *, start: int, end: int, text: bytes, counter: StepCounter) -> bool:
    """Whether the compiled steps from `start` to `end` match the whole of a text, which holds as many bytes as they need."""
    steps = programs.steps
    sets = programs.sets
    # The fixed tail, the steps after the last one that reads other than one byte, or after the `/`
    # a fork may skip, can only read the text's last bytes, one each: they are compared with those,
    # from the end, and the steps before them must match the rest of the text. The step before a
    # program is always an `END`, so the tail stops there at the latest.
    size = len(text)
    is_tail_matched = True
    while is_tail_matched and steps[end - 1] >= 0 and steps[end - 3] != FORK:
        end -= 1
        size -= 1
        step = steps[end]
        is_tail_matched = step == text[size] if step < FIRST_SET else bool(sets[step - FIRST_SET] >> text[size] & 1)
    # No more steps than the path's bytes, which are counted before any pattern is tried.
    counter.add(len(text) - size)
    if not is_tail_matched:
        return False
    length = end - start
    if not length:
        return not size
    # Every step that must read a byte reads one of its own, in order, so the bytes those steps fix
    # must appear in the rest of the text in that order; the `/` two steps after a fork may be
    # skipped, so it is not asked for.
    counter.add(length + size)
    passed = 0
    for index in range(start, end):
        step = steps[index]
        if step < 0 or steps[index - 2] == FORK:
            continue
        passed = passed + 1 if step >= FIRST_SET else text.find(step, passed, size) + 1
        if not passed or passed > size:
            return False
    # The rest is walked: the positions alive before and after each byte are kept in increasing
    # order, each at most once, and the `END` after the last step is the end position.
    program = steps[start:end]
    program.append(END)
    live: list[int] = []
    _reach(program, live=live, position=0)
    examined = 0
    remaining = counter.remaining
    for index in range(size):
        examined += len(live)
        if examined > remaining:
            break
        byte = text[index]
        following: list[int] = []
        for position in live:
            step = program[position]
            if step == SPAN or (step <= FIRST_STAR and byte != SLASH):
                _reach(program, live=following, position=position)
            elif step >= 0 and (step == byte if step < FIRST_SET else sets[step - FIRST_SET] >> byte & 1):
                _reach(program, live=following, position=position + 1)
        live = following
        if not live:
            break
    counter.add(examined)
    return bool(live) and live[-1] == length


def wildmatch(pattern: bytes, text: bytes, *, pathname: bool, counter: StepCounter | None = None) -> bool:
    """Whether a glob pattern matches a whole text, with the glob syntax of a `.gitignore` pattern.

    The pattern is matched as written, with no anchoring, no directory rule and no negation.

    Args:
        pattern: The glob.
        text: The text it must match from end to end.
        pathname: When True, `*`, `?` and a bracket expression never match a `/`, and a run of
            asterisks filling a whole segment matches across slashes, together with the slash
            after it when that slash is not escaped. When False, `/` is an ordinary byte and every
            run of asterisks means `*`.
        counter: What counts the steps taken, and may stop them.

    Raises:
        MatchStepLimitError: When the steps counted pass the counter's limit.
    """
    active_counter = counter or StepCounter()
    active_counter.add(len(pattern) + len(text))
    programs = _Programs(pathname=pathname)
    compiled = programs.compile(pattern, is_head_literal=False)
    if compiled is None or len(text) < compiled.need:
        return False
    return _run(programs, start=len(PADDING), end=len(programs.steps) - 1, text=text, counter=active_counter)


def check_exclude_patterns(patterns: Sequence[str]) -> None:
    """Check that a manifest's `[package] exclude` list can be read as patterns, each entry being one of one line.

    Raises:
        ValueError: When an entry holds a line feed or a carriage return, naming the first one.
    """
    for index, pattern in enumerate(patterns):
        if "\n" in pattern or "\r" in pattern:
            msg = f"The exclude pattern {pattern!r} at index {index} holds a line break; each entry is one pattern of one line."
            raise ValueError(msg)


class GitPattern(NamedTuple):
    """One pattern of a pattern list, as `PatternList.last_match` hands it back.

    Attributes:
        negative: Whether the line started with `!`, so that a match re-includes.
        line: The pattern's line in its file, or its entry's index plus one.
    """

    negative: bool
    line: int


class PatternList:
    """The patterns of one source, in their order: one `.gitignore` file, or the manifest's `[package] exclude` entries.

    They are relative to the directory `base`, `""` for the tree's root. Built by the two
    factories, a list never changes after, so several threads may ask it questions at once.
    """

    def __init__(self, *, base: str) -> None:
        self.base = base
        self._programs = _Programs(pathname=True)
        # One number per pattern in each array, the last pattern of the source first, and none for
        # a pattern equal to a later one: where its steps start, how many bytes a match must read,
        # the first and last byte of the span it needs one of, how many slashes a path must hold
        # for it or -1 for any number, whether it matches directories only, whether it is matched
        # against the whole relative path, whether it is negative, and its line.
        self._starts = array("i")
        self._needs = array("i")
        self._lows = array("B")
        self._highs = array("B")
        self._slashes = array("i")
        self._dir_only = array("b")
        self._anchored = array("b")
        self._negative = array("b")
        self._lines = array("i")

    @classmethod
    def make_from_bytes(cls, data: bytes, *, base: str, counter: StepCounter | None = None) -> PatternList:
        """The patterns of a `.gitignore` file, read from its bytes once one leading byte order mark is set aside.

        Raises:
            UnicodeDecodeError: When the bytes are not UTF-8.
            MatchStepLimitError: When the steps counted, one for each byte, pass the counter's limit.
        """
        if counter is not None:
            counter.add(len(data))
        lines = data.removeprefix(BOM_UTF8).decode("utf-8").split("\n")
        return cls._make_from_lines(lines, base=base)

    @classmethod
    def make_from_entries(cls, entries: list[str], *, base: str, counter: StepCounter | None = None) -> PatternList:
        """The patterns of a manifest's `[package] exclude` entries, each read as one line, with no byte order mark set aside.

        Raises:
            ValueError: When an entry holds a line break.
            MatchStepLimitError: When the steps counted, one for each entry and each of its UTF-8 bytes, pass the counter's limit.
        """
        if counter is not None:
            # A lone surrogate, as a file name that is not UTF-8 holds one for a byte, counts as one byte.
            counter.add(len(entries) + sum(len(entry.encode("utf-8", errors="replace")) for entry in entries))
        check_exclude_patterns(entries)
        return cls._make_from_lines(entries, base=base)

    @classmethod
    def _make_from_lines(cls, lines: list[str], *, base: str) -> PatternList:
        pattern_list = cls(base=base)
        # What tells apart the patterns already added: a pattern equal to one of them comes before
        # it in the source, so it is never the last match.
        added: set[tuple[str, bool, bool]] = set()
        for index in range(len(lines) - 1, -1, -1):
            pattern_list._add_line(lines[index], number=index + 1, added=added)
        return pattern_list

    def _add_line(self, line: str, *, number: int, added: set[tuple[str, bool, bool]]) -> None:
        """Read one line of the source and add its pattern, unless it holds none, one that can match nothing, or one already added."""
        # One final carriage return goes first; only then does a NUL end the line, so a carriage
        # return the NUL leaves at the end is an ordinary character.
        text = line.removesuffix("\r").partition("\0")[0]
        # Trailing spaces go, but for the first when an odd run of backslashes comes before them:
        # backslashes pair up from the left of their run, so only then is the last one an escape,
        # and that space is kept.
        kept = text.rstrip(" ")
        backslashes = len(kept) - len(kept.rstrip("\\"))
        text = text[: len(kept) + backslashes % 2]
        if text.startswith("#"):
            return
        is_negative = text.startswith("!")
        if is_negative:
            text = text[1:]
        is_dir_only = text.endswith("/")
        if is_dir_only:
            text = text[:-1]
        if not text:
            return
        is_anchored = "/" in text
        text = nfc(text.removeprefix("/"))
        # Equal patterns match the same paths, so the later one always wins.
        identity = (text, is_dir_only, is_anchored)
        if identity in added:
            return
        added.add(identity)
        start = len(self._programs.steps)
        # A run of asterisks right after the literal text that opens the pattern, up to its first
        # `*`, `?`, `[` or backslash, counts as starting it. That changes nothing except where that
        # text is not empty, does not end with `/` and is followed by `**`: `a/foo**/x` matches
        # `a/fooz/y/x`. Git's versions differ there: 2.43.0 was measured to answer so, and 2.54.0
        # to read such a `**` as a `*`, which stays within one directory.
        compiled = self._programs.compile(text.encode("utf-8", errors="surrogateescape"), is_head_literal=True)
        if compiled is None:
            return
        self._starts.append(start)
        self._needs.append(compiled.need)
        self._lows.append(compiled.low)
        self._highs.append(compiled.high)
        self._slashes.append(compiled.slashes if is_anchored else -1)
        self._dir_only.append(is_dir_only)
        self._anchored.append(is_anchored)
        self._negative.append(is_negative)
        self._lines.append(number)

    def last_match(self, tree_path: str, *, is_dir: bool, counter: StepCounter | None = None) -> GitPattern | None:
        """The last pattern of this list, in source order, that matches a path, or None when none does.

        Only this one path is judged, not its parents.

        Args:
            tree_path: A path from the tree's root; one that does not lie strictly below `base` is matched by no pattern.
            is_dir: Whether the path names a directory.
            counter: What counts the steps taken, and may stop them.

        Raises:
            MatchStepLimitError: When the steps counted pass the counter's limit.
        """
        active_counter = counter or StepCounter()
        prefix = f"{self.base}/" if self.base else ""
        if not tree_path.startswith(prefix):
            return None
        path = tree_path[len(prefix) :].encode("utf-8", errors="surrogateescape")
        active_counter.add(len(path))
        name = path[path.rfind(b"/") + 1 :]
        # Without a `SPAN`, a pattern's `/` steps read the path's slashes one for one, so a path
        # holding another number of them is refused at once.
        slashes = path.count(b"/")
        # A bit for each byte value the name holds: a name pattern needs one from its span.
        held = 0
        for byte in set(name):
            held |= 1 << byte
        looked_at = 0
        fields = zip(self._needs, self._lows, self._highs, self._slashes, self._dir_only, self._anchored, strict=True)
        for index, (need, low, high, pattern_slashes, is_dir_only, is_anchored) in enumerate(fields):
            if is_dir_only and not is_dir:
                continue
            if is_anchored:
                if len(path) < need or (pattern_slashes >= 0 and pattern_slashes != slashes):
                    continue
            elif len(name) < need or not held >> low & ((2 << (high - low)) - 1):
                continue
            # The patterns passed over are counted with the next one tried: they are never more
            # than their source's bytes, which were counted as it was read.
            active_counter.add(index + 1 - looked_at)
            looked_at = index + 1
            start = self._starts[index]
            end = (self._starts[index + 1] if index + 1 < len(self._starts) else len(self._programs.steps)) - 1
            if _run(self._programs, start=start, end=end, text=path if is_anchored else name, counter=active_counter):
                return GitPattern(negative=bool(self._negative[index]), line=self._lines[index])
        active_counter.add(len(self._needs) - looked_at)
        return None
