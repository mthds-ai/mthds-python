"""Wire models for the input-form descriptor — mirrors `docs/spec/input-form-descriptor.md` (the standard's normative page, MTHDS standard `14.0.0`).

    input_form : InputForm = dict[pipe_ref, PipeInputFormDescriptor]
        PipeInputFormDescriptor.fields : list[InputFormField], in authored input order
            InputFormField = TextField | ProseField | DateField | NumberField | BooleanField
                           | EnumField | DocumentField | ImageField | AudioField | ObjectField
                           | ListField | UnknownField                          (discriminated on `kind`)
                ObjectField.fields : list[InputFormField]          (recursion through a structure)
                ListField.item     : InputFormItem                 (recursion through an element)
            InputFormItem  = TextItem | ProseItem | … | UnknownItem
                             (the same closed union, one layer down: every slot but `name`)

The descriptor is the presentation view of a method's inputs: for each pipe, an ordered list
of field descriptors a renderer turns into a fill-in form with no schema heuristics, no
hardcoded native-concept table and no description matching — every fact a form needs is
stated. It is a **recommended extension field** of the `POST /validate` valid report, where
it rides the field name `input_form` (`ValidationReport.model_extra`); how a caller asks a
particular implementation for it is that implementation's decision. It is equally derivable
offline from a resolved library, and it is keyed by the same `pipe_ref` set as
`mthds.protocol.pipe_io_contracts`. These models type it wherever it is obtained, and they
are deliberately free of anything runtime-specific so that an engine imports them for what
it emits rather than restating them. The `hints` slot's shape follows
`docs/spec/intent-hints.md`, and the words the standard defines for its `intent`, `role` and
`part` keys are typed in `mthds.protocol.intent_hints`.

Contract facts. Since `9.2.0` the language authors the constraint slots (the four numeric
bounds, `min_length`, `max_length`, `pattern`, `format`) and the description slots (`unit` and
`aggregate` on a `number` node, `examples` on every node) as contract facts, and a producer
states each one the method authors on the node of the site that declares it: a field's on the
field's node, a slot's on the top-level node, or on a plural slot's `item`. These models check
each slot's own shape — a length is a non-negative integer, `format` is one of the language's
formats or `time` (`ContractFormat`), `aggregate` is `sum` or `average`, `examples` is a
non-empty list of strings and numbers — and leave the relations between facts (contradictory
bounds, an example breaking a constraint) to the producer's validation of the method, since the
descriptor is a presentation view and no validator of payloads. Two rules are exceptions, because
each is a fact of the node alone: an `enum` node's `options` lists one `ChoiceOption` per value of
`choices`, in the same order, and appears only when at least one option carries a word; and a file
node's `file_formats`, the constraint slot `11.2.0` added to the `document`, `image` and `audio`
kinds, lists each format token once and only tokens its kind's file class takes
(`mthds.protocol.file_formats`).

Why a discriminated union rather than one model with optional per-kind slots. The page
discriminates on `kind`, gives each kind its own additional slots (`datetime` on `date`,
`integer`, the bounds, `unit` and `aggregate` on `number`, `choices` and `options` on `enum`,
`file_formats` on the file kinds, `fields` on `object`, `item` and `item_count` on `list`, the
constraint slots on the text kinds) and declares every field descriptor a closed shape. One model carrying every slot as optional
could only reject members the standard never defined at all: it would let a `text` node smuggle `choices` and
a `boolean` node carry `item_count`, and an after-validator would have to restate the page's
whole table by hand to catch that. A union of per-kind models, each `extra="forbid"`, makes
the table the shape itself — a slot that does not belong to a kind is an unknown member of
that kind's model, and a kind's required slots are simply required fields. It is also what
the TypeScript mirror in `mthds-js` declares, so the two clients agree by construction.
A consumer narrows a parsed node with `match node: case ListField(): ...` (or `isinstance`).
A node is never parsed in isolation: the payload arrives as a typed field (see `InputForm`).

Named field, nameless item — two layers, not one optional slot. The page gives `name` as
applicable "on every node except a `list`'s `item`", and says why: an item "has no authored
name and carries no `name` member at all — the index labels items, and a sentinel would be a
value two producers could pick differently". Both halves of that rule are structural here,
so neither needs a validator and neither can be stated only in prose. `InputFormItem` is the
nameless union — the shape of a `list`'s `item`, whose per-kind models (`TextItem`,
`ObjectItem`, …) declare no `name` at all, so a wire item carrying one is an unknown member
of a closed shape. `InputFormField` is that same union one layer up, each per-kind model
(`TextField`, `ObjectField`, …) being its item counterpart plus a required `name: str`, so a
named position that omits it fails the parse and a consumer reading `field.name` gets a
`str` rather than something to narrow. It is the pydantic spelling of the TypeScript mirror's
`InputFormField = InputFormItem & { name: string }`. Which layer applies is decided by
position, never by content: `PipeInputFormDescriptor.fields` and `ObjectField.fields` hold
`InputFormField`, `ListField.item` holds `InputFormItem`.

Absent, never `null`. A slot that does not apply to a node is absent from the wire, and
applicable falsy values (`required: false`, `integer: false`) are stated. The models own
that rule: optional slots are `X | None = None`, and the common serializer drops the `None`s,
so a plain `model_dump()` reproduces the wire without the caller reaching for
`exclude_none` — which would also strip the contract's `item_count: null`, which must stay.
The contrast is deliberate on both sides: the descriptor's `ListField.item_count` is present
exactly on a fixed `[N]` slot and absent otherwise, where the contract carries `null`.
`ListField.optional_items` follows the contract's own rule: `true` on a `Concept?[]`, and absent
otherwise, never `false`.
The rule binds the intake too: a wire node spelling absence as an explicit `null` (`title: null`,
`item_count: null` on a variable list) is non-canonical and fails the parse, with `default_value`
the one carve-out — its `null` IS "no default" per the page. Programmatic construction is exempt:
`TextField(..., title=maybe_title)` with `None` stays the natural idiom for an engine, and the
check binds raw wire mappings alone (see `PipeInputFormDescriptor.reject_explicit_wire_nulls`).

Closed shapes. Every object the page defines — a per-pipe descriptor, a field descriptor —
is a closed shape (`extra="forbid"`): a member this version of the standard does not define
is version drift, rejected here, at the parse, where catching it is cheap. That is the
deliberate opposite of the validate report's own extension policy: the report is the
envelope and grows; the artifact is the view and does not. The `hints` map is the sole
exception, and in content only: its shape is fixed and strictly validated (a flat map of
string to string), while unknown keys and unknown intent words inside it are carried
through, exactly as the language's content-leniency rule requires. Growth happens through
the standard, as a minor version.
"""

