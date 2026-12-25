"""The shared method-tree conformance corpus, vendored from `conformance`, and the cases it holds."""

import json
from pathlib import Path
from typing import Any, ClassVar

FIXTURES_DIRECTORY = Path(__file__).resolve().parents[2] / "fixtures"


def _load_corpus() -> dict[str, Any]:
    loaded: dict[str, Any] = json.loads((FIXTURES_DIRECTORY / "method_tree_corpus.json").read_bytes())
    return loaded


class MethodTreeCorpus:
    """The vendored corpus file, its sidecar, and its kinds of case keyed by what names each."""

    CORPUS_PATH: ClassVar[Path] = FIXTURES_DIRECTORY / "method_tree_corpus.json"
    SIDECAR_PATH: ClassVar[Path] = FIXTURES_DIRECTORY / "method_tree_corpus.source.json"
    CORPUS_NAME: ClassVar[str] = "mthds-method-tree"
    SUPPORTED_FORMAT: ClassVar[int] = 1
    DOCUMENT: ClassVar[dict[str, Any]] = _load_corpus()
    TREE_CASES: ClassVar[list[dict[str, Any]]] = DOCUMENT["trees"]
    MAP_CASES: ClassVar[list[dict[str, Any]]] = DOCUMENT["maps"]
    PATH_CASES: ClassVar[list[dict[str, Any]]] = DOCUMENT["paths"]


class HostCapability:
    """The capabilities a tree case's `requires` names, which the host's file system may lack."""

    CASE_SENSITIVE_NAMES: ClassVar[str] = "case_sensitive_names"
    NORMALIZATION_SENSITIVE_NAMES: ClassVar[str] = "normalization_sensitive_names"
    SYMBOLIC_LINKS: ClassVar[str] = "symbolic_links"
    NAMED_PIPES: ClassVar[str] = "named_pipes"


class ReferenceTree:
    """A tree known only by its set of tree paths, and the files in it that hold references."""

    TREE_PATHS: ClassVar[frozenset[str]] = frozenset(
        {
            "main.mthds",
            "templates/letter.html",
            "templates/logo.png",
            "templates/partials/header.html",
            "shared/logo.png",
            "assets/100%.txt",
            "assets/caf\u00e9.txt",
            "assets/my logo.png",
        }
    )
    BUNDLE: ClassVar[str] = "main.mthds"
    TEMPLATE: ClassVar[str] = "templates/letter.html"
    PARTIAL: ClassVar[str] = "templates/partials/header.html"
    LONE_BUNDLE: ClassVar[str] = "greet.mthds"


