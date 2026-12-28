"""Wire models for pipe I/O contracts — mirrors `docs/spec/pipe-io-contracts.md` (the standard's normative page, MTHDS standard `14.0.0`).

    pipe_io_contracts : PipeIOContracts = dict[pipe_ref, PipeIOContract]
        PipeIOContract.inputs : dict[input name, PipeInputContract]
        PipeIOContract.output : PipeOutputContract

A pipe I/O contract states, for one pipe, exactly what a caller must supply and what the
pipe resolves to: for each declared input, the concept it expects, its authored presence
marker, how many items it takes and the JSON Schema its content must satisfy; for the
output, the concept it produces, how many items that is, its authored presence marker,
whether it may be absent, and the JSON Schema of the payload it resolves to. It is a projection of the resolved library, not
a second declaration of it.

The two schemas answer different questions, and conflating them is the one mistake this
artifact invites. An input's `json_schema` describes what a caller **sends**, so a plural
slot's is a bare array. An output's describes what **comes back**, which is the concept's
content model, so a plural output's is that model's list envelope rather than a bare array.
Both are declared facts, knowable before any run happens; neither is the run's result.

The artifact is a **recommended extension field** of the `POST /validate` valid report,
where it rides the field name `pipe_io_contracts` (`ValidationReport.model_extra`). It is
equally derivable offline from a resolved library, with no server involved; these models
type it wherever it is obtained, and they are deliberately free of anything runtime-
specific so that an engine imports them for what it emits rather than restating them.

Closed shapes. Every object the page defines — a contract entry, an input contract, an
output contract — is a closed shape (`extra="forbid"`): a member this version of the
standard does not define is version drift, and it is rejected here, at the parse, where
catching it is cheap. That is the deliberate opposite of the validate report's own
extension policy: the report is the envelope and grows; the artifact is the contract and
does not. Growth happens through the standard, as a minor version.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Any, Self, TypeAlias, cast

from pydantic import BaseModel, ConfigDict, Field, SerializerFunctionWrapHandler, StrictBool, model_serializer, model_validator


class PresenceMarker(StrEnum):
    """The authored presence marker of a declared input slot, verbatim and three-valued.

    `plain` (no marker) and `force` (`!`) are the same requirement on the caller — the slot
    must be supplied — and differ only in what the author asserted; `optional` (`?`) means the
    caller may omit the slot and the pipe handles the absence itself. The distinction is kept on
    the wire because lint and graph surfaces read it, and a producer flattening it to a boolean
    would destroy it for every consumer at once. A consumer that only needs "may this be absent?"
    answers it as `is_optional`, in exactly one place.

    An output's markers are `OutputPresenceMarker`: `??` MUST NOT appear on an input, because the
    failure it tolerates is that of the pipe giving the value.
    """

    PLAIN = "plain"
    OPTIONAL = "optional"
    FORCE = "force"

    @property
    def is_optional(self) -> bool:
        """Whether the caller may omit the slot — the one question most consumers ask of a marker."""
        match self:
            case PresenceMarker.OPTIONAL:
                return True
            case PresenceMarker.PLAIN | PresenceMarker.FORCE:
                return False

    @property
    def is_plain(self) -> bool:
        """Whether the slot was authored with no marker at all — what a plural slot always reports."""
        match self:
            case PresenceMarker.PLAIN:
                return True
            case PresenceMarker.OPTIONAL | PresenceMarker.FORCE:
                return False


class OutputPresenceMarker(StrEnum):
    """The authored presence marker of a pipe's output, verbatim and three-valued.

    `plain` (no marker) means that a successful run gives a value, `optional` (`?`) that it may
    leave the output absent, and `tolerant` (`??`) that it may, and does so when the pipe fails with
    a failure `??` tolerates (`mthds.protocol.problem.tolerance.is_tolerable_code`).

    An input's markers are `PresenceMarker`: `!` MUST NOT appear on an output, because it is an
    assertion made where a value is used.
    """

    PLAIN = "plain"
    OPTIONAL = "optional"
    TOLERANT = "tolerant"

    @property
    def may_be_absent(self) -> bool:
        """Whether a successful run may leave the output absent, which is what the contract's `optional` states."""
        match self:
            case OutputPresenceMarker.OPTIONAL | OutputPresenceMarker.TOLERANT:
                return True
            case OutputPresenceMarker.PLAIN:
                return False

    @property
    def is_tolerant(self) -> bool:
        """Whether a failure of the pipe can become an absence."""
        match self:
            case OutputPresenceMarker.TOLERANT:
                return True
            case OutputPresenceMarker.PLAIN | OutputPresenceMarker.OPTIONAL:
                return False