from __future__ import annotations

from enum import StrEnum
from typing import TYPE_CHECKING, Annotated, Any, ClassVar, Literal, Self, TypeAlias, cast

from pydantic import BaseModel, ConfigDict, Field, GetJsonSchemaHandler, SerializerFunctionWrapHandler, StrictStr, model_serializer, model_validator
from typing_extensions import override

from mthds.protocol.file_formats import FileClass, FileFormat
from mthds.protocol.pipe_io_contracts import OptionalItems, PresenceMarker, check_no_false_optional_items, without_false_optional_items
from mthds.protocol.problem.json_types import JsonInteger, JsonNumber

if TYPE_CHECKING:
    from pydantic.json_schema import JsonSchemaValue
    from pydantic_core import CoreSchema


class FieldKind(StrEnum):
    """The closed `kind` union of a field descriptor: what the value *is*, never which control renders it.

    Kind is decided from stated facts — a concept's identity, its refinement chain, its resolved
    structure — and never by sniffing a schema's shape or matching a description. `unknown` is the
    mandatory escape hatch: a producer that cannot map a node honestly reports it rather than
    guessing, and a renderer then falls back to raw entry against the contract's `json_schema`.
    """

    TEXT = "text"
    PROSE = "prose"
    DATE = "date"
    NUMBER = "number"
    BOOLEAN = "boolean"
    ENUM = "enum"
    DOCUMENT = "document"
    IMAGE = "image"
    AUDIO = "audio"
    OBJECT = "object"
    LIST = "list"
    UNKNOWN = "unknown"


class ContractFormat(StrEnum):
    """The `format` a text node may carry: the language's formats, plus `time`.

    The first seven are the closed set the language authors as a text field's or slot's `format`
    contract fact, each the JSON Schema format of the same name. `time` is not a value an author
    writes: the `time` field type and `native.Time` produce it, as a `text` node with
    `format: "time"`. Since `9.2.0` a producer emits no other value, so a node carrying one fails
    the parse.
    """

    EMAIL = "email"
    URI = "uri"
    DATE_TIME = "date-time"
    UUID = "uuid"
    HOSTNAME = "hostname"
    IPV4 = "ipv4"
    IPV6 = "ipv6"
    TIME = "time"

    @property
    def is_time(self) -> bool:
        """Whether the node holds a time of day, as the `time` field type and `native.Time` produce, rather than a constrained text."""
        match self:
            case ContractFormat.TIME:
                return True
            case (
                ContractFormat.EMAIL
                | ContractFormat.URI
                | ContractFormat.DATE_TIME
                | ContractFormat.UUID
                | ContractFormat.HOSTNAME
                | ContractFormat.IPV4
                | ContractFormat.IPV6
            ):
                return False


class Aggregate(StrEnum):
    """How the values of a number-valued field combine across the records that hold it.

    A consumer presenting several records together may show the sum or the average a field
    declares, counted in the field's effective unit, and never a total or an average of a field
    that declares no `aggregate`.
    """

    SUM = "sum"
    AVERAGE = "average"


class OptionTone(StrEnum):
    """How a choice option reads to a person, never a colour; an option without a tone reads as `neutral`.

    A consumer maps a tone to its own palette or icon, and never infers one from an option's value
    or label.
    """

    POSITIVE = "positive"
    CAUTION = "caution"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"


