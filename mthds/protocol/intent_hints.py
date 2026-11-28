"""The intent-hint vocabularies the standard pins at MTHDS `9.2.0` — mirrors `docs/spec/intent-hints.md`.

A field descriptor's `hints` slot (`mthds.protocol.input_form`) is a flat map of string to string,
and stays one: unknown keys and unknown words ride through it untouched, as the language's
content-leniency rule requires, so a descriptor produced against a later vocabulary still parses
here. These enumerations name the keys and words this version defines, for a consumer that wants
to read a hint by name rather than by a string literal: it reads `node.hints.get(HintKey.ROLE)`
and, when `RoleWord` lists the word, matches on `RoleWord(word)`.

They type what a consumer compares against, never what the descriptor accepts: nothing here
validates a `hints` map, and a word this module does not list is a word from a later version or
an author's own, which a consumer ignores rather than refuses. How a consumer honours a word is
its own decision, and a consumer that ignores hints entirely stays correct.

What each key applies to, and why it never changes a node's `kind` except for the text kinds'
`intent` words, is the standard's to say (`docs/spec/intent-hints.md` and
`docs/spec/input-form-descriptor.md`, "Intent Hints on a Descriptor").
"""

from enum import StrEnum


class HintKey(StrEnum):
    """The keys of the `hints` table this version defines."""

    INTENT = "intent"
    """What kind of value the site holds, beyond its type."""
    ROLE = "role"
    """What part an input slot plays in the job; meaningful on a top-level field only."""
    PART = "part"
    """What part of its record a structure field is; meaningful on a nested field only."""


class IntentWord(StrEnum):
    """The words of the `intent` key, each applying to one value class of site."""

    PROSE = "prose"
    """Text-valued: flowing natural language. Makes a text-valued node `prose`."""
    LABEL = "label"
    """Text-valued: a short designation on a single line. Makes a text-valued node `text`."""
    RATING = "rating"
    """Number-valued: a subjective score on a scale."""
    QUANTITY = "quantity"
    """Number-valued: an amount of something, counted or measured."""
    CODE = "code"
    """Text-valued: source code or another formal text a machine reads. Makes a text-valued node `prose`."""
    IDENTIFIER = "identifier"
    """Text-valued: a short reference naming one thing exactly, copied rather than written. Makes a text-valued node `text`."""
    QUESTION = "question"
    """Text-valued: a request addressed to the method, in the person's own words. Makes a text-valued node `prose`."""
    PHOTO = "photo"
    """Image-valued: a picture taken of the world with a camera."""
    SCREENSHOT = "screenshot"
    """Image-valued: a capture of a screen."""
    SCAN = "scan"
    """Image-valued or document-valued: a paper document captured by a scanner or a camera."""


class RoleWord(StrEnum):
    """The words of the `role` key: what part an input plays in the job the method does."""

    SUBJECT = "subject"
    """The material the method works on; changes every run."""
    CONTEXT = "context"
    """A fact about this case the method needs; changes most runs."""
    GUIDANCE = "guidance"
    """How the person wants the work done; changes sometimes."""
    REFERENCE = "reference"
    """The yardstick the method applies; set once, reused."""
    SETTING = "setting"
    """A choice with a sensible default; changes rarely."""


class PartWord(StrEnum):
    """The words of the `part` key: what part of its record a structure field is."""

    TITLE = "title"
    """The words that name the record; a text-valued field."""
    SUMMARY = "summary"
    """The record in one or two sentences; a text-valued field."""
    VERDICT = "verdict"
    """The answer the reader came for: a decision, a status, a score."""
    METRIC = "metric"
    """A headline number that is not a verdict; a number-valued field."""
    BODY = "body"
    """The main content to read or take away; any field."""
    EVIDENCE = "evidence"
    """What supports the verdict; any field."""
    DETAIL = "detail"
    """Anything else worth showing; any field."""