class IOMultiplicity(StrEnum):
    """How many items a slot takes or a pipe resolves to: one item, a variable-length list, or a fixed count.

    Read together with `item_count`, which is non-null exactly on the `fixed` arm. `Concept[1]`
    is `single` — one item, no list framing — because the language says so, so a `fixed` count on
    this wire is always greater than one.
    """

    SINGLE = "single"
    VARIABLE = "variable"
    FIXED = "fixed"

    @property
    def is_plural(self) -> bool:
        """Whether the slot carries a list (`variable` or `fixed`) rather than one item."""
        match self:
            case IOMultiplicity.VARIABLE | IOMultiplicity.FIXED:
                return True
            case IOMultiplicity.SINGLE:
                return False


def _check_item_count_pairing(*, multiplicity: IOMultiplicity, item_count: int | None) -> None:
    """Enforce the pair rule: `item_count` is non-null exactly when `multiplicity` is `fixed`, and then at least 2."""
    match multiplicity:
        case IOMultiplicity.FIXED:
            if item_count is None:
                msg = "A 'fixed' multiplicity must carry its exact 'item_count'"
                raise ValueError(msg)
            if item_count < 2:
                msg = f"A 'fixed' multiplicity carries a count of at least 2, got {item_count}: a count of one is 'single'"
                raise ValueError(msg)
        case IOMultiplicity.SINGLE | IOMultiplicity.VARIABLE:
            if item_count is not None:
                msg = f"'item_count' is null off the 'fixed' arm, got {item_count} with multiplicity '{multiplicity}'"
                raise ValueError(msg)


def _state_only_true(json_schema: dict[str, Any]) -> None:
    """Publish `optional_items` as the wire has it: a member that is left out or `true`, with no `false` default."""
    json_schema.pop("default", None)
    json_schema["const"] = True


OptionalItems: TypeAlias = Annotated[StrictBool, Field(json_schema_extra=_state_only_true)]
"""The type of `optional_items`, which a contract and a form descriptor's `list` node state by one rule:
on the wire the member is `true` or left out. A model reads a node without it as `False`, and an engine
may build one with `optional_items=False`; neither ever dumps `false`."""


def without_false_optional_items(dumped: dict[str, Any]) -> dict[str, Any]:
    """The dump of a contract or of a node without its `optional_items` when that is `False`, which the wire never states."""
    return {member: value for member, value in dumped.items() if member != "optional_items" or value is not False}


def check_no_false_optional_items(*, raw: dict[str, Any], position: str) -> None:
    """Reject a raw wire mapping that writes `optional_items: false`, where the standard leaves the member out."""
    if raw.get("optional_items") is False:
        msg = f"{position} carries 'optional_items: false': the member is written only as 'true', and left out otherwise"
        raise ValueError(msg)


def _check_optional_items_pairing(*, multiplicity: IOMultiplicity, optional_items: bool) -> None:
    """Enforce that only a `variable` slot has items that may be absent: `Concept?[]` is the one form the language has."""
    match multiplicity:
        case IOMultiplicity.VARIABLE:
            return
        case IOMultiplicity.SINGLE | IOMultiplicity.FIXED:
            if optional_items:
                msg = f"Only a 'variable' slot carries 'optional_items', got it with multiplicity '{multiplicity}'"
                raise ValueError(msg)