ExampleValue: TypeAlias = StrictStr | JsonNumber
"""One authored example, as the value itself in JSON: a string, a number, or an ISO 8601 string for a
date, a date-time or a time. Never a boolean, and never a string standing for a number."""


def _drop_absent(dumped: dict[str, Any]) -> dict[str, Any]:
    """The wire form of a dumped model: every slot that does not apply left out, applicable falsy values kept.

    A slot that does not apply is `None`, or a `list` node's `optional_items` when it is `False`.
    """
    return {slot: value for slot, value in without_false_optional_items(dumped).items() if value is not None}


class ChoiceOption(BaseModel):
    """One option of an `enum` node's `options`: its value, and the words and tone the method gives it.

    `value` is the option's value exactly as `choices` lists it at the same position, so it may be
    any string a `choices` list holds, the empty string included for a list written before option
    tables existed. `label`, `description` and `tone` are each present only when the option declares
    them, and a declared word is never empty. Only `value` matters to a payload; the rest is
    presentation. Closed shape (`extra="forbid"`), absent never `null`.
    """

    model_config = ConfigDict(extra="forbid")

    value: str
    label: Annotated[str, Field(min_length=1)] | None = None
    """The option's name for people, such as `Under watch` for the value `HIGH_RISK`."""
    description: Annotated[str, Field(min_length=1)] | None = None
    """What choosing the option means."""
    tone: OptionTone | None = None
    """How the option reads to a person; absent reads as `neutral`."""

    @property
    def carries_words(self) -> bool:
        """Whether the option declares a label, a description or a tone, which is what puts `options` on its node."""
        return self.label is not None or self.description is not None or self.tone is not None

    @model_serializer(mode="wrap")
    def serialize_without_absent_words(self, handler: SerializerFunctionWrapHandler):
        """Drop the words the option does not declare. Unannotated for the reason `InputFormItemBase`'s serializer gives."""
        return _drop_absent(handler(self))


class InputFormItemBase(BaseModel):
    """The common slots every field descriptor carries whatever its kind, and whatever its position — `name` excluded.

    Not a wire shape on its own: a node on the wire is always one of the per-kind models, and
    `InputFormItem` is their discriminated union. Each per-kind item model declares its `kind`
    literal first and its additional slots after these; each per-kind *field* model is that item
    model plus `name` (see `InputFormNamedNode`). Closed shape (`extra="forbid"`): an unknown
    member is version drift, rejected at the parse. A slot that does not apply to a node is
    absent, never `null`; the serializer below owns that rule, so a plain `model_dump()`
    reproduces the wire.
    """

    model_config = ConfigDict(extra="forbid")

    title: str | None = None
    """Human label; a renderer falls back to `name`. A generated or internal type name is not a
    title and is never reported as one."""

    concept_ref: str | None = None
    """The fully-qualified concept reference the node carries (`native.Document`, `legal.Invoice`):
    present on every top-level field and on every nested node that is concept-typed. On a `list`
    node it names the ELEMENT concept, and the `item` carries the same reference."""

    refines: list[str] | None = None
    """The concept's refinement chain, immediate parent first, walked to its end. Absent when the
    concept refines nothing. "Does this refine `native.X`?" is a membership test on this list."""

    description: str | None = None
    """Helper text: on a top-level field, the input slot's own `description` when it declares one, and
    otherwise its concept's; on a nested field, the field's description."""

    required: bool
    """On a top-level field, the caller must supply the slot — derived as `presence != "optional"`,
    and a top-level field stating the pair incoherently is rejected at the parse; on a nested
    field, the field must be present within its concept's payload. The two levels never interact.
    Drives layout — whether the *user* must put content in before the run may start is `gating`."""

    presence: PresenceMarker | None = None
    """Top-level fields only: the authored presence marker of the pipe's input slot, three-valued so
    that `!` is not flattened away. Nested fields carry no `presence` — it is a pipe-slot fact, and a
    nested node carrying one is rejected at the parse, as is a top-level field missing one."""

    gating: bool | None = None
    """Top-level fields only: the run cannot start until the caller provides content for this slot.
    Stated rather than re-derived from `required` — a variable-length list is required yet never
    gates, since the empty list is a legitimate value; a fixed-count list does. An optional slot
    never gates, and a top-level field pairing `gating: true` with an optional marker is rejected
    at the parse. Nested fields carry no `gating`, and a nested node carrying one is rejected at
    the parse, as is a top-level field missing one."""

    default_value: Any = None
    """The value applied when the caller omits the field. Absent unless a default was authored — the
    `null` a schema projection attaches to every optional field is an emission artifact and is never
    reported here. Always beside `required: false`: the pair with `required: true` is rejected."""

    examples: Annotated[list[ExampleValue], Field(min_length=1)] | None = None
    """The site's authored `examples` contract fact, each as the value itself in JSON: a string, a number,
    or an ISO 8601 string for a date, a date-time or a time. Non-empty when present. A description, never
    a constraint: no value is invalid for being unlike them."""

    hints: dict[str, str] | None = None
    """The node's effective intent hints: the final key-by-key merge the language defines, so a
    consumer reads one map and walks nothing. Flat string-to-string by contract, strictly; unknown
    keys and unknown intent words ride through, content-lenient. A node with no effective hints has
    no `hints` member. Non-normative: a renderer that ignores hints stays correct."""

    @property
    def node_label(self) -> str:
        """How the node names itself when an error message has to point at it.

        A `list`'s `item` has no authored name to give, so it says what it is instead; the named
        layer overrides this with the name. Pydantic reports the location too — this is the half a
        reader recognizes without counting indices.
        """
        return "a list item"

    @model_validator(mode="after")
    def validate_default_needs_optional(self) -> Self:
        """A descriptor never carries both `required: true` and a `default_value`."""
        if self.required and self.default_value is not None:
            msg = f"{self.node_label} carries both 'required: true' and a 'default_value': two contradictory instructions on one node"
            raise ValueError(msg)
        return self

    @model_serializer(mode="wrap")
    def serialize_without_inapplicable_slots(self, handler: SerializerFunctionWrapHandler):
        """Drop the slots that do not apply (`None`), keep applicable falsy values, and lead with the identity slots.

        `kind` and `name` come first on the wire the page shows, but a named model declares `name`
        last — it is the layer added on top of the per-kind item model — so the order is restored
        here rather than left to the declaration order two classes apart.

        The return is deliberately unannotated, and stays that way. Pydantic turns a serializer's
        return annotation into the model's serialization JSON Schema and prefers it over the schema
        it would generate, so a `-> dict[str, Any]` here publishes every per-kind model as an
        opaque `{"type": "object", "additionalProperties": true}` — erasing the properties, the
        `kind` const each discriminator arm is matched on, and the closed shape, for every consumer
        that embeds these models in a response model (FastAPI, and the OpenAPI artifact it emits).
        `return_type=Any` on the decorator is worse still: it publishes `{}`. With no annotation
        pydantic builds no serializer return schema and falls through to the models' own, which is
        what `test_serialization_schema_states_the_per_kind_shape` pins. The dumped mapping is
        `dict[str, Any]` all the same, and the type checkers infer it from the body.
        """
        wire = _drop_absent(handler(self))
        leading = {slot: wire.pop(slot) for slot in ("kind", "name") if slot in wire}
        return {**leading, **wire}


