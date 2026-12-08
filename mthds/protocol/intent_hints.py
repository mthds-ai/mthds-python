"""The intent-hint vocabularies the standard pins at MTHDS `11.1.0` — mirrors `docs/spec/intent-hints.md`.

The vocabularies pinned at `9.2.0` held every word of these but `webpage`, which `11.1.0` added.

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

`IntentWord.site_classes`, `INTENT_WORD_SITES` and `intent_word_applies_to` state the value
classes of site (`IntentSiteClass`) each `intent` word applies to, the "Applies to" column of the
standard's intent vocabulary. Which class a site belongs to is the standard's to judge from the
site itself, and it is narrower than a descriptor node's `kind`: a `text` node carrying
`format: "time"` is neither text-valued nor number-valued.

What each key applies to, and why it never changes a node's `kind` except for the text kinds'
`intent` words, is the standard's to say (`docs/spec/intent-hints.md` and
`docs/spec/input-form-descriptor.md`, "Intent Hints on a Descriptor").
"""

from collections.abc import Mapping
from enum import StrEnum
from types import MappingProxyType
from typing import Final


class HintKey(StrEnum):
    """The keys of the `hints` table this version defines."""

    INTENT = "intent"
    """What kind of value the site holds, beyond its type."""
    ROLE = "role"
    """What part an input slot plays in the job; meaningful on a top-level field only."""
    PART = "part"
    """What part of its record a structure field is; meaningful on a nested field only."""


class IntentSiteClass(StrEnum):
    """The value classes of site the standard judges an `intent` word's applicability against.

    A site of none of these classes, such as a `dict` field or a field with no type, takes no
    intent word of this version; a plural site is judged by its item ("Applicability" in
    `docs/spec/intent-hints.md`).
    """

    TEXT = "text"
    """A text-valued site."""
    NUMBER = "number"
    """A number-valued site."""
    IMAGE = "image"
    """An image-valued site."""
    DOCUMENT = "document"
    """A document-valued site."""


class IntentWord(StrEnum):
    """The words of the `intent` key, each applying to the value classes `site_classes` names."""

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
    WEBPAGE = "webpage"
    """Document-valued: a page on the web, given by its address, so a consumer might ask for the address first rather than for an upload."""

    @property
    def site_classes(self) -> tuple[IntentSiteClass, ...]:
        """The value classes of site this word applies to, in the standard's order.

        A word on a site whose class is not listed here has no defined meaning: a consumer
        ignores it, and a validating implementation reports it as a warning, never as an error.
        """
        match self:
            case IntentWord.PROSE | IntentWord.LABEL | IntentWord.CODE | IntentWord.IDENTIFIER | IntentWord.QUESTION:
                return (IntentSiteClass.TEXT,)
            case IntentWord.RATING | IntentWord.QUANTITY:
                return (IntentSiteClass.NUMBER,)
            case IntentWord.PHOTO | IntentWord.SCREENSHOT:
                return (IntentSiteClass.IMAGE,)
            case IntentWord.SCAN:
                return (IntentSiteClass.IMAGE, IntentSiteClass.DOCUMENT)
            case IntentWord.WEBPAGE:
                return (IntentSiteClass.DOCUMENT,)


INTENT_WORD_SITES: Final[Mapping[IntentWord, tuple[IntentSiteClass, ...]]] = MappingProxyType(
    {intent_word: intent_word.site_classes for intent_word in IntentWord}
)
"""The value classes each `intent` word applies to: the "Applies to" column of the standard's table, in its order."""


def intent_word_applies_to(word: str, site: IntentSiteClass) -> bool:
    """Whether the `intent` word `word` applies to a site of the value class `site`.

    A word this version does not define applies to nothing here: it is a word from a later
    version or an author's own, which a consumer ignores.

    Args:
        word: The `intent` word as a `hints` map carries it.
        site: The value class of the site the word rides.

    Returns:
        True when this version defines the word and it applies to that class of site.
    """
    try:
        intent_word = IntentWord(word)
    except ValueError:
        return False
    return site in intent_word.site_classes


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
