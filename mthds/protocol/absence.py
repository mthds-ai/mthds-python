"""The absence document: what stands where a value's content would, when the value is absent, and says why.

Mirrors "The Absence Document" of the standard's CLI I/O contract (`docs/spec/cli-io-contract.md`,
MTHDS standard `14.0.0`). Nothing here is specific to a method's main output: the document stands
wherever the content of an absent value would, and in a list declared `X?[]` it is a gap, standing in
the slot of an item that is missing.

**Tell an absence from a value with `is_absence_document`**, on the decoded JSON alone. An object is
an absence document exactly when it holds `_absent` with the value `true`. No value holds that key,
since no field name and no stored name starts with an underscore, while a concept may well declare a
field named `absent`, `kind` or `reason`. The one exception is the data of a `native.JSON` that a CLI
prints bare, whose keys no method chooses.

**Read it with `AbsenceDocument.model_validate`.** The models hold the page's rules on the members: a
member with no value is left out, never `null`; `problem` is there exactly when `kind` is `failed`,
without a `status`; and `upstream` exactly when `kind` is `skipped`, without `_absent`. They are open
where the page lets the document grow: a kind it does not define stays the plain string received, with
whatever members it came with, and an undeclared member is kept in `model_extra`.

**Type a list that may have gaps with `ListWithGaps`**, whose entries are each a value or an
`AbsenceDocument`. In a decoded list, `is_absence_document` tells the gaps from the values.

**Write it with `as_wire()`**, or with `model_dump`, which gives the same members less those a caller
leaves out, and refuses a value nested past pydantic's own depth limit of a few hundred levels.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Any, Final, Literal, Self, TypeAlias, TypeGuard, TypeVar, cast

from pydantic import Discriminator, Field, Tag, field_validator, model_validator
from typing_extensions import override

from mthds.protocol.problem.models import Problem
from mthds.protocol.problem.wire_part import WirePart

ABSENCE_KEY: Final[str] = "_absent"
"""The key that marks an absence document, always with the value `true`."""


class AbsenceKind(StrEnum):
    """How a value came to be absent. The kinds can grow, so a reader may meet one that is not listed here."""

    DECLARED_ABSENT = "declared_absent"
    """A pipe whose output may be absent gave nothing, or a binding step's path reached nothing."""

    SKIPPED = "skipped"
    """The pipe or the binding step that gives the value was skipped, since a value it needs was absent."""

    NOT_PROVIDED = "not_provided"
    """The caller left out an optional input, or an item of a list it sent for an input declared `X?[]`."""

    FAILED = "failed"
    """The pipe failed, and an output declared `??` tolerated the failure."""

    NOT_ATTEMPTED = "not_attempted"
    """The item of a batch was never started, because another item failed with a code that stops the batch
    (`mthds.protocol.problem.tolerance.is_batch_stopping_code`). Only a gap in a list has this kind. The
    problem is that of the item that failed, in the same list."""

    @property
    def carries_problem(self) -> bool:
        """Whether an absence of this kind states the failure that was tolerated."""
        match self:
            case AbsenceKind.FAILED:
                return True
            case AbsenceKind.DECLARED_ABSENT | AbsenceKind.SKIPPED | AbsenceKind.NOT_PROVIDED | AbsenceKind.NOT_ATTEMPTED:
                return False

    @property
    def carries_upstream(self) -> bool:
        """Whether an absence of this kind states the absence that caused it."""
        match self:
            case AbsenceKind.SKIPPED:
                return True
            case AbsenceKind.DECLARED_ABSENT | AbsenceKind.NOT_PROVIDED | AbsenceKind.FAILED | AbsenceKind.NOT_ATTEMPTED:
                return False