class TextValuedItemBase(InputFormItemBase):
    """The constraint slots the text kinds (`text`, `prose`) share: the site's contract facts, as the method authors them."""

    min_length: Annotated[JsonInteger, Field(ge=0)] | None = None
    """The fewest characters the value holds, counted in Unicode code points."""
    max_length: Annotated[JsonInteger, Field(ge=0)] | None = None
    """The most characters the value holds, counted in Unicode code points."""
    pattern: str | None = None
    """A regular expression in the ECMA-262 dialect JSON Schema's `pattern` uses, matching anywhere in the value unless anchored."""
    format: ContractFormat | None = None
    """One of the language's formats, or `time`, which a `native.Time` slot and a `type = "time"` field produce as `text`."""


class TextItem(TextValuedItemBase):
    """`text` — a short single-line string."""

    kind: Literal[FieldKind.TEXT] = FieldKind.TEXT


class ProseItem(TextValuedItemBase):
    """`prose` — flowing free text."""

    kind: Literal[FieldKind.PROSE] = FieldKind.PROSE


class DateItem(InputFormItemBase):
    """`date` — a calendar date, or a point in time."""

    kind: Literal[FieldKind.DATE] = FieldKind.DATE
    datetime: bool
    """`True` when the value carries a time of day, `False` for a bare calendar date. Required."""


class NumberItem(InputFormItemBase):
    """`number` — an integer or a floating-point number, with its optional bounds."""

    kind: Literal[FieldKind.NUMBER] = FieldKind.NUMBER
    integer: bool
    """`True` when the value is an integer. Required, and stated even when `False`."""

    minimum: int | float | None = None
    maximum: int | float | None = None
    exclusive_minimum: int | float | None = None
    exclusive_maximum: int | float | None = None

    unit: Annotated[str, Field(min_length=1)] | None = None
    """The site's effective unit: the site's own `unit`, or else the unit of the concept that types it —
    an ISO 4217 currency code such as `EUR`, `percent`, or a unit of measure such as `kg`. A description:
    a consumer shows the number in it, and converts nothing. Carried as written, so that a unit a later
    version of the standard adds parses here."""

    aggregate: Aggregate | None = None
    """How the field's values combine across records, `sum` or `average`. Only a structure field
    declares one: an input slot holds one value, never a column."""


class BooleanItem(InputFormItemBase):
    """`boolean` — true or false."""

    kind: Literal[FieldKind.BOOLEAN] = FieldKind.BOOLEAN