class GitPatternCases:
    """Pattern files whose answers are git's own, and the files each of them is asked about.

    The names meet every arm of the glob matcher: letters on both sides of each ASCII range,
    digits, punctuation, a space, bytes above ASCII, and the bracket and glob characters
    themselves. A `**` the literal text of a pattern ends right before is left out, since git's
    versions differ on it; `test_method_tree_gitignore.py` pins it.
    """

    FILES: ClassVar[list[str]] = [
        "README.md",
        "main.mthds",
        "debug.log",
        "keep.log",
        "a.txt",
        "b.txt",
        "1.txt",
        "ab.txt",
        "a b.txt",
        "a.c",
        "a.h",
        "#hash",
        "!bang",
        "trail ",
        "caf\u00e9.md",
        "]",
        "-",
        "[x",
        "Ax",
        "Fx",
        "gx",
        "{x",
        "_x",
        "~x",
        "^x",
        " x",
        "*star",
        "?q",
        "\u00e9x",
        "build/out.txt",
        "build/keep.txt",
        "build/deep/x.txt",
        "doc/guide.txt",
        "doc/api/ref.txt",
        "doc/api/ref.md",
        "src/build/gen.txt",
        "src/main.py",
        "src/sub/a/b/x.py",
        "foo/bar/baz.txt",
        "foo/a/bar/q.txt",
        "x/foo",
        "x/y/foo",
        "foo/plain",
        "logs/2026/jan.log",
        "sub",
        "dir/sub/file.txt",
        "a/fooz/y/x",
        "a/foo/x",
    ]
    PATTERNS: ClassVar[dict[str, str]] = {
        "a basename glob at any depth": "*.log\n",
        "a negation after a glob": "*.log\n!keep.log\n",
        "an anchored name": "/build\n",
        "a directory-only pattern": "build/\n",
        "a directory-only pattern does not match a file": "sub/\n",
        "a pattern with a middle slash": "doc/*.txt\n",
        "a leading double star": "**/foo\n",
        "a trailing double star": "foo/**\n",
        "a middle double star": "foo/**/q.txt\nsrc/**/x.py\n",
        "a lone double star with a negation": "**\n!*.md\n",
        "a double star inside a name": "a**t\n",
        "a double star after a letter": "d*c**/guide.txt\n",
        "an escaped slash after a double star": "foo/**\\/q.txt\n",
        "a double star that finds nothing": "a**[q]\n",
        "a double star before a star": "foo/**/b*\n",
        "a double star before a star past a kept directory": "**/b*\n!foo/bar\n",
        "a trailing star past a slash": "x/y*\n!x/y\n",
        "a star before a slash": "*/foo\n",
        "a star before a literal past a slash": "a/f*y/x\n",
        "a star before a glob character": "*[0-9].txt\n*?q\n",
        "a star before a question mark past a slash": "a/f*?/x\n",
        "the alnum class": "[[:alnum:]]x\n",
        "the alpha class": "[[:alpha:]]x\n",
        "the blank class": "[[:blank:]]x\n",
        "the cntrl class": "[[:cntrl:]]x\n",
        "the digit class": "[[:digit:]]x\n",
        "the graph class": "[[:graph:]]x\n",
        "the lower class": "[[:lower:]]x\n",
        "the print class": "[[:print:]]x\n",
        "the punct class": "[[:punct:]]x\n",
        "the space class": "[[:space:]]x\n",
        "the upper class": "[[:upper:]]x\n",
        "the xdigit class": "[[:xdigit:]]x\n",
        "an unknown class": "[[:bogus:]]x\n",
        "a class after a star": "*[[:digit:]].txt\n",
        "a closing bracket first in the set": "[]]\n",
        "a trailing dash in the set": "[a-]\n",
        "a negated set": "[!a].txt\n",
        "a set negated with a caret": "[^A]x\n",
        "an escaped bracket in the set": "[\\]]\n[\\[]x\n",
        "a range": "*.[c-h]\n",
        "a range written backwards": "*.[c-a]\n",
        "a range with an escaped end": "[A-\\G]x\n",
        "a bracket and a colon that open no class": "[[:]x\n",
        "several stars in one name": "a*b*.txt\n*o*a*\n",
        "a second bracket and colon before the first closing bracket": "[[:x[:y]z]x\n[[:a[:b]]x\n",
        "a double star segment repeated": "foo/**/**/q.txt\n**/**/foo\n",
        "an equal line repeated after its negation": "*.txt\n!doc/guide.txt\n*.txt\n!build/\nbuild\nbuild/\n/sub\nsub\n",
        "a byte order mark inside a class name": "[[:\ufeffalpha:]]x\n",
        "a class name with no closing colon": "[[:alpha]x\n",
        "an unterminated set": "[ab\n",
        "an unterminated class": "[[:alpha:\n",
        "an escape ending a set": "[\\\n",
        "a dash ending a pattern": "[a-\n",
        "an escape ending a range": "[a-\\\n",
        "a slash in a set": "a[/]fooz/y/x\nx[/]y/foo\n",
        "a question mark": "?b.txt\n",
        "a question mark at a slash": "x?y/foo\n",
        "a pattern longer than the name": "a/fooz/y/x/more\nREADME.mdx\n",
        "an escaped letter": "\\a.txt\nx/\\y/foo\n",
        "an escaped hash and bang": "\\#hash\n\\!bang\n",
        "escaped glob characters": "\\*star\n\\?q\n",
        "a comment line": "#hash\n",
        "trailing spaces trimmed": "a.txt   \n",
        "an escaped trailing space kept": "trail\\ \n",
        "a trailing backslash": "a.txt\\\nb.txt\n",
        "carriage returns": "a.txt\r\nb.txt\r\n",
        "a carriage return before a NUL": "a.txt\r\0junk\nb.txt\0x\r\n",
        "patterns empty once read": "!\n/\n!/\n   \nb.txt\n",
        "a space inside a name": "a b.txt\n",
        "a non-ASCII name": "caf*.md\n\u00e9?\n",
        "a byte order mark": "\ufeffREADME.md\n",
        "a star and a slash": "*/\n!doc/\n",
        "an anchored star": "/*.txt\n",
        "a last line with no line feed": "a.txt\nb.txt",
        "a negation cannot re-include under an excluded directory": "build/\n!build/keep.txt\n",
        "a directory's files ignored, then one re-included": "build/*\n!build/keep.txt\n",
    }