class Absence(WirePart):
    """What an absence says: the members of an absence document except `_absent`, which is the form `upstream` holds."""

    variable_name: str
    """The name of the value that is absent. In a gap that a batch left, the name the batch stored its list under."""

    kind: Annotated[AbsenceKind | str, Field(union_mode="left_to_right")]
    """How the value came to be absent. A kind the standard does not define reads as the plain string
    received; an implementation never writes one."""

    reason: str
    """Why, in one or two sentences a person can read. For the kind `failed`, a writer gives the
    `detail` of `problem`. To tell a person why a value is absent, show the `reason` of `origin`."""

    producing_pipe: str | None = None
    """The code of the pipe whose output is absent, when a pipe left the value absent. In a gap that a
    batch left, the pipe the batch ran for the item."""

    problem: Problem | None = None
    """The failure that was tolerated, in the view of whoever reads the run's result, exactly when
    `kind` is `failed`. It has no `status`: `Problem.without_status` gives that form. Its
    `location.pipe` names the pipe that failed, which may be further down than `producing_pipe`."""

    upstream: Absence | None = None
    """The absence that caused this one, exactly when `kind` is `skipped`."""

    @model_validator(mode="before")
    @classmethod
    def _refuse_the_marker_off_a_document(cls, data: object) -> object:
        if isinstance(data, dict) and ABSENCE_KEY in data and not issubclass(cls, AbsenceDocument):
            msg = f"An 'upstream' absence has no '{ABSENCE_KEY}': only the document itself is marked."
            raise ValueError(msg)
        return cast("object", data)

    @model_validator(mode="after")
    def _check_members_of_the_kind(self) -> Self:
        upstream_is_marked = isinstance(self.upstream, AbsenceDocument)
        if upstream_is_marked:
            msg = "An 'upstream' is an 'Absence', not an 'AbsenceDocument': only the document itself is marked."
            raise ValueError(msg)
        if self.problem is not None and self.problem.status is not None:
            msg = "The problem of an absence has no 'status', since it is the body of no answer."
            raise ValueError(msg)
        if not isinstance(self.kind, AbsenceKind):
            # The standard does not say yet what a later kind carries.
            return self
        for name, is_present, is_expected in (
            ("problem", self.problem is not None, self.kind.carries_problem),
            ("upstream", self.upstream is not None, self.kind.carries_upstream),
        ):
            if is_present != is_expected:
                msg = f"An absence of the kind '{self.kind}' {'needs' if is_expected else 'has no'} '{name}'."
                raise ValueError(msg)
        return self

    @property
    def origin(self) -> Absence:
        """The first absence of the chain, whose `reason` says why the value is really missing: this one unless it was skipped.

        Only a skip hands its reason over to its `upstream`. An absence of a kind this package does
        not know is shown with its own reason, even when it carries an `upstream`.
        """
        absence: Absence = self
        while absence.kind == AbsenceKind.SKIPPED and absence.upstream is not None:
            absence = absence.upstream
        return absence


class AbsenceDocument(Absence):
    """The object written wherever the content of an absent value would stand."""

    absent: Literal[True] = Field(alias="_absent")
    """The marker, `_absent` on the wire and when building the model. It is required, so an object without it is not read as an absence."""

    @field_validator("absent", mode="before")
    @classmethod
    def _require_the_value_true(cls, value: object) -> object:
        # `Literal[True]` alone also accepts the number 1, which `is_absence_document` does not.
        if value is not True:
            msg = f"The marker '{ABSENCE_KEY}' of an absence document is always 'true'."
            raise ValueError(msg)
        return value

    @override
    def as_wire(self) -> dict[str, Any]:
        """The document's members in JSON types, the marker first."""
        members = super().as_wire()
        return {ABSENCE_KEY: members.pop(ABSENCE_KEY), **members}


def is_absence_document(value: object) -> TypeGuard[dict[str, Any]]:
    """Whether a decoded JSON value is an absence document: an object holding `_absent` with the value `true`.

    Asked of an entry of a list declared `X?[]`, it says whether the entry is a gap. It reads nothing
    else, so an absence whose kind this package does not know, or whose members break a rule of the
    page, is still an absence and never mistaken for a value.
    """
    if not isinstance(value, dict):
        return False
    return cast("dict[str, Any]", value).get(ABSENCE_KEY) is True


def _entry_tag(entry: object) -> str:
    """Which side of `ListWithGaps` an entry is on, by the marker alone, whether the entry is decoded JSON or already a model."""
    if isinstance(entry, AbsenceDocument) or is_absence_document(entry):
        return "gap"
    return "value"


def _publish_entry_as_any_of(json_schema: dict[str, Any]) -> None:
    """Publish an entry of `ListWithGaps` as `anyOf`, the form the standard's page on the pipe I/O contracts gives it.

    Pydantic writes `oneOf` for a union with a discriminator, which a gap fails when `X` accepts an
    absence document too, since both branches then match.
    """
    if "oneOf" in json_schema:
        json_schema["anyOf"] = json_schema.pop("oneOf")


ItemT = TypeVar("ItemT")

ListWithGaps: TypeAlias = list[
    Annotated[
        Annotated[ItemT, Tag("value")] | Annotated[AbsenceDocument, Tag("gap")],
        Discriminator(_entry_tag),
        Field(json_schema_extra=_publish_entry_as_any_of),
    ]
]
"""The content of a list declared `X?[]`, written `ListWithGaps[X]`: one entry per slot, each an `X` or
the `AbsenceDocument` of a missing item, whose `origin` holds the reason to show.

A field annotated with it reads each entry by the marker alone. A plain union of the two would not: an
`X` whose fields are all optional, or that admits unknown members, may accept an absence document as a
value. The JSON Schema of an entry is `anyOf` the two, so a reader of the schema tests `_absent` rather
than the branch that matched. Tell the entries apart with `isinstance(entry, AbsenceDocument)`; the
index of an entry is the position of its item.
"""