class EnumItem(InputFormItemBase):
    """`enum` — one of a fixed set of values."""

    kind: Literal[FieldKind.ENUM] = FieldKind.ENUM
    choices: list[str]
    """The option values, in declared order. Required, and always a list even for a single choice, so
    that no consumer has to read a single-value form. A renderer reading `choices` alone stays correct."""

    options: list[ChoiceOption] | None = None
    """The words and tone of each option, present only when at least one option of the site carries a
    `label`, a `description` or a `tone`: one `ChoiceOption` per option, in the order of `choices`."""

    @model_validator(mode="after")
    def validate_options_follow_choices(self) -> Self:
        """`options` lists the values of `choices` in the same order, and is present only when an option carries a word."""
        if self.options is None:
            return self
        option_values = [option.value for option in self.options]
        if option_values != self.choices:
            msg = (
                f"The options of {self.node_label} list the values {option_values!r} where its choices are {self.choices!r}: "
                "one option per choice, in the same order"
            )
            raise ValueError(msg)
        if not any(option.carries_words for option in self.options):
            msg = f"The options of {self.node_label} carry no label, description or tone: a node whose options carry no words has no 'options' member"
            raise ValueError(msg)
        return self


class FileValuedItemBase(InputFormItemBase):
    """The slot the file kinds (`document`, `image`, `audio`) share: the site's effective file formats.

    Not a wire shape on its own. Each file kind names the class of file it holds (`file_class`), which
    decides the tokens its `file_formats` may list: the formats a site of that class takes
    (`mthds.protocol.file_formats.FileClass.takes`). That rule is a fact of the node alone, like an
    `enum` node's `options`, so it is checked here; how the list resolves along `refines` and narrows
    is the producer's to compute.
    """

    file_class: ClassVar[FileClass]
    """The class of file a node of this kind holds."""

    file_formats: Annotated[list[FileFormat], Field(min_length=1)] | None = None
    """The site's effective file formats, as format tokens in declared order: the site's own list when it
    declares one, whole, and otherwise its concept's, inherited along the refinement chain. On a plural
    slot it rides the `item`. Absent when the site has none, in which case a file in any format is a
    valid value. The accept-list a renderer may narrow its file picker to, mapping each token to its
    media types (`mthds.protocol.file_formats.FileFormat.media_types`)."""

    @model_validator(mode="after")
    def validate_file_formats_fit_the_kind(self) -> Self:
        """`file_formats` lists each token once, and only tokens a site of the node's file class takes."""
        if self.file_formats is None:
            return self
        if len(set(self.file_formats)) != len(self.file_formats):
            msg = f"The file formats of {self.node_label} list a token twice: {[str(token) for token in self.file_formats]!r}"
            raise ValueError(msg)
        foreign = [str(token) for token in self.file_formats if token.file_class not in self.file_class.takes]
        if foreign:
            msg = f"The file formats of {self.node_label} list {foreign!r}, which a site of the file class '{self.file_class}' does not take"
            raise ValueError(msg)
        return self

    @classmethod
    @override
    def __get_pydantic_json_schema__(cls, core_schema: CoreSchema, handler: GetJsonSchemaHandler) -> JsonSchemaValue:
        """State `file_formats` in the generated schema as the parse takes it, for this node's file class.

        The annotation alone would publish a nullable list of any token, repeats included, all of
        which the parse refuses: an explicit `null` (a slot that does not apply is absent), a token
        listed twice, and a token of a class of format the node's file class does not take. A server
        embedding these models (FastAPI, and the OpenAPI artifact it generates) publishes this
        schema, so it states the same rule: optional, never `null`, at least one token, each once,
        drawn from the formats the node's file class takes, in table order.
        """
        json_schema = super().__get_pydantic_json_schema__(core_schema, handler)
        model_schema = handler.resolve_ref_schema(json_schema)
        # The schema is plain JSON data, so each token goes in as its string: an enum member would equal
        # it but would stop a dumper that writes only plain types, such as YAML's safe one.
        tokens: list[str] = []
        for format_class in cls.file_class.takes:
            tokens.extend(file_format.value for file_format in format_class.formats)
        model_schema["properties"]["file_formats"] = {
            "title": "File Formats",
            "type": "array",
            "items": {"type": "string", "enum": tokens},
            "minItems": 1,
            "uniqueItems": True,
        }
        return json_schema


class DocumentItem(FileValuedItemBase):
    """`document` — a document supplied as a file or a URL.

    Its `file_formats` may list document formats and image formats, since a document often arrives as
    a picture of its pages. No upload affordance: what the value is rides `concept_ref`, `refines` and
    `file_formats`, and how a renderer offers a file is the renderer's decision.
    """

    file_class: ClassVar[FileClass] = FileClass.DOCUMENT
    kind: Literal[FieldKind.DOCUMENT] = FieldKind.DOCUMENT


class ImageItem(FileValuedItemBase):
    """`image` — an image, which a renderer may preview. Its `file_formats` list image formats only."""

    file_class: ClassVar[FileClass] = FileClass.IMAGE
    kind: Literal[FieldKind.IMAGE] = FieldKind.IMAGE


class AudioItem(FileValuedItemBase):
    """`audio` — an audio recording supplied as a file or a URL, which a renderer may play.

    `native.Audio`, or a concept refining it, since MTHDS standard `10.0.0`. Its `file_formats` list
    audio formats only. A `Transcript` or a `TranscriptSegment` is not an `audio` node: both are
    `object` nodes whose fields come from the pinned definitions.
    """

    file_class: ClassVar[FileClass] = FileClass.AUDIO
    kind: Literal[FieldKind.AUDIO] = FieldKind.AUDIO


