"""The intent-hint vocabularies the standard pins at MTHDS `11.2.0` — mirrors `docs/spec/intent-hints.md`.

The value vocabularies (`intent`, `role`, `part`) are those `11.1.0` pinned, which added `webpage`
to the ones pinned at `9.2.0`. `11.2.0` added the pipe vocabularies (`stage`, `task`, `focus`,
`stakes`), the keys of a pipe's own `hints` table, which describe a step rather than a value.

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

The keys fall into two groups that never share a site. The value keys (`VALUE_HINT_KEYS`) ride a
concept, a structure field or an input slot, and so a descriptor node's `hints`. The pipe keys
(`PIPE_HINT_KEYS`) ride a pipe's own `hints` table, on any concrete pipe, operator or controller,
and apply to nothing else, as the value keys apply to nothing on a pipe: a consumer ignores a key
on the wrong kind of site, and a validating implementation warns about it ("Applicability of the
Pipe Keys"). No model here carries a pipe's `hints`: they ride the pipe objects of the library
crate as authored, and this package types no crate.

What each key applies to, and why it never changes a node's `kind` except for the text kinds'
`intent` words, is the standard's to say (`docs/spec/intent-hints.md` and
`docs/spec/input-form-descriptor.md`, "Intent Hints on a Descriptor").
"""

from collections.abc import Mapping
from enum import StrEnum
from types import MappingProxyType
from typing import Final


class HintKey(StrEnum):
    """The keys of the `hints` table this version defines: the value keys first, then the pipe keys."""

    INTENT = "intent"
    """What kind of value the site holds, beyond its type."""
    ROLE = "role"
    """What part an input slot plays in the job; meaningful on a top-level field only."""
    PART = "part"
    """What part of its record a structure field is; meaningful on a nested field only."""
    STAGE = "stage"
    """Where the step sits in the method's arc; a pipe key."""
    TASK = "task"
    """What kind of work the step does; a pipe key."""
    FOCUS = "focus"
    """How much the step matters to a person reading the method; a pipe key."""
    STAKES = "stakes"
    """What a mistake at the step costs; a pipe key."""

    @property
    def is_pipe_key(self) -> bool:
        """Whether the key rides a pipe's own `hints` table, rather than a concept's, a field's or an input slot's."""
        match self:
            case HintKey.STAGE | HintKey.TASK | HintKey.FOCUS | HintKey.STAKES:
                return True
            case HintKey.INTENT | HintKey.ROLE | HintKey.PART:
                return False


VALUE_HINT_KEYS: Final[tuple[HintKey, ...]] = tuple(hint_key for hint_key in HintKey if not hint_key.is_pipe_key)
"""The keys that describe a value: they ride a concept, a structure field or an input slot, and apply to nothing on a pipe."""

PIPE_HINT_KEYS: Final[tuple[HintKey, ...]] = tuple(hint_key for hint_key in HintKey if hint_key.is_pipe_key)
"""The keys that describe a step: they ride a pipe's own `hints` table, and apply to nothing on a value site."""


def _is_word_of(vocabulary: type[StrEnum], word: str) -> bool:
    """Whether `word` is one of the words `vocabulary` lists, compared exactly."""
    try:
        vocabulary(word)
    except ValueError:
        return False
    return True


def is_value_hint_key(key: str) -> bool:
    """Whether `key`, as a `hints` map carries it, is a key this version defines for a value site."""
    return _is_word_of(HintKey, key) and not HintKey(key).is_pipe_key


def is_pipe_hint_key(key: str) -> bool:
    """Whether `key`, as a `hints` map carries it, is a key this version defines for a pipe."""
    return _is_word_of(HintKey, key) and HintKey(key).is_pipe_key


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


class StageWord(StrEnum):
    """The words of the `stage` key: where the step sits in the method's arc, in the standard's order.

    A consumer MAY ignore `stage` on a controller: whether it names a phase the steps of its group
    belong to is left to a later version of the standard.
    """

    INTAKE = "intake"
    """Takes the material in and puts it in a workable form: reading a PDF, transcribing a recording, splitting a contract into clauses."""
    RESEARCH = "research"
    """Brings in knowledge from outside the inputs, such as a search of the web."""
    ANALYSIS = "analysis"
    """Works out what the material says or means: profiling, comparing, measuring."""
    JUDGMENT = "judgment"
    """Reaches the answer the reader came for."""
    DRAFTING = "drafting"
    """Writes the content of the deliverable."""
    DELIVERY = "delivery"
    """Lays the deliverable out as a file, or hands it over."""
    REVIEW = "review"
    """Checks the work of another step."""
    SUPPORT = "support"
    """Assembles what other steps need: a brief, a template, a binding."""


class TaskWord(StrEnum):
    """The words of the `task` key: what kind of work the step does, one word per step, in the standard's order."""

    EXTRACTION = "extraction"
    """Pulls named facts out of a material."""
    CLASSIFICATION = "classification"
    """Sorts something into one of given kinds."""
    SCORING = "scoring"
    """Rates something on a scale."""
    COMPARISON = "comparison"
    """Holds one thing against another: a clause against a playbook, a CV against requirements."""
    DECISION = "decision"
    """Chooses what to do."""
    SUMMARIZATION = "summarization"
    """Says the material in fewer words."""
    WRITING = "writing"
    """Writes new text for a person to read."""
    TRANSLATION = "translation"
    """Says the same in another language."""
    TRANSFORMATION = "transformation"
    """Reshapes data without judging it."""
    CONSOLIDATION = "consolidation"
    """Merges several partial results into one, resolving where they overlap or conflict."""
    PLANNING = "planning"
    """Lays out steps or a schedule."""
    VERIFICATION = "verification"
    """Checks that something is right."""
    RANKING = "ranking"
    """Orders a list, best first."""
    CALCULATION = "calculation"
    """Computes a number from others."""
    INSPECTION = "inspection"
    """Looks at an image or a document and says what it shows."""


class FocusWord(StrEnum):
    """The words of the `focus` key: how much the step matters to a person reading the method.

    On a controller, `focus` applies to the group as a whole: a `minor` batch is one a reader can
    pass over with every step it runs.
    """

    KEY = "key"
    """A step the method exists for, which a reader looks at first."""
    STANDARD = "standard"
    """An ordinary step of the method, as a step with no `focus` is."""
    MINOR = "minor"
    """A step a reader can pass over."""


class StakesWord(StrEnum):
    """The words of the `stakes` key: what a mistake at the step costs.

    `high` is the only word, and a step with no `stakes` states nothing about what its mistakes
    cost. Whether a person must approve a step is an execution fact, which no `stakes` word says.
    """

    HIGH = "high"
    """A step whose error matters most, so that a reader reviewing the method, or a run of it, knows where to look first."""


def is_stage_word(word: str) -> bool:
    """Whether `word` is a `stage` word this version defines; any other word is a later version's or an author's own."""
    return _is_word_of(StageWord, word)


def is_task_word(word: str) -> bool:
    """Whether `word` is a `task` word this version defines; any other word is a later version's or an author's own."""
    return _is_word_of(TaskWord, word)


def is_focus_word(word: str) -> bool:
    """Whether `word` is a `focus` word this version defines; any other word is a later version's or an author's own."""
    return _is_word_of(FocusWord, word)


def is_stakes_word(word: str) -> bool:
    """Whether `word` is a `stakes` word this version defines; any other word is a later version's or an author's own."""
    return _is_word_of(StakesWord, word)