class PipeInputContract(BaseModel):
    """One declared input slot: the concept it expects, its presence, its plurality and the JSON Schema of its content.

    Keyed in `PipeIOContract.inputs` by the authored input name, a plain name.
    Every member is required except `optional_items`: `item_count` is always on the wire, `null` off the
    fixed arm, and `optional_items` is there only when it is `true`.
    Closed shape (`extra="forbid"`): an unknown member is version drift, rejected at the parse.
    """

    model_config = ConfigDict(extra="forbid")

    concept_ref: str
    """The fully-qualified concept the slot expects, with any multiplicity suffix stripped — a
    `Concept[]` slot names `Concept`. Plurality is stated by `multiplicity`, never here, and
    concept identity is read from this member, never sniffed out of `json_schema`."""

    presence: PresenceMarker
    """The authored presence marker, verbatim. A slot whose `multiplicity` is `variable` or `fixed`
    always reports `plain`: a list as a whole is never absent. The marker of `Concept?[]` speaks of the
    items, and `optional_items` reports it."""

    multiplicity: IOMultiplicity
    item_count: int | None
    """The exact item count, non-null exactly when `multiplicity` is `fixed`. Always on the wire —
    the input-form descriptor makes the opposite choice and omits the slot when it does not apply;
    the two artifacts differ deliberately, and each states its own rule."""

    optional_items: OptionalItems = False
    """Whether an item of the list may be absent: `True` exactly when the slot is authored `Concept?[]`.
    The pipe then reads the gaps of the list it is given, and a caller may send some, each an absence
    document (`mthds.protocol.absence`). On the wire the member is `true` or left out."""

    json_schema: dict[str, Any]
    """The JSON Schema of the slot's content — what the caller puts in the slot, not its envelope.
    A plural slot's schema is `{"type": "array", "items": <element schema>}`, carrying `minItems`
    and `maxItems` equal to `item_count` on the fixed arm only. With `optional_items`, `items` is the
    `anyOf` of the element schema and the schema of an absence document. These models check none of it."""

    @model_validator(mode="after")
    def validate_item_count_pairing(self) -> Self:
        _check_item_count_pairing(multiplicity=self.multiplicity, item_count=self.item_count)
        return self

    @model_validator(mode="after")
    def validate_presence_pairing(self) -> Self:
        """A list as a whole is never absent, so a plural slot always reports `plain`."""
        if self.multiplicity.is_plural and not self.presence.is_plain:
            msg = f"A '{self.multiplicity}' slot reports presence 'plain', got '{self.presence}': a list as a whole is never absent"
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def validate_optional_items_pairing(self) -> Self:
        _check_optional_items_pairing(multiplicity=self.multiplicity, optional_items=self.optional_items)
        return self

    @model_serializer(mode="wrap")
    def serialize_without_false_optional_items(self, handler: SerializerFunctionWrapHandler):
        """Leave `optional_items` out unless it is `True`. Unannotated, so that pydantic keeps the model's own serialization schema."""
        return without_false_optional_items(handler(self))