def _check_pipe_slot_facts_absent(*, node: InputFormItemBase, position: str) -> None:
    """Enforce the placement rule: `presence` and `gating` are pipe-slot facts, stated on top-level fields only.

    Raised from the parent, so the error names the offending child itself — pydantic reports the
    location of the node that recursed, not of the member that broke the rule.
    """
    for slot, value in (("presence", node.presence), ("gating", node.gating)):
        if value is not None:
            msg = f"{position} carries '{slot}': '{slot}' is a pipe-slot fact, stated on top-level fields only"
            raise ValueError(msg)


def _raw_node_label(*, node: dict[str, Any], fallback: str) -> str:
    """How a raw wire mapping names itself before the parse gives it a model: by its stated name, else by position."""
    name = node.get("name")
    if isinstance(name, str):
        return f"field '{name}'"
    return fallback


def _check_nested_node(*, node: InputFormItemBase, position: str) -> None:
    """Enforce what a node below the top level never carries: the pipe-slot facts, and `optional_items`, since only a pipe declares `Concept?[]`."""
    _check_pipe_slot_facts_absent(node=node, position=position)
    if isinstance(node, ListItem) and node.optional_items:
        msg = f"{position} carries 'optional_items': only the list of a pipe's own input or output has items that may be absent"
        raise ValueError(msg)


def _check_no_explicit_absences(*, node: dict[str, Any], position: str) -> None:
    """Reject an explicit `null` in a raw wire node, and an `optional_items: false`: a slot that does not apply is absent.

    `default_value` is the one carve-out — its `null` IS "no default" per the page, opaque authored
    content rather than a non-canonical spelling of absence. Recurses through the two structural
    slots (`fields`, `item`) and into each entry of an `enum` node's `options`; everything else a
    node carries is scalar or opaque content. Non-dict members are left to the parse itself.
    """
    for slot, value in node.items():
        if value is None and slot != "default_value":
            msg = f"{position} carries '{slot}: null': a slot that does not apply to a node is absent from the wire, never null"
            raise ValueError(msg)
    check_no_false_optional_items(raw=node, position=position)
    raw_members = node.get("fields")
    if isinstance(raw_members, list):
        for raw_member in cast("list[Any]", raw_members):
            if isinstance(raw_member, dict):
                nested = cast("dict[str, Any]", raw_member)
                nested_position = (
                    f"Nested {_raw_node_label(node=nested, fallback='field')} of {_raw_node_label(node=node, fallback='an object node')}"
                )
                _check_no_explicit_absences(node=nested, position=nested_position)
    raw_options = node.get("options")
    if isinstance(raw_options, list):
        for index_option, raw_option in enumerate(cast("list[Any]", raw_options)):
            if isinstance(raw_option, dict):
                option = cast("dict[str, Any]", raw_option)
                for slot, value in option.items():
                    if value is None:
                        msg = (
                            f"Option {index_option} of {position} carries '{slot}: null': "
                            "a word an option does not declare is absent from the wire, never null"
                        )
                        raise ValueError(msg)
    raw_item = node.get("item")
    if isinstance(raw_item, dict):
        item = cast("dict[str, Any]", raw_item)
        _check_no_explicit_absences(node=item, position=f"The item of {_raw_node_label(node=node, fallback='a list node')}")


def _check_pipe_slot_facts_stated(*, node: InputFormItemBase, position: str) -> None:
    """Enforce the placement rule's positive half: a top-level field states both pipe-slot facts.

    Raised from the descriptor, so the error names the offending field itself — pydantic reports
    the location of the container that recursed, not of the member that broke the rule.
    """
    for slot, value in (("presence", node.presence), ("gating", node.gating)):
        if value is None:
            msg = f"{position} states no '{slot}': '{slot}' is a pipe-slot fact every top-level field carries"
            raise ValueError(msg)


class ObjectItem(InputFormItemBase):
    """`object` — a structured concept, recursing through its resolved payload fields."""

    kind: Literal[FieldKind.OBJECT] = FieldKind.OBJECT
    fields: list[InputFormField]
    """The concept's effective payload fields, in declared order. Required — empty for a concept
    whose structure declares no field. A structure field is authored under a name, so these are
    `InputFormField`s however the enclosing node was reached."""

    @model_validator(mode="after")
    def validate_nested_placement(self) -> Self:
        """A nested field carries neither `presence` nor `gating`, which are facts of the pipe's input slot, nor `optional_items`."""
        for nested in self.fields:
            _check_nested_node(node=nested, position=f"Nested field '{nested.name}' of {self.node_label}")
        return self


class ListItem(InputFormItemBase):
    """`list` — an array of one element type, recursing through its `item`.

    An input slot authored `Concept[]` is a `list` with no `item_count`; one authored `Concept[N]`
    carries `item_count: N`, and one authored `Concept?[]` carries `optional_items: true`.
    `Concept[1]` is single — no list framing — so a stated count is always at least 2. `concept_ref`
    and `refines` name the element concept, and the `item` carries the same `concept_ref`; on a plural
    node the merged `hints` ride both the list and its item.
    """

    kind: Literal[FieldKind.LIST] = FieldKind.LIST
    item: InputFormItem
    """The element descriptor, rendered once per entry. Required, and nameless by shape: the
    element is reached by index, so `InputFormItem` is the union with no `name` member to carry."""

    item_count: int | None = None
    """The fixed count as a structured fact — present exactly on a fixed `[N]` slot, absent
    otherwise (the contract carries `null` there instead; the two artifacts differ deliberately)."""

    optional_items: OptionalItems = False
    """Whether an entry of the list may be missing: `True` exactly on an input or an output authored
    `Concept?[]`. An entry is then a value the `item` describes or an absence document
    (`mthds.protocol.absence`), whose reason a renderer shows in the entry's place. A form that offers
    no way to leave an item missing is complete. On the wire the slot is `true` or absent."""

    @model_validator(mode="after")
    def validate_item_count(self) -> Self:
        """A stated `item_count` is always greater than one: a count of one is single, not a list."""
        if self.item_count is not None and self.item_count < 2:
            msg = f"The list at {self.node_label} states 'item_count' {self.item_count}; a fixed count is at least 2, and a count of one is single"
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def validate_optional_items(self) -> Self:
        """`Concept?[]` is an open list, never absent as a whole, so its node carries no `item_count` and no presence but `plain`."""
        if not self.optional_items:
            return self
        if self.item_count is not None:
            msg = f"The list at {self.node_label} states both 'optional_items' and 'item_count': a fixed count has no items that may be absent"
            raise ValueError(msg)
        if self.presence is not None and not self.presence.is_plain:
            msg = f"The list at {self.node_label} states 'optional_items' beside 'presence: {self.presence}': a list as a whole is never absent"
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def validate_item_placement(self) -> Self:
        """A list's `item` carries neither `presence` nor `gating`, which are facts of the pipe's input slot, nor `optional_items`."""
        _check_nested_node(node=self.item, position=f"The item of {self.node_label}")
        return self


class UnknownItem(InputFormItemBase):
    """`unknown` — not honestly describable as any other kind.

    The mandatory escape hatch that makes a total derivation truthful: a renderer falls back to raw
    entry against the slot's `json_schema` in the pipe I/O contract.
    """

    kind: Literal[FieldKind.UNKNOWN] = FieldKind.UNKNOWN


InputFormItem: TypeAlias = Annotated[
    TextItem
    | ProseItem
    | DateItem
    | NumberItem
    | BooleanItem
    | EnumItem
    | DocumentItem
    | ImageItem
    | AudioItem
    | ObjectItem
    | ListItem
    | UnknownItem,
    Field(discriminator="kind"),
]
"""One field descriptor without an authored identifier — the shape a `list`'s `item` carries.

The page's rule, made structural: an item "has no authored name and carries no `name` member at
all", because the index labels items and a sentinel would be a value two producers could pick
differently. None of these models declares `name`, and all are closed shapes, so an item carrying
one is an unknown member and fails the parse. Every other position holds an `InputFormField` —
this same union plus the name.
"""


class InputFormNamedNode(BaseModel):
    """The authored identifier — the one slot that separates a named position from a `list`'s `item`.

    Mixed into each per-kind item model to form its `InputFormField` counterpart, which is the
    pydantic spelling of the TypeScript mirror's `InputFormField = InputFormItem & { name: string }`.
    Not a wire shape on its own, and never mixed into `ListItem.item`: that is the whole point of
    keeping it a separate layer rather than an optional slot on the common base.
    """

    model_config = ConfigDict(extra="forbid")

    name: str
    """The identifier as authored: the input slot name on a top-level field, the structure field
    name on a nested one. Required wherever it applies — the page states it for every node it
    admits, so `str | None` would be a shape saying otherwise."""

    @property
    def node_label(self) -> str:
        """How the node names itself when an error message has to point at it: by its name."""
        return f"field '{self.name}'"


class TextField(InputFormNamedNode, TextItem):
    """`text` at a named position — a top-level field or a structure field."""


class ProseField(InputFormNamedNode, ProseItem):
    """`prose` at a named position."""


class DateField(InputFormNamedNode, DateItem):
    """`date` at a named position."""


class NumberField(InputFormNamedNode, NumberItem):
    """`number` at a named position."""


class BooleanField(InputFormNamedNode, BooleanItem):
    """`boolean` at a named position."""


class EnumField(InputFormNamedNode, EnumItem):
    """`enum` at a named position."""


class DocumentField(InputFormNamedNode, DocumentItem):
    """`document` at a named position."""


class ImageField(InputFormNamedNode, ImageItem):
    """`image` at a named position."""


class AudioField(InputFormNamedNode, AudioItem):
    """`audio` at a named position."""


class ObjectField(InputFormNamedNode, ObjectItem):
    """`object` at a named position, recursing through `fields` — themselves named."""