class PipeOutputContract(BaseModel):
    """What the pipe resolves to: the concept it produces, how many items that is, whether it may be absent, and the shape of its payload.

    Both sides state a `presence`, with different values: `!` MUST NOT appear on an output and `??`
    MUST NOT appear on an input. An output also states `optional`, derived from `presence`, so that
    a consumer asking whether to expect an absence need not list the markers that allow one.

    An output carries a payload schema, as an input does. It used to carry none, on the reasoning that "the payload
    a run produces is the run's own result" — which answers *what did this run produce?*, correctly
    not a contract's business, rather than the question a consumer actually asks: *what shape will
    it be?* That is declared in the `.mthds` source and knowable before any run happens, exactly as
    it is on the input side. Withholding it left every consumer inferring a payload's shape by
    inspecting it, which is guessing at the standard rather than reading it.

    Closed shape (`extra="forbid"`).
    """

    model_config = ConfigDict(extra="forbid")

    concept_ref: str
    """The fully-qualified concept the pipe produces, multiplicity suffix stripped."""

    multiplicity: IOMultiplicity
    item_count: int | None
    """The exact item count, non-null exactly when `multiplicity` is `fixed` — always on the wire,
    the same rule as `PipeInputContract.item_count`."""

    optional_items: OptionalItems = False
    """Whether an item of the list may be absent: `True` exactly when the output is authored `Concept?[]`.
    A successful run may then give a list with gaps, which `mthds.protocol.absence.ListWithGaps` types,
    and otherwise every entry of a list is a value. On the wire the member is `true` or left out."""

    presence: OutputPresenceMarker
    """The authored presence marker, verbatim. A plural output always reports `plain`: a list as a whole
    is never absent, and an absent plural is the empty list. `optional_items` reports `Concept?[]`."""

    optional: bool
    """Whether a **successful** run may leave the output absent, a recorded absence standing in place
    of a value (`mthds.protocol.absence`), not whether the run may fail. `True` exactly when
    `presence` is not `plain`."""

    json_schema: dict[str, Any]
    """The JSON Schema of the payload the pipe resolves to — the concept's CONTENT MODEL, not a
    caller's argument, which is where this member's rule departs from its input twin.

    A `native.Text` output resolves to that concept's content model, so its schema is the object
    declaring `text`; a `Concept[]` output resolves to the list content model, so its schema is the
    object declaring the element array. Stating a bare array here — the input side's plural rule —
    would describe a payload no runtime produces.

    Two rules and nothing else. On the fixed arm the element array carries `minItems` and `maxItems`
    equal to `item_count`. And `optional: true` already states that the output may be absent, so the
    schema describes the shape **when present** — never a null arm.

    Read together with the output-form descriptor (`mthds.protocol.output_form`), which states the
    node's `kind`: neither is sufficient alone. The descriptor says what the field IS, the schema
    names the property its payload sits under, and a renderer that has one but not the other is back
    to inferring the other from the value."""

    @model_validator(mode="after")
    def validate_item_count_pairing(self) -> Self:
        _check_item_count_pairing(multiplicity=self.multiplicity, item_count=self.item_count)
        return self

    @model_validator(mode="after")
    def validate_presence_pairing(self) -> Self:
        """`optional` restates `presence`, and a plural output always reports `plain`: it is never absent, it is the empty list."""
        if self.optional is not self.presence.may_be_absent:
            msg = f"An output's 'optional' is true exactly when its 'presence' is not 'plain', got {self.optional} beside '{self.presence}'"
            raise ValueError(msg)
        if self.multiplicity.is_plural and self.presence.may_be_absent:
            msg = f"A '{self.multiplicity}' output reports presence 'plain', got '{self.presence}': an absent plural is the empty list"
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def validate_optional_items_pairing(self) -> Self:
        _check_optional_items_pairing(multiplicity=self.multiplicity, optional_items=self.optional_items)
        return self

    @model_serializer(mode="wrap")
    def serialize_without_false_optional_items(self, handler: SerializerFunctionWrapHandler):
        """Leave `optional_items` out unless it is `True`, as `PipeInputContract` does."""
        return without_false_optional_items(handler(self))


class PipeIOContract(BaseModel):
    """The contract of one pipe — one `pipe_io_contracts` entry, with both members required.

    `inputs` is a map from authored input name to input contract, and it deliberately contracts no
    order: an ordered view of a pipe's inputs is the input-form descriptor's job, which keeps this
    artifact byte-stable whatever a renderer needs. A pipe with no declared inputs carries
    `inputs: {}` — a stated fact, never an omitted member. Closed shape (`extra="forbid"`).
    """

    model_config = ConfigDict(extra="forbid")

    inputs: dict[str, PipeInputContract]
    output: PipeOutputContract

    @model_validator(mode="before")
    @classmethod
    def reject_false_optional_items(cls, data: Any) -> Any:
        """A wire contract never writes `optional_items: false`.

        Checked here, where a raw wire mapping can still be told apart from a contract an engine built
        with `optional_items=False`, which is the supported idiom.
        """
        if not isinstance(data, dict):
            return data
        raw_entry = cast("dict[str, Any]", data)
        raw_inputs = raw_entry.get("inputs")
        if isinstance(raw_inputs, dict):
            for input_name, raw_input in cast("dict[str, Any]", raw_inputs).items():
                if isinstance(raw_input, dict):
                    check_no_false_optional_items(raw=cast("dict[str, Any]", raw_input), position=f"The input '{input_name}'")
        raw_output = raw_entry.get("output")
        if isinstance(raw_output, dict):
            check_no_false_optional_items(raw=cast("dict[str, Any]", raw_output), position="The output")
        return raw_entry


PipeIOContracts: TypeAlias = dict[str, PipeIOContract]
"""The `pipe_io_contracts` artifact: namespaced `pipe_ref` (`domain_path.pipe_code`) → the pipe's contract.

Every pipe in the resolved library has an entry, contract-only pipe signatures included; a bare or
same-domain-implicit key never appears. The input-form descriptor is keyed by the same `pipe_ref`
set. The artifact arrives as an extension field of the validate report, so a consumer parses it
by declaring a typed field — `pipe_io_contracts: PipeIOContracts | None = None` on a model
extending the report — and pydantic parses the whole map from that plain annotation; no adapter
machinery is involved.
"""