class ListField(InputFormNamedNode, ListItem):
    """`list` at a named position, recursing through a nameless `item`."""


class UnknownField(InputFormNamedNode, UnknownItem):
    """`unknown` at a named position."""


InputFormField: TypeAlias = Annotated[
    TextField
    | ProseField
    | DateField
    | NumberField
    | BooleanField
    | EnumField
    | DocumentField
    | ImageField
    | AudioField
    | ObjectField
    | ListField
    | UnknownField,
    Field(discriminator="kind"),
]
"""One named field descriptor: a recursive node, discriminated on `kind` — one per-kind model per kind of the closed union.

This is `InputFormItem` plus a required `name`, and it is what every position but a `list`'s
`item` holds: `PipeInputFormDescriptor.fields` (the top-level fields, in authored input order) and
`ObjectField.fields` (a structure's payload fields). An `object` node recurses through `fields`
into more of these, a `list` node through `item` into an `InputFormItem`. A node is reached by
parsing the payload it arrives in (see `InputForm`), never parsed in isolation; a consumer narrows
a parsed node with `match` or `isinstance`.
"""

# The two recursive kinds name the union aliases before those exist; resolve them now that they do.
ObjectItem.model_rebuild()
ListItem.model_rebuild()
ObjectField.model_rebuild()
ListField.model_rebuild()


class PipeInputFormDescriptor(BaseModel):
    """The input form of one pipe — one `input_form` entry.

    `fields` holds one descriptor per declared input slot, in authored input order: the order is why
    the descriptor is a sibling artifact of the contract rather than a decoration inside it. A pipe
    with no inputs maps to `{"fields": []}` — an empty form is a valid form, not an omitted entry.
    Closed shape (`extra="forbid"`).
    """

    model_config = ConfigDict(extra="forbid")

    fields: list[InputFormField]

    @model_validator(mode="before")
    @classmethod
    def reject_explicit_wire_nulls(cls, data: Any) -> Any:
        """A wire payload never spells absence as `null`: an explicit `null` on any slot but `default_value` fails the parse.

        Stated here, on the container every wire node arrives through, rather than on the node
        base: a node-level `mode="before"` validator cannot tell a raw wire mapping from the
        keyword arguments of a programmatic construction, and an engine building nodes with
        `title=None` and friends is the supported idiom. At this level the two are
        distinguishable — wire nodes arrive as raw mappings, programmatic ones as already-built
        models — so only the mappings are walked.
        """
        if not isinstance(data, dict):
            return data
        raw_form = cast("dict[str, Any]", data)
        raw_fields = raw_form.get("fields")
        if isinstance(raw_fields, list):
            for raw_field in cast("list[Any]", raw_fields):
                if isinstance(raw_field, dict):
                    raw_node = cast("dict[str, Any]", raw_field)
                    _check_no_explicit_absences(node=raw_node, position=f"Top-level {_raw_node_label(node=raw_node, fallback='field')}")
        return raw_form

    @model_validator(mode="after")
    def validate_top_level_placement(self) -> Self:
        """A top-level field states both `presence` and `gating`: pipe-slot facts are stated, never re-derived."""
        for field in self.fields:
            _check_pipe_slot_facts_stated(node=field, position=f"Top-level {field.node_label}")
        return self

    @model_validator(mode="after")
    def validate_required_restates_presence(self) -> Self:
        """A top-level field's `required` agrees with its marker: `required == (presence != "optional")`, exactly as the page derives it."""
        for field in self.fields:
            if field.presence is not None and field.required is field.presence.is_optional:
                msg = (
                    f"Top-level {field.node_label} states 'required: {str(field.required).lower()}' beside 'presence: {field.presence}': "
                    "on a top-level field, 'required' is derived as presence != 'optional'"
                )
                raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def validate_optional_never_gates(self) -> Self:
        """An optional slot never gates: the page derives `gating: false` for `Concept?` unconditionally, whatever the kind.

        Only this half of the gating derivation is enforced. On a non-optional field the answer
        also hangs on `kind` and `item_count`, and re-deriving it here is exactly what stating
        `gating` on the wire exists to spare consumers — a later language-level list minimum may
        change that half without touching this parser.
        """
        for field in self.fields:
            if field.presence is not None and field.presence.is_optional and field.gating:
                msg = (
                    f"Top-level {field.node_label} states 'gating: true' beside 'presence: optional': "
                    "an optional slot never gates — the run can always start without it"
                )
                raise ValueError(msg)
        return self


InputForm: TypeAlias = dict[str, PipeInputFormDescriptor]
"""The `input_form` artifact: namespaced `pipe_ref` (`domain_path.pipe_code`) → the pipe's input form.

The same key set as `pipe_io_contracts` — the descriptor is per pipe input, and that map's key
space is its natural address. The artifact arrives as an extension field of the validate report,
so a consumer parses it by declaring a typed field — `input_form: InputForm | None = None` on a
model extending the report — and pydantic parses the map and the discriminated union from that
plain annotation; no adapter machinery is involved.
"""
