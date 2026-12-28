"""Shared test data constants for unit tests."""

import json
from pathlib import Path
from typing import Any, ClassVar

from mthds.method_tree.file_entry import Base64FileEntry, FileEntry, HashFileEntry
from mthds.protocol.input_form import (
    AudioField,
    AudioItem,
    BooleanField,
    ContractFormat,
    DateField,
    DocumentField,
    DocumentItem,
    FileValuedItemBase,
    ImageField,
    ImageItem,
    InputFormField,
    ListField,
    NumberField,
    ObjectField,
    ObjectItem,
    TextField,
    TextItem,
    UnknownField,
)
from mthds.protocol.pipe_io_contracts import PresenceMarker


class ExecuteWireResponses:
    """`/v1/execute` 200 bodies: the shapes a compliant runner returns, and one it must not."""

    # The hosted pipelex-api runner's shape: the full PipeOutput dump, every stuff naming its
    # concept by its ref string, with per-stuff `stuff_code` / `stuff_name`, the working
    # memory's `absences`, pipe-output extras (`graph_spec`, `tokens_usages`,
    # `working_memory_raw`, assembly errors) and run-lifecycle extras at the top level. The key
    # set follows the blocking response conformance captured from the hosted plane; the values
    # are hand-built, the real capture being `tests/fixtures/hosted_run/`.
    HOSTED_FULL_DUMP: ClassVar[dict[str, Any]] = {
        "pipeline_run_id": "run_7f3a",
        "created_at": "2026-07-03T09:15:01.000000+00:00",
        "finished_at": "2026-07-03T09:15:07.000000+00:00",
        "state": "COMPLETED",
        "main_stuff_name": "extracted_entities",
        "pipe_output": {
            "pipeline_run_id": "run_7f3a",
            "working_memory": {
                "root": {
                    "text": {
                        "stuff_code": "a1b2c3d4",
                        "stuff_name": "text",
                        "concept": "native.Text",
                        "content": {"text": "Marie Curie joined the University of Paris in 1906."},
                    },
                    "extracted_entities": {
                        "stuff_code": "e5f6a7b8",
                        "stuff_name": "extracted_entities",
                        "concept": "extract_entities.ExtractedEntities",
                        "content": {"entities": [{"name": "Marie Curie", "kind": "person"}]},
                    },
                },
                "aliases": {"main_stuff": "extracted_entities"},
                "absences": {},
            },
            "working_memory_raw": {"root": {}, "aliases": {}},
            "graph_spec": {"nodes": [], "edges": []},
            "graph_assembly_error": None,
            "pipe_io_artifacts": None,
            "pipe_io_artifacts_error": None,
            "tokens_usages": [],
            "usage_assembly_error": None,
        },
    }

    # The reduced form this SDK's own serialization (`from_pipe_output`) emits: base fields only.
    REDUCED: ClassVar[dict[str, Any]] = {
        "pipeline_run_id": "run_7f3a",
        "pipe_output": {
            "pipeline_run_id": "run_7f3a",
            "working_memory": {
                "root": {
                    "extracted_entities": {
                        "concept": "extract_entities.ExtractedEntities",
                        "content": {"entities": [{"name": "Marie Curie", "kind": "person"}]},
                    },
                },
                "aliases": {"main_stuff": "extracted_entities"},
            },
        },
        "main_stuff_name": "extracted_entities",
    }

    # The reduced answer naming no run the client can read: every field has the route's shape, but the run id is empty.
    EMPTY_RUN_ID: ClassVar[dict[str, Any]] = {
        **REDUCED,
        "pipeline_run_id": "",
        "pipe_output": {**REDUCED["pipe_output"], "pipeline_run_id": ""},
    }

    # An output whose numbers a method wrote as floats, `10.0` among them: a caller reads them as
    # written, as `json.loads` does, never with the integral ones turned into integers.
    FLOAT_OUTPUT: ClassVar[dict[str, Any]] = {
        "pipeline_run_id": "run_7f3a",
        "pipe_output": {
            "pipeline_run_id": "run_7f3a",
            "working_memory": {
                "root": {
                    "quote": {
                        "concept": "pricing.Quote",
                        "content": {"price": 10.0, "discounts": [2.0, 2.5], "quantity": 3},
                    },
                },
                "aliases": {"main_stuff": "quote"},
            },
        },
        "main_stuff_name": "quote",
    }

    # What the hosted runner sent before the runtime stopped dumping the concept object onto the
    # wire, abridged from a body captured against api-dev on 2026-07-03: the concept's whole
    # definition riding the stuff in place of its ref. The standard names a stuff's concept by its
    # ref string, so this body is refused, at the `concept` of the stuff that carries the object.
    CONCEPT_OBJECT: ClassVar[dict[str, Any]] = {
        "pipeline_run_id": "run_7f3a",
        "pipe_output": {
            "pipeline_run_id": "run_7f3a",
            "working_memory": {
                "root": {
                    "extracted_entities": {
                        "stuff_code": "e5f6a7b8",
                        "stuff_name": "extracted_entities",
                        "concept": {
                            "code": "ExtractedEntities",
                            "domain_code": "extract_entities",
                            "description": "Entities extracted from a text",
                            "structure_class_name": "extract_entities__ExtractedEntities",
                            "refines": None,
                        },
                        "content": {"entities": [{"name": "Marie Curie", "kind": "person"}]},
                    },
                },
                "aliases": {"main_stuff": "extracted_entities"},
            },
        },
    }


class HostedRunCapture:
    """What the real hosted working memory in `tests/fixtures/hosted_run/` holds."""

    FILE_NAME: ClassVar[str] = "hosted-working-memory.json"

    # Every slot of the captured working memory, mapped to the concept ref it names. Between them
    # they cover a native concept, two domain concepts refining `Text` and a structured one, so a
    # narrower re-capture fails here rather than quietly testing less.
    EXPECTED_CONCEPT_REFS: ClassVar[dict[str, str]] = {
        "topic": "native.Text",
        "joke": "joke_judge.Joke",
        "verdict": "joke_judge.FunninessVerdict",
        "analysis": "joke_judge.JokeAnalysis",
    }
    MAIN_STUFF_SLOT: ClassVar[str] = "analysis"
    EXTENSION_FIELDS: ClassVar[frozenset[str]] = frozenset({"stuff_code", "stuff_name"})


class CliWorkingMemoryDumps:
    """Working memories as `pipelex run --working-memory-path` writes them, and two it must not."""

    # The runtime's `smart_dump()`: each stuff names its concept by its ref string beside its
    # `stuff_code` and `stuff_name`.
    REF_STRING: ClassVar[dict[str, Any]] = {
        "root": {
            "answer": {
                "stuff_code": "k3Rt9",
                "stuff_name": "answer",
                "concept": "answer.Answer",
                "content": {"text": "Because."},
            },
        },
        "aliases": {"main_stuff": "answer"},
    }

    # Each case is a malformed `answer` stuff, which the local runner refuses at its `concept`
    # rather than inventing a ref for it.
    MALFORMED_CONCEPT_CASES: ClassVar[list[tuple[str, dict[str, Any]]]] = [
        (
            "concept-object",
            {
                "stuff_code": "k3Rt9",
                "stuff_name": "answer",
                "concept": {"code": "Answer", "domain_code": "answer", "description": "An answer"},
                "content": {"text": "Because."},
            },
        ),
        (
            "concept-missing",
            {"stuff_code": "k3Rt9", "stuff_name": "answer", "content": {"text": "Because."}},
        ),
    ]


class ModelDeckWireBodies:
    """`GET /models` 200 bodies, among them one a runner of a later protocol minor may send."""

    # One entry per way a deck entry's `type` can read: a category this package knew before
    # `judgment`, `judgment` itself, the two categories protocol `2.1.0` adds, a category no
    # protocol version this package knows defines, and no category at all. The unknown value
    # stands for a later minor's category, so it is deliberately not a word any MTHDS settings
    # family uses today.
    MIXED_CATEGORIES: ClassVar[dict[str, Any]] = {
        "models": [
            {"name": "gpt-test", "type": "llm"},
            {"name": "judge-test", "type": "judgment"},
            {"name": "whisper-test", "type": "transcription"},
            {"name": "voice-test", "type": "speech_gen"},
            {"name": "video-test", "type": "video_gen"},
            {"name": "untyped-test"},
        ],
        "aliases": {"best": "gpt-test"},
    }


class InputFormWireNodes:
    """Hand-written field descriptors probing the closed shapes of `mthds.protocol.input_form`.

    They complement the engine-produced parity fixture in `tests/fixtures/protocol/`, which only
    shows conforming nodes: these state what a member the standard never defined, a slot of
    another kind, or a broken invariant looks like on the wire.
    """

    # Rejected at the parse.
    UNKNOWN_MEMBER: ClassVar[dict[str, Any]] = {"kind": "text", "name": "title", "required": True, "widget": "textarea"}
    SLOT_OF_ANOTHER_KIND: ClassVar[dict[str, Any]] = {"kind": "text", "name": "tone", "required": False, "choices": ["formal", "casual"]}
    UNKNOWN_KIND: ClassVar[dict[str, Any]] = {"kind": "slider", "name": "volume", "required": True}
    NUMBER_WITHOUT_INTEGER: ClassVar[dict[str, Any]] = {"kind": "number", "name": "count", "required": True}
    DATE_WITHOUT_DATETIME: ClassVar[dict[str, Any]] = {"kind": "date", "name": "released_on", "required": True}
    ENUM_WITHOUT_CHOICES: ClassVar[dict[str, Any]] = {"kind": "enum", "name": "tone", "required": True}
    OBJECT_WITHOUT_FIELDS: ClassVar[dict[str, Any]] = {"kind": "object", "name": "widget", "required": True}
    LIST_WITHOUT_ITEM: ClassVar[dict[str, Any]] = {"kind": "list", "name": "tags", "required": True}
    LIST_COUNT_OF_ONE: ClassVar[dict[str, Any]] = {
        "kind": "list",
        "name": "two",
        "required": True,
        "item": {"kind": "text", "required": True},
        "item_count": 1,
    }
    LIST_COUNT_WITH_OPTIONAL_ITEMS: ClassVar[dict[str, Any]] = {
        "kind": "list",
        "name": "two",
        "required": True,
        "presence": "plain",
        "gating": True,
        "item": {"kind": "text", "required": True},
        "item_count": 2,
        "optional_items": True,
    }
    OPTIONAL_LIST_WITH_OPTIONAL_ITEMS: ClassVar[dict[str, Any]] = {
        "kind": "list",
        "name": "tags",
        "required": False,
        "presence": "optional",
        "gating": False,
        "item": {"kind": "text", "required": True},
        "optional_items": True,
    }
    OPTIONAL_ITEMS_FALSE: ClassVar[dict[str, Any]] = {
        "kind": "list",
        "name": "tags",
        "required": True,
        "presence": "plain",
        "gating": False,
        "item": {"kind": "text", "required": True},
        "optional_items": False,
    }
    OPTIONAL_ITEMS_ON_ANOTHER_KIND: ClassVar[dict[str, Any]] = {
        "kind": "text",
        "name": "title",
        "required": True,
        "presence": "plain",
        "gating": True,
        "optional_items": True,
    }
    NESTED_OPTIONAL_ITEMS: ClassVar[dict[str, Any]] = {
        "kind": "object",
        "name": "widget",
        "required": True,
        "presence": "plain",
        "gating": True,
        "fields": [{"kind": "list", "name": "tags", "required": True, "item": {"kind": "text", "required": True}, "optional_items": True}],
    }
    ITEM_WITH_OPTIONAL_ITEMS: ClassVar[dict[str, Any]] = {
        "kind": "list",
        "name": "rows",
        "required": True,
        "presence": "plain",
        "gating": False,
        "item": {"kind": "list", "required": True, "item": {"kind": "text", "required": True}, "optional_items": True},
    }
    REQUIRED_WITH_DEFAULT: ClassVar[dict[str, Any]] = {"kind": "text", "name": "motto", "required": True, "default_value": "carpe diem"}
    HINT_VALUE_NOT_A_STRING: ClassVar[dict[str, Any]] = {"kind": "text", "name": "headline", "required": True, "hints": {"intent": 3}}
    NESTED_UNKNOWN_MEMBER: ClassVar[dict[str, Any]] = {
        "kind": "object",
        "name": "widget",
        "required": True,
        "fields": [{"kind": "text", "name": "title", "required": True, "placeholder": "Title"}],
    }
    NESTED_PRESENCE: ClassVar[dict[str, Any]] = {
        "kind": "object",
        "name": "widget",
        "required": True,
        "fields": [{"kind": "text", "name": "title", "required": True, "presence": "plain"}],
    }
    NESTED_GATING: ClassVar[dict[str, Any]] = {
        "kind": "object",
        "name": "widget",
        "required": True,
        "fields": [{"kind": "text", "name": "title", "required": True, "gating": False}],
    }
    ITEM_WITH_PRESENCE: ClassVar[dict[str, Any]] = {
        "kind": "list",
        "name": "tags",
        "required": True,
        "item": {"kind": "text", "required": True, "presence": "plain"},
    }
    TOP_LEVEL_WITHOUT_PRESENCE: ClassVar[dict[str, Any]] = {"kind": "text", "name": "title", "required": True, "gating": True}
    TOP_LEVEL_WITHOUT_GATING: ClassVar[dict[str, Any]] = {"kind": "text", "name": "title", "required": True, "presence": "plain"}
    TOP_LEVEL_OPTIONAL_YET_REQUIRED: ClassVar[dict[str, Any]] = {
        "kind": "text",
        "name": "title",
        "required": True,
        "presence": "optional",
        "gating": False,
    }
    TOP_LEVEL_PLAIN_YET_NOT_REQUIRED: ClassVar[dict[str, Any]] = {
        "kind": "text",
        "name": "title",
        "required": False,
        "presence": "plain",
        "gating": False,
    }
    TOP_LEVEL_OPTIONAL_YET_GATING: ClassVar[dict[str, Any]] = {
        "kind": "text",
        "name": "title",
        "required": False,
        "presence": "optional",
        "gating": True,
    }
    TITLE_EXPLICIT_NULL: ClassVar[dict[str, Any]] = {
        "kind": "text",
        "name": "title",
        "title": None,
        "required": True,
        "presence": "plain",
        "gating": True,
    }
    REFINES_EXPLICIT_NULL: ClassVar[dict[str, Any]] = {
        "kind": "text",
        "name": "title",
        "refines": None,
        "required": True,
        "presence": "plain",
        "gating": True,
    }
    ITEM_COUNT_NULL_ON_VARIABLE_LIST: ClassVar[dict[str, Any]] = {
        "kind": "list",
        "name": "tags",
        "required": True,
        "presence": "plain",
        "gating": False,
        "item": {"kind": "text", "required": True},
        "item_count": None,
    }
    NESTED_TITLE_EXPLICIT_NULL: ClassVar[dict[str, Any]] = {
        "kind": "object",
        "name": "widget",
        "required": True,
        "presence": "plain",
        "gating": True,
        "fields": [{"kind": "text", "name": "note", "title": None, "required": True}],
    }
    ITEM_TITLE_EXPLICIT_NULL: ClassVar[dict[str, Any]] = {
        "kind": "list",
        "name": "tags",
        "required": True,
        "presence": "plain",
        "gating": False,
        "item": {"kind": "text", "title": None, "required": True},
    }
    ITEM_WITH_NAME: ClassVar[dict[str, Any]] = {
        "kind": "list",
        "name": "tags",
        "required": True,
        "presence": "plain",
        "gating": False,
        "item": {"kind": "text", "name": "tags", "required": True},
    }
    TOP_LEVEL_WITHOUT_NAME: ClassVar[dict[str, Any]] = {"kind": "text", "required": True, "presence": "plain", "gating": True}
    NESTED_WITHOUT_NAME: ClassVar[dict[str, Any]] = {
        "kind": "object",
        "name": "widget",
        "required": True,
        "presence": "plain",
        "gating": True,
        "fields": [{"kind": "text", "required": True}],
    }
    DESCRIPTOR_UNKNOWN_MEMBER: ClassVar[dict[str, Any]] = {"fields": [], "layout": "two-column"}

    # Accepted, and what the accepted dump must look like.
    HINTS_CONTENT_LENIENT: ClassVar[dict[str, Any]] = {
        "kind": "text",
        "name": "quirk",
        "required": False,
        "presence": "optional",
        "gating": False,
        "hints": {"emphasis": "strong", "intent": "a-word-from-a-later-version"},
    }
    FALSY_SLOTS_STATED: ClassVar[dict[str, Any]] = {
        "kind": "number",
        "name": "price",
        "required": False,
        "presence": "optional",
        "gating": False,
        "integer": False,
    }
    ITEM_WITHOUT_NAME: ClassVar[dict[str, Any]] = {
        "kind": "list",
        "name": "tags",
        "concept_ref": "native.Text",
        "required": True,
        "presence": "plain",
        "gating": False,
        "item": {"kind": "prose", "concept_ref": "native.Text", "required": True},
    }
    LIST_WITH_GAPS: ClassVar[dict[str, Any]] = {
        "kind": "list",
        "name": "tags",
        "concept_ref": "native.Text",
        "required": True,
        "presence": "plain",
        "gating": False,
        "item": {"kind": "prose", "concept_ref": "native.Text", "required": True},
        "optional_items": True,
    }
    NUMBER_WITH_INTEGRAL_BOUNDS: ClassVar[dict[str, Any]] = {
        "kind": "number",
        "name": "stars",
        "required": False,
        "presence": "optional",
        "gating": False,
        "integer": True,
        "minimum": 1,
        "maximum": 5,
    }
    DEFAULT_VALUE_EXPLICIT_NULL: ClassVar[dict[str, Any]] = {
        "kind": "text",
        "name": "motto",
        "required": False,
        "presence": "optional",
        "gating": False,
        "default_value": None,
    }
    EMPTY_FORM: ClassVar[dict[str, Any]] = {"fields": []}


class ContractFactWireNodes:
    """Field descriptors carrying the 9.2.0 contract facts and choice options, as a producer states them on the wire.

    `INVOICE` and `TOLERANCE` are the two nodes the standard's own example reaches
    (`docs/spec/input-form-descriptor.md`, "Contract Facts on a Descriptor"), presence and gating as
    a top-level field states them; `VERDICT` is its "Choice Options on a Descriptor" example, nested.
    """

    INVOICE: ClassVar[dict[str, Any]] = {
        "kind": "object",
        "name": "invoice",
        "concept_ref": "billing.Invoice",
        "description": "An invoice to check",
        "required": True,
        "presence": "plain",
        "gating": True,
        "fields": [
            {
                "kind": "number",
                "name": "total",
                "description": "The total due",
                "required": False,
                "integer": False,
                "minimum": 0,
                "unit": "EUR",
                "aggregate": "sum",
            }
        ],
    }
    TOLERANCE: ClassVar[dict[str, Any]] = {
        "kind": "number",
        "name": "tolerance",
        "concept_ref": "native.Number",
        "description": "How far the total may drift, in per cent",
        "required": True,
        "presence": "plain",
        "gating": True,
        "integer": False,
        "minimum": 0,
        "maximum": 10,
        "unit": "percent",
        "examples": [2],
    }
    VERDICT: ClassVar[dict[str, Any]] = {
        "kind": "enum",
        "name": "verdict",
        "description": "What to do with the clause",
        "required": True,
        "choices": ["accept", "negotiate", "refuse"],
        "options": [
            {"value": "accept", "label": "Accept", "tone": "positive"},
            {"value": "negotiate", "label": "Negotiate", "tone": "caution", "description": "Acceptable once the wording changes"},
            {"value": "refuse", "label": "Refuse", "tone": "negative"},
        ],
        "hints": {"part": "verdict"},
    }
    TEXT_FACTS: ClassVar[dict[str, Any]] = {
        "kind": "text",
        "name": "po_ref",
        "required": True,
        "min_length": 0,
        "max_length": 9,
        "pattern": "^PO-[0-9]{6}$",
        "examples": ["PO-004211"],
    }
    PLURAL_SLOT: ClassVar[dict[str, Any]] = {
        "kind": "list",
        "name": "contacts",
        "concept_ref": "native.Text",
        "required": True,
        "presence": "plain",
        "gating": False,
        "item": {"kind": "text", "concept_ref": "native.Text", "required": True, "format": "email", "examples": ["ana@example.com"]},
    }

    # Each is refused at the parse wherever it sits, nested here, with the words its refusal carries.
    REFUSED: ClassVar[list[tuple[str, dict[str, Any], str]]] = [
        ("a format outside the language's set", {"kind": "text", "name": "phone", "required": True, "format": "phone"}, "format"),
        ("a negative length", {"kind": "text", "name": "code", "required": True, "max_length": -1}, "max_length"),
        ("a boolean length", {"kind": "text", "name": "code", "required": True, "min_length": True}, "A JSON integer is required"),
        ("a length written as a string", {"kind": "text", "name": "code", "required": True, "max_length": "3"}, "A JSON integer is required"),
        ("a fractional length", {"kind": "text", "name": "code", "required": True, "max_length": 2.5}, "A JSON integer is required"),
        (
            "an aggregate that is not sum or average",
            {"kind": "number", "name": "rate", "required": True, "integer": False, "aggregate": "median"},
            "aggregate",
        ),
        ("an empty unit", {"kind": "number", "name": "amount", "required": True, "integer": False, "unit": ""}, "unit"),
        ("unit on a text node", {"kind": "text", "name": "name", "required": True, "unit": "m"}, "unit"),
        ("aggregate on a text node", {"kind": "text", "name": "label", "required": True, "aggregate": "sum"}, "aggregate"),
        ("options on a text node", {"kind": "text", "name": "tier", "required": True, "options": [{"value": "a", "label": "A"}]}, "options"),
        ("an empty examples list", {"kind": "text", "name": "headline", "required": True, "examples": []}, "examples"),
        ("a boolean example", {"kind": "number", "name": "count", "required": True, "integer": True, "examples": [True]}, "examples"),
        ("an object example", {"kind": "text", "name": "headline", "required": True, "examples": [{"text": "Hi"}]}, "examples"),
        (
            "options not following choices",
            {"kind": "enum", "name": "tier", "required": True, "choices": ["a", "b"], "options": [{"value": "b", "label": "B"}, {"value": "a"}]},
            "one option per choice",
        ),
        (
            "fewer options than choices",
            {"kind": "enum", "name": "tier", "required": True, "choices": ["a", "b"], "options": [{"value": "a", "label": "A"}]},
            "one option per choice",
        ),
        (
            "options carrying no words",
            {"kind": "enum", "name": "tier", "required": True, "choices": ["a", "b"], "options": [{"value": "a"}, {"value": "b"}]},
            "carry no label, description or tone",
        ),
        (
            "a tone outside the closed set",
            {"kind": "enum", "name": "tier", "required": True, "choices": ["a"], "options": [{"value": "a", "tone": "green"}]},
            "tone",
        ),
        (
            "an unknown member on an option",
            {"kind": "enum", "name": "tier", "required": True, "choices": ["a"], "options": [{"value": "a", "color": "blue"}]},
            "color",
        ),
        (
            "an empty label",
            {"kind": "enum", "name": "tier", "required": True, "choices": ["a"], "options": [{"value": "a", "label": ""}]},
            "label",
        ),
        (
            "an explicit null on an option",
            {"kind": "enum", "name": "tier", "required": True, "choices": ["a"], "options": [{"value": "a", "label": "A", "tone": None}]},
            "tone: null",
        ),
    ]


class FileFormatWireNodes:
    """Field descriptors carrying the 11.2.0 `file_formats` slot, as a producer states it on the wire.

    `NDA_SLOT` and `NDA_SLOT_INHERITED` are the standard's own example (`docs/spec/input-form-descriptor.md`,
    "Contract Facts on a Descriptor"): a slot typed by `legal.Nda`, which refines `native.Document` and
    declares `["pdf", "docx"]`, with its own `["docx"]` and without it.
    """

    NDA_SLOT: ClassVar[dict[str, Any]] = {
        "kind": "document",
        "name": "nda",
        "concept_ref": "legal.Nda",
        "refines": ["native.Document"],
        "required": True,
        "presence": "plain",
        "gating": True,
        "file_formats": ["docx"],
    }
    NDA_SLOT_INHERITED: ClassVar[dict[str, Any]] = {
        "kind": "document",
        "name": "nda",
        "concept_ref": "legal.Nda",
        "refines": ["native.Document"],
        "required": True,
        "presence": "plain",
        "gating": True,
        "file_formats": ["pdf", "docx"],
    }
    CLAIM_FORM_SLOT: ClassVar[dict[str, Any]] = {
        "kind": "document",
        "name": "claim_form",
        "concept_ref": "claims.ClaimForm",
        "refines": ["native.Document"],
        "required": True,
        "presence": "plain",
        "gating": True,
        "file_formats": ["pdf", "jpeg"],
        "hints": {"intent": "scan"},
    }
    # Each is refused at the parse as a top-level field, with the words its refusal carries.
    REFUSED: ClassVar[list[tuple[str, dict[str, Any], str]]] = [
        ("an empty list", {"kind": "document", "file_formats": []}, "at least 1 item"),
        ("a token listed twice", {"kind": "document", "file_formats": ["pdf", "pdf"]}, "list a token twice"),
        ("a token outside the table", {"kind": "document", "file_formats": ["rtf"]}, "file_formats"),
        ("a token spelled in capitals", {"kind": "document", "file_formats": ["PDF"]}, "file_formats"),
        ("a media type in place of a token", {"kind": "document", "file_formats": ["application/pdf"]}, "file_formats"),
        (
            "an audio format on a document",
            {"kind": "document", "file_formats": ["pdf", "mp3"]},
            r"\['mp3'\], which a site of the file class 'document' does not take",
        ),
        (
            "a document format on an image",
            {"kind": "image", "file_formats": ["png", "pdf"]},
            r"\['pdf'\], which a site of the file class 'image' does not take",
        ),
        (
            "an image format on an audio",
            {"kind": "audio", "file_formats": ["png"]},
            r"\['png'\], which a site of the file class 'audio' does not take",
        ),
        ("file formats on a text node", {"kind": "text", "file_formats": ["txt"]}, "file_formats"),
        ("file formats on a list node", {"kind": "list", "item": {"kind": "document", "required": True}, "file_formats": ["pdf"]}, "file_formats"),
        ("an explicit null", {"kind": "document", "file_formats": None}, "file_formats: null"),
    ]

    # The tokens each file node's generated schema offers, in table order: a document node takes the
    # document formats and the image formats, an image node the image formats, an audio node the audio formats.
    DOCUMENT_TOKENS: ClassVar[list[str]] = ["pdf", "docx", "xlsx", "pptx", "csv", "txt", "md", "html", "png", "jpeg", "webp", "gif", "svg"]
    IMAGE_TOKENS: ClassVar[list[str]] = ["png", "jpeg", "webp", "gif", "svg"]
    AUDIO_TOKENS: ClassVar[list[str]] = ["mp3", "wav", "m4a", "ogg"]
    SCHEMA_TOKENS: ClassVar[list[tuple[type[FileValuedItemBase], list[str]]]] = [
        (DocumentItem, DOCUMENT_TOKENS),
        (DocumentField, DOCUMENT_TOKENS),
        (ImageItem, IMAGE_TOKENS),
        (ImageField, IMAGE_TOKENS),
        (AudioItem, AUDIO_TOKENS),
        (AudioField, AUDIO_TOKENS),
    ]


class StoredNativeContractCases:
    """The natives a run may store, as the corpus's `scaffold_stored_natives` pipe captures them.

    Each input slot maps to the field holding its inline value; beside it, the contract's
    `json_schema` states a stored value's fields, and none of them is required.
    """

    PIPE_REF: ClassVar[str] = "input_semantics_scaffold.scaffold_stored_natives"
    STORED_VALUE_FIELDS: ClassVar[tuple[str, ...]] = ("url", "size", "mime_type", "preview")
    VALUE_FIELD_BY_SLOT: ClassVar[dict[str, str]] = {
        "markdown_in": "text",
        "webpage_in": "inner_html",
        "payload_in": "json_obj",
        "memo_in": "text",
    }
    VALUE_FIELD_BY_NATIVE: ClassVar[dict[str, str]] = {
        "native.Text": "text",
        "native.Markdown": "text",
        "native.Html": "inner_html",
        "native.JSON": "json_obj",
    }


def with_output_presence(captured_contracts: dict[str, Any]) -> dict[str, Any]:
    """The captured pipe I/O contracts with each output's `presence` added.

    The engine that made the capture did not write the member, which MTHDS standard `13.0.0` requires,
    and it knew no `??`, so `optional` decides it. `test_the_capture_states_no_output_presence` fails
    once a capture states the member, and this function then goes.
    """
    completed: dict[str, Any] = {}
    for pipe_ref, entry in captured_contracts.items():
        presence = "optional" if entry["output"]["optional"] else "plain"
        completed[pipe_ref] = {**entry, "output": {**entry["output"], "presence": presence}}
    return completed


class PipeIOContractWireNodes:
    """Hand-written contract entries probing the closed shapes of `mthds.protocol.pipe_io_contracts`."""

    # A `native.Text` payload as the standard pins it from 9.0.0: the inline `text` or a stored value's
    # `url`, neither required. The contract models treat `json_schema` as opaque, so only realism rides
    # on it.
    _TEXT_SCHEMA: ClassVar[dict[str, Any]] = {"type": "object", "properties": {"text": {"type": "string"}, "url": {"type": "string"}}}
    _OUTPUT: ClassVar[dict[str, Any]] = {
        "concept_ref": "legal.Summary",
        "multiplicity": "single",
        "item_count": None,
        "presence": "plain",
        "optional": False,
        "json_schema": _TEXT_SCHEMA,
    }

    # Rejected at the parse.
    INPUT_UNKNOWN_MEMBER: ClassVar[dict[str, Any]] = {
        "concept_ref": "native.Text",
        "presence": "plain",
        "multiplicity": "single",
        "item_count": None,
        "json_schema": _TEXT_SCHEMA,
        "label": "Instructions",
    }
    INPUT_ITEM_COUNT_MISSING: ClassVar[dict[str, Any]] = {
        "concept_ref": "native.Text",
        "presence": "plain",
        "multiplicity": "single",
        "json_schema": _TEXT_SCHEMA,
    }
    INPUT_FIXED_WITHOUT_COUNT: ClassVar[dict[str, Any]] = {
        "concept_ref": "legal.Clause",
        "presence": "plain",
        "multiplicity": "fixed",
        "item_count": None,
        "json_schema": {"type": "array", "items": _TEXT_SCHEMA},
    }
    INPUT_SINGLE_WITH_COUNT: ClassVar[dict[str, Any]] = {
        "concept_ref": "legal.Clause",
        "presence": "plain",
        "multiplicity": "single",
        "item_count": 2,
        "json_schema": _TEXT_SCHEMA,
    }
    INPUT_FIXED_COUNT_OF_ONE: ClassVar[dict[str, Any]] = {
        "concept_ref": "legal.Clause",
        "presence": "plain",
        "multiplicity": "fixed",
        "item_count": 1,
        "json_schema": {"type": "array", "items": _TEXT_SCHEMA, "minItems": 1, "maxItems": 1},
    }
    INPUT_UNKNOWN_PRESENCE: ClassVar[dict[str, Any]] = {
        "concept_ref": "native.Text",
        "presence": "required",
        "multiplicity": "single",
        "item_count": None,
        "json_schema": _TEXT_SCHEMA,
    }
    INPUT_TOLERANT: ClassVar[dict[str, Any]] = {
        "concept_ref": "native.Text",
        "presence": "tolerant",
        "multiplicity": "single",
        "item_count": None,
        "json_schema": _TEXT_SCHEMA,
    }
    INPUT_VARIABLE_OPTIONAL: ClassVar[dict[str, Any]] = {
        "concept_ref": "legal.Clause",
        "presence": "optional",
        "multiplicity": "variable",
        "item_count": None,
        "json_schema": {"type": "array", "items": _TEXT_SCHEMA},
    }
    INPUT_FIXED_FORCED: ClassVar[dict[str, Any]] = {
        "concept_ref": "legal.Clause",
        "presence": "force",
        "multiplicity": "fixed",
        "item_count": 3,
        "json_schema": {"type": "array", "items": _TEXT_SCHEMA, "minItems": 3, "maxItems": 3},
    }
    INPUT_SINGLE_WITH_OPTIONAL_ITEMS: ClassVar[dict[str, Any]] = {**INPUT_TOLERANT, "presence": "plain", "optional_items": True}
    INPUT_FIXED_WITH_OPTIONAL_ITEMS: ClassVar[dict[str, Any]] = {**INPUT_FIXED_FORCED, "presence": "plain", "optional_items": True}
    INPUT_VARIABLE_OPTIONAL_WITH_OPTIONAL_ITEMS: ClassVar[dict[str, Any]] = {**INPUT_VARIABLE_OPTIONAL, "optional_items": True}
    INPUT_OPTIONAL_ITEMS_NULL: ClassVar[dict[str, Any]] = {**INPUT_VARIABLE_OPTIONAL, "presence": "plain", "optional_items": None}
    OUTPUT_UNKNOWN_MEMBER: ClassVar[dict[str, Any]] = {**_OUTPUT, "gating": False}
    OUTPUT_WITHOUT_PRESENCE: ClassVar[dict[str, Any]] = {key: value for key, value in _OUTPUT.items() if key != "presence"}
    OUTPUT_WITHOUT_OPTIONAL: ClassVar[dict[str, Any]] = {key: value for key, value in _OUTPUT.items() if key != "optional"}
    OUTPUT_FORCED: ClassVar[dict[str, Any]] = {**_OUTPUT, "presence": "force"}
    OUTPUT_PLAIN_AND_OPTIONAL: ClassVar[dict[str, Any]] = {**_OUTPUT, "optional": True}
    OUTPUT_OPTIONAL_DENIED: ClassVar[dict[str, Any]] = {**_OUTPUT, "presence": "optional"}
    OUTPUT_TOLERANT_AND_NOT_OPTIONAL: ClassVar[dict[str, Any]] = {**_OUTPUT, "presence": "tolerant"}
    OUTPUT_VARIABLE_TOLERANT: ClassVar[dict[str, Any]] = {**_OUTPUT, "multiplicity": "variable", "presence": "tolerant", "optional": True}

    OUTPUT_WITHOUT_SCHEMA: ClassVar[dict[str, Any]] = {k: v for k, v in _OUTPUT.items() if k != "json_schema"}
    """An output stating no payload schema. Omitted members fail the parse like unknown ones do:
    the schema is required precisely so a consumer never has to infer a payload's shape from the
    payload."""
    OUTPUT_ITEM_COUNT_MISSING: ClassVar[dict[str, Any]] = {key: value for key, value in _OUTPUT.items() if key != "item_count"}
    OUTPUT_FIXED_WITHOUT_COUNT: ClassVar[dict[str, Any]] = {**_OUTPUT, "multiplicity": "fixed"}
    OUTPUT_SINGLE_WITH_OPTIONAL_ITEMS: ClassVar[dict[str, Any]] = {**_OUTPUT, "optional_items": True}
    OUTPUT_FIXED_WITH_OPTIONAL_ITEMS: ClassVar[dict[str, Any]] = {**_OUTPUT, "multiplicity": "fixed", "item_count": 3, "optional_items": True}
    OUTPUT_VARIABLE_OPTIONAL_WITH_OPTIONAL_ITEMS: ClassVar[dict[str, Any]] = {
        **_OUTPUT,
        "multiplicity": "variable",
        "presence": "optional",
        "optional": True,
        "optional_items": True,
    }
    OUTPUT_OPTIONAL_ITEMS_NOT_A_BOOLEAN: ClassVar[dict[str, Any]] = {**_OUTPUT, "multiplicity": "variable", "optional_items": 1}
    OUTPUT_FIXED_OPTIONAL: ClassVar[dict[str, Any]] = {
        "concept_ref": "legal.Clause",
        "multiplicity": "fixed",
        "item_count": 3,
        "presence": "optional",
        "optional": True,
        "json_schema": _TEXT_SCHEMA,
    }
    ENTRY_WITHOUT_INPUTS: ClassVar[dict[str, Any]] = {"output": _OUTPUT}
    ENTRY_UNKNOWN_MEMBER: ClassVar[dict[str, Any]] = {"inputs": {}, "output": _OUTPUT, "description": "Summarize a contract"}

    # Accepted.
    ENTRY_WITHOUT_DECLARED_INPUTS: ClassVar[dict[str, Any]] = {"inputs": {}, "output": _OUTPUT}
    # The page's own example of an input authored `legal.Clause?[]`.
    INPUT_LIST_WITH_GAPS: ClassVar[dict[str, Any]] = {
        "concept_ref": "legal.Clause",
        "presence": "plain",
        "multiplicity": "variable",
        "item_count": None,
        "optional_items": True,
        "json_schema": {
            "type": "array",
            "items": {
                "anyOf": [
                    {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]},
                    {
                        "type": "object",
                        "properties": {
                            "_absent": {"const": True},
                            "variable_name": {"type": "string"},
                            "kind": {"type": "string"},
                            "reason": {"type": "string"},
                        },
                        "required": ["_absent", "variable_name", "kind", "reason"],
                    },
                ]
            },
        },
    }
    OUTPUT_LIST_WITH_GAPS: ClassVar[dict[str, Any]] = {**_OUTPUT, "multiplicity": "variable", "optional_items": True}
    OUTPUT_SINGLE_TOLERANT: ClassVar[dict[str, Any]] = {**_OUTPUT, "presence": "tolerant", "optional": True}
    OUTPUT_SINGLE_OPTIONAL: ClassVar[dict[str, Any]] = {
        "concept_ref": "legal.Clause",
        "multiplicity": "single",
        "item_count": None,
        "presence": "optional",
        "optional": True,
        "json_schema": _TEXT_SCHEMA,
    }


class TomlEmitterCases:
    """One case per rule the deterministic TOML emitter states, as `(topic, input…, expected bytes)`."""

    TABLE_LAYOUT: ClassVar[list[tuple[str, dict[str, Any], str]]] = [
        (
            "scalars come before tables, each half in authored order, one blank line before every header",
            {"alpha": "a", "obj": {"beta": 1, "nested": {"gamma": True}}, "zeta": 2},
            'alpha = "a"\nzeta = 2\n\n[obj]\nbeta = 1\n\n[obj.nested]\ngamma = true\n',
        ),
        (
            "a table whose members are all tables states no header: its children carry the dotted path",
            {"outer": {"inner": {"leaf": 1}}},
            "[outer.inner]\nleaf = 1\n",
        ),
        (
            "an empty table is not a super table — it has no child to carry its path, so it states its header",
            {"first": {"alpha": 1}, "empty": {}},
            "[first]\nalpha = 1\n\n[empty]\n",
        ),
        (
            "a non-empty list of mappings is an array of tables: one header per element",
            {"items": [{"alpha": 1}, {"alpha": 2}]},
            "[[items]]\nalpha = 1\n\n[[items]]\nalpha = 2\n",
        ),
        (
            (
                "an array-of-tables element always states its header, even with nothing but tables inside — "
                "and takes its blank line, where tomlkit, which rendered the corpus, omits it (L-260831-4031a7)"
            ),
            {"outer": [{"inner": {"leaf": 1}}]},
            "[[outer]]\n\n[outer.inner]\nleaf = 1\n",
        ),
        (
            "a list of scalars, an empty list and a mixed list are inline arrays, not arrays of tables",
            {"tags": ["one", "two"], "none": [], "mixed": [{"alpha": 1}, 2]},
            'tags = ["one", "two"]\nnone = []\nmixed = [{alpha = 1}, 2]\n',
        ),
        (
            "TOML has no null: a None keeps its key and takes an empty string, at every depth",
            {"missing": None, "obj": {"also": None}},
            'missing = ""\n\n[obj]\nalso = ""\n',
        ),
        (
            "a key TOML cannot spell bare is quoted, in a header path as much as on a line",
            {"a.b": 1, "with space": {"": 2}, "ok-1": 3},
            '"a.b" = 1\nok-1 = 3\n\n["with space"]\n"" = 2\n',
        ),
        (
            "a basic string takes the compact escapes, and any other control character its code point",
            {"text": 'quote " slash \\ break \n tab \t control \x01 accent é'},
            'text = "quote \\" slash \\\\ break \\n tab \\t control \\u0001 accent é"\n',
        ),
        (
            "numbers and booleans keep their own spelling: an integer bare, a float with its point",
            {"count": 0, "price": 0.0, "ratio": 1.5, "negative": -7, "enabled": False, "disabled": True},
            "count = 0\nprice = 0.0\nratio = 1.5\nnegative = -7\nenabled = false\ndisabled = true\n",
        ),
    ]

    INLINE_LAYOUT: ClassVar[list[tuple[str, dict[str, Any], dict[str, str], str]]] = [
        (
            "every value stays at the top level, and a key with a comment takes it on the line above",
            {"note": "text_value", "widget": {"label": "x"}},
            {"note": "concept: native.Text"},
            '# concept: native.Text\nnote = "text_value"\nwidget = {label = "x"}\n',
        ),
        (
            "structure nests as inline tables and inline arrays, however deep, and empty ones stay visible",
            {"deep": {"inner": {"items": [{}, {"alpha": 1}]}}, "empty": {}},
            {},
            "deep = {inner = {items = [{}, {alpha = 1}]}}\nempty = {}\n",
        ),
        (
            "a comment for a key the template does not hold is ignored, and an empty one takes no line",
            {"alpha": 1},
            {"alpha": "", "beta": "concept: never.Rendered"},
            "alpha = 1\n",
        ),
        (
            "authored order is what survives — the reason a compact template is laid out inline at all",
            {"structured": {"alpha": 1}, "scalar": "z"},
            {},
            'structured = {alpha = 1}\nscalar = "z"\n',
        ),
    ]

    UNSPELLABLE_VALUES: ClassVar[list[Any]] = [object(), {1, 2}, b"bytes"]

    # A comment is the one text that reaches the document unquoted, so a line terminator inside it
    # ends the comment instead of corrupting it, and turns what follows into live TOML.
    UNSPELLABLE_COMMENTS: ClassVar[list[str]] = [
        "concept: native.Text\nrogue = 1",
        "concept: native.Text\rrogue = 1",
        "concept: native.Text\x00",
    ]


class SlotSignatureCases:
    """One top-level slot per io-ref notation the compact TOML `# concept: …` comment has to rebuild."""

    SIGNATURES: ClassVar[list[tuple[str, InputFormField, str]]] = [
        (
            "an unmarked single slot is its bare concept reference",
            TextField(name="note", concept_ref="native.Text", required=True, presence=PresenceMarker.PLAIN, gating=True),
            "native.Text",
        ),
        (
            "the force assertion is kept, not flattened into the plain marker it requires the same of",
            TextField(name="forced", concept_ref="native.Text", required=True, presence=PresenceMarker.FORCE, gating=True),
            "native.Text!",
        ),
        (
            "an optional slot carries its marker, and never gates",
            TextField(name="maybe", concept_ref="native.Text", required=False, presence=PresenceMarker.OPTIONAL, gating=False),
            "native.Text?",
        ),
        (
            "a variable-length list takes empty brackets — the element concept is what is named",
            ListField(
                name="many",
                concept_ref="input_semantics.Thing",
                required=True,
                presence=PresenceMarker.PLAIN,
                gating=False,
                item=TextItem(concept_ref="input_semantics.Thing", required=True),
            ),
            "input_semantics.Thing[]",
        ),
        (
            "a list whose items may be absent carries its marker before the brackets",
            ListField(
                name="gappy",
                concept_ref="input_semantics.Thing",
                required=True,
                presence=PresenceMarker.PLAIN,
                gating=False,
                item=TextItem(concept_ref="input_semantics.Thing", required=True),
                optional_items=True,
            ),
            "input_semantics.Thing?[]",
        ),
        (
            "a fixed-count list states its count",
            ListField(
                name="two",
                concept_ref="input_semantics.Thing",
                required=True,
                presence=PresenceMarker.PLAIN,
                gating=True,
                item=TextItem(concept_ref="input_semantics.Thing", required=True),
                item_count=2,
            ),
            "input_semantics.Thing[2]",
        ),
    ]


class CompactSlotCases:
    """Top-level slots whose projection rule is stated by name, each a slot a method may author.

    Some the shared fixture corpus holds no example of; others it captures too, and stating the rule
    here makes a regression fail by name rather than as a wall of differing bytes.

    The corpus captures no plural native slot at all, and the envelope rule is decided per element:
    what an input shaper is handed at a plural slot is one element at a time. `native.Date` is the
    case that makes it visible — the optional `time` beside its required `date` makes its payload an
    object, which is why a single one keeps its `{concept, content}` envelope.
    """

    DATE_PAYLOAD: ClassVar[list[InputFormField]] = [
        DateField(name="date", required=True, datetime=False),
        TextField(name="time", required=False, format=ContractFormat.TIME),
    ]

    ENVELOPE_RETENTION: ClassVar[list[tuple[str, InputFormField, bool]]] = [
        (
            "a single object-shaped native keeps its envelope: a bare date object is not re-shapable",
            ObjectField(name="date_in", concept_ref="native.Date", required=True, presence=PresenceMarker.PLAIN, gating=True, fields=DATE_PAYLOAD),
            True,
        ),
        (
            "a list of that same native keeps it too — the question is the element's, never the list's",
            ListField(
                name="dates_in",
                concept_ref="native.Date",
                required=True,
                presence=PresenceMarker.PLAIN,
                gating=False,
                item=ObjectItem(concept_ref="native.Date", required=True, fields=DATE_PAYLOAD),
            ),
            True,
        ),
        (
            "a list of an out-of-matrix native keeps it, exactly as the single does",
            ListField(
                name="htmls_in",
                concept_ref="native.Html",
                required=True,
                presence=PresenceMarker.PLAIN,
                gating=False,
                item=ObjectItem(concept_ref="native.Html", required=True, fields=[TextField(name="inner_html", required=True)]),
            ),
            True,
        ),
        (
            "a list of a scalar native does not: a bare URL per element is what a shaper takes back",
            ListField(
                name="images_in",
                concept_ref="native.Image",
                required=True,
                presence=PresenceMarker.PLAIN,
                gating=False,
                item=ImageItem(concept_ref="native.Image", required=True),
            ),
            False,
        ),
        (
            "a list over an authored concept does not: it names no native to be unbuildable as",
            ListField(
                name="gadgets_in",
                concept_ref="probe.Gadget",
                required=True,
                presence=PresenceMarker.PLAIN,
                gating=False,
                item=ObjectItem(concept_ref="probe.Gadget", required=True, fields=[TextField(name="label", required=True)]),
            ),
            False,
        ),
    ]

    # The verdict natives the standard pinned at 5.0.0, with their fields as the input-form descriptor
    # states them: a `dict` member is `unknown`, and `integer` is a `number` with `integer: true`.
    CHOICE_PAYLOAD: ClassVar[list[InputFormField]] = [
        TextField(name="choice", required=True),
        NumberField(name="confidence", required=False, integer=False),
        UnknownField(name="probabilities", required=False),
    ]
    RATING_PAYLOAD: ClassVar[list[InputFormField]] = [
        NumberField(name="level", required=True, integer=True),
        TextField(name="label", required=False),
        NumberField(name="confidence", required=False, integer=False),
        UnknownField(name="probabilities", required=False),
        NumberField(name="position", required=False, integer=False),
    ]

    # Each case carries the compact slot it projects to, so a `YesNo` that regressed to
    # `{"yes_no": false}` fails here rather than only in the byte-parity corpus.
    VERDICT_NATIVES: ClassVar[list[tuple[str, InputFormField, bool, Any]]] = [
        (
            "a Choice keeps its envelope: a bare option key would read exactly as a Text does",
            ObjectField(
                name="choice_in", concept_ref="native.Choice", required=True, presence=PresenceMarker.PLAIN, gating=True, fields=CHOICE_PAYLOAD
            ),
            True,
            {"concept": "native.Choice", "content": {"choice": "choice_value", "confidence": 0.0, "probabilities": {}}},
        ),
        (
            "a Rating keeps it too: a bare level would read exactly as a Number does",
            ObjectField(
                name="rating_in", concept_ref="native.Rating", required=True, presence=PresenceMarker.PLAIN, gating=True, fields=RATING_PAYLOAD
            ),
            True,
            {"concept": "native.Rating", "content": {"level": 0, "label": "label_value", "confidence": 0.0, "probabilities": {}, "position": 0.0}},
        ),
        (
            "a YesNo does not: its input is a boolean, its probability being what a judging model reports",
            BooleanField(name="yes_no_in", concept_ref="native.YesNo", required=True, presence=PresenceMarker.PLAIN, gating=True),
            False,
            False,
        ),
    ]

    # `native.JSON` and a concept refining it, as the input-form descriptor states them: an object
    # holding one `unknown` `json_obj`. The stored-value fields its pinned blueprint also carries
    # (`url`, `size`, `mime_type`, `preview`) are absent, because the descriptor leaves them out.
    JSON_PAYLOAD: ClassVar[list[InputFormField]] = [UnknownField(name="json_obj", required=True)]

    # Each case carries the compact slot it projects to: the bare object a shaper reads literally at
    # a `JSON` position, never the `{concept, content}` envelope nor a `{"json_obj": …}` mapping.
    JSON_SLOTS: ClassVar[list[tuple[str, InputFormField, Any]]] = [
        (
            "a JSON slot unwraps to the object itself",
            ObjectField(name="json_in", concept_ref="native.JSON", required=True, presence=PresenceMarker.PLAIN, gating=True, fields=JSON_PAYLOAD),
            {},
        ),
        (
            "a concept refining JSON unwraps the same way, read through its refines chain",
            ObjectField(
                name="payload_in",
                concept_ref="scaffold.Payload",
                refines=["native.JSON"],
                required=True,
                presence=PresenceMarker.PLAIN,
                gating=True,
                fields=JSON_PAYLOAD,
            ),
            {},
        ),
        (
            "a list of JSON unwraps each element: the question is the element's, never the list's",
            ListField(
                name="jsons_in",
                concept_ref="native.JSON",
                required=True,
                presence=PresenceMarker.PLAIN,
                gating=False,
                item=ObjectItem(concept_ref="native.JSON", required=True, fields=JSON_PAYLOAD),
            ),
            [{}],
        ),
    ]

    FIXED_COUNT_SLOT: ClassVar[ListField] = ListField(
        name="two",
        concept_ref="probe.Gadget",
        required=True,
        presence=PresenceMarker.PLAIN,
        gating=True,
        item_count=1_000_000,
        item=ObjectItem(concept_ref="probe.Gadget", required=True, fields=[TextField(name="label", required=True)]),
    )
    NESTED_FIXED_COUNT_SLOT: ClassVar[ObjectField] = ObjectField(
        name="gadget",
        concept_ref="probe.Gadget",
        required=True,
        presence=PresenceMarker.PLAIN,
        gating=True,
        fields=[ListField(name="tags", required=True, item_count=1_000_000, item=TextItem(required=True))],
    )


class AudioFormCases:
    """An input form holding the `audio` kind of MTHDS standard `10.0.0`, as a producer states it on the wire.

    The shared fixture corpus in `tests/fixtures/protocol/` captures a native `Audio` slot, single
    and in a list, beside a `Transcript`. This form states the kind by hand at the positions the
    capture does not reach as well: a native `Audio` slot, an optional concept refining it, a
    variable list of them, an `audio` node nested in a structure, and a `Transcript` slot, which is
    an `object` and never an `audio` node. Each node carries only the slots the page defines for its kind.
    """

    TRANSCRIPT_SEGMENT_FIELDS: ClassVar[list[dict[str, Any]]] = [
        {"kind": "text", "name": "text", "required": True},
        {"kind": "text", "name": "speaker", "required": False},
        {"kind": "number", "name": "start_seconds", "required": False, "integer": False, "minimum": 0},
        {"kind": "number", "name": "end_seconds", "required": False, "integer": False, "minimum": 0},
    ]

    DESCRIPTOR: ClassVar[dict[str, Any]] = {
        "fields": [
            {"kind": "audio", "name": "recording", "concept_ref": "native.Audio", "required": True, "presence": "plain", "gating": True},
            {
                "kind": "audio",
                "name": "interview",
                "concept_ref": "meetings.Interview",
                "refines": ["native.Audio"],
                "description": "The recorded interview",
                "required": False,
                "presence": "optional",
                "gating": False,
            },
            {
                "kind": "list",
                "name": "clips",
                "concept_ref": "native.Audio",
                "required": True,
                "presence": "plain",
                "gating": False,
                "item": {"kind": "audio", "concept_ref": "native.Audio", "required": True},
            },
            {
                "kind": "object",
                "name": "episode",
                "concept_ref": "podcast.Episode",
                "required": True,
                "presence": "plain",
                "gating": True,
                "fields": [
                    {"kind": "text", "name": "title", "required": True},
                    {"kind": "audio", "name": "soundtrack", "concept_ref": "native.Audio", "required": False},
                ],
            },
            {
                "kind": "object",
                "name": "transcript",
                "concept_ref": "native.Transcript",
                "required": True,
                "presence": "plain",
                "gating": True,
                "fields": [
                    {"kind": "text", "name": "text", "required": True},
                    {
                        "kind": "list",
                        "name": "segments",
                        "concept_ref": "native.TranscriptSegment",
                        "required": True,
                        "item": {"kind": "object", "concept_ref": "native.TranscriptSegment", "required": True, "fields": TRANSCRIPT_SEGMENT_FIELDS},
                    },
                    {"kind": "text", "name": "language", "required": False},
                    {"kind": "number", "name": "duration_seconds", "required": False, "integer": False, "minimum": 0},
                ],
            },
        ]
    }

    # A slot the page defines for another kind, or none at all, stated on an `audio` node: an enum's
    # choices, an accept-list of mime types and a number's integer flag. An `audio` node's one
    # accept-list is `file_formats`, of format tokens; what the value is rides `concept_ref`.
    FOREIGN_SLOTS: ClassVar[list[tuple[str, dict[str, Any]]]] = [
        ("an enum's choices", {"choices": ["mp3", "wav"]}),
        ("an accept-list of mime types", {"accept": ["audio/mpeg"]}),
        ("a number's integer flag", {"integer": False}),
    ]

    # An audio slot is a file leaf like an image or a document: its compact form is the bare URL, a
    # nested one keeps the `{url}` mapping it sits in, and the `Transcript` slot keeps its envelope,
    # as every object-shaped native does.
    URL_PLACEHOLDER: ClassVar[str] = "https://mock.invalid/url"
    TRANSCRIPT_CONTENT: ClassVar[dict[str, Any]] = {
        "text": "text_value",
        "segments": [{"text": "text_value", "speaker": "speaker_value", "start_seconds": 0.0, "end_seconds": 0.0}],
        "language": "language_value",
        "duration_seconds": 0.0,
    }
    COMPACT_TEMPLATE: ClassVar[dict[str, Any]] = {
        "recording": URL_PLACEHOLDER,
        "interview": URL_PLACEHOLDER,
        "clips": [URL_PLACEHOLDER],
        "episode": {"title": "title_value", "soundtrack": {"url": URL_PLACEHOLDER}},
        "transcript": {"concept": "native.Transcript", "content": TRANSCRIPT_CONTENT},
    }
    EXPLICIT_TEMPLATE: ClassVar[dict[str, Any]] = {
        "recording": {"concept": "native.Audio", "content": {"url": URL_PLACEHOLDER}},
        "interview": {"concept": "meetings.Interview", "content": {"url": URL_PLACEHOLDER}},
        "clips": {"concept": "native.Audio", "content": [{"url": URL_PLACEHOLDER}]},
        "episode": {"concept": "podcast.Episode", "content": {"title": "title_value", "soundtrack": {"url": URL_PLACEHOLDER}}},
        "transcript": {"concept": "native.Transcript", "content": TRANSCRIPT_CONTENT},
    }
    COMPACT_TOML: ClassVar[str] = (
        "# concept: native.Audio\n"
        'recording = "https://mock.invalid/url"\n'
        "# concept: meetings.Interview?\n"
        'interview = "https://mock.invalid/url"\n'
        "# concept: native.Audio[]\n"
        'clips = ["https://mock.invalid/url"]\n'
        "# concept: podcast.Episode\n"
        'episode = {title = "title_value", soundtrack = {url = "https://mock.invalid/url"}}\n'
        "# concept: native.Transcript\n"
        'transcript = {concept = "native.Transcript", content = {text = "text_value", segments = [{text = "text_value", speaker = "speaker_value", '
        'start_seconds = 0.0, end_seconds = 0.0}], language = "language_value", duration_seconds = 0.0}}\n'
    )


class MethodFileCases:
    """Vectors for the catalog serialization, pinned against the TypeScript twin.

    `TWIN_SERIALIZED` is the exact string `serializeMethodFiles(TWIN_FILES)` printed when run from
    `mthds-js/src/protocol/method_files.ts` (2026-09-12, node 24): compact separators, UTF-8 left as
    is, the double quote, the backslash and the LF and TAB it happens to contain escaped and nothing
    else. `BLANK_PREDICATE` is what the same run said of each code point — which single-character
    contents `serializeMethodFiles` dropped and which `parseMethodFiles` read as "no source" — so
    every disagreement between ECMAScript's `trim` and Python's `str.isspace` is stated as a case
    rather than assumed away. It samples the set; `test_the_trim_set_is_ecmascripts_whole_trim_set`
    is what actually holds the set complete, by deriving it.
    """

    TWIN_FILES: ClassVar[list[dict[str, str]]] = [
        {
            "name": "bundle.mthds",
            "content": 'domain = "x"\n[concept.\u00c9t\u00e9]\n'
            'description = "caf\u00e9 \u2014 \u00fcn\u00efc\u00f6d\u00e9 \u65e5\u672c \U0001f642"\n',
        },
        {"name": "funcs/price.py", "content": 'def price():\n\treturn "a\\\\b" + \'\\u00e9\' + "/" + "<tag>" + "&"\n'},
    ]
    TWIN_SERIALIZED: ClassVar[str] = (
        '[{"name":"bundle.mthds","content":"domain = \\"x\\"\\n[concept.\u00c9t\u00e9]\\n'
        'description = \\"caf\u00e9 \u2014 \u00fcn\u00efc\u00f6d\u00e9 \u65e5\u672c \U0001f642\\"\\n"},'
        '{"name":"funcs/price.py","content":"def price():\\n\\treturn \\"a\\\\\\\\b\\" + \'\\\\u00e9\' + \\"/\\" + \\"<tag>\\" + \\"&\\"\\n"}]'
    )

    # (topic, single-character content, whether the twin treats it as blank)
    BLANK_PREDICATE: ClassVar[list[tuple[str, str, bool]]] = [
        ("U+0009 TAB", "\t", True),
        ("U+000A LF", "\n", True),
        ("U+000B VT", "\v", True),
        ("U+000C FF", "\f", True),
        ("U+000D CR", "\r", True),
        ("U+0020 SPACE", " ", True),
        ("U+00A0 NBSP", "\u00a0", True),
        ("U+1680 OGHAM SPACE MARK", "\u1680", True),
        ("U+2000 EN QUAD", "\u2000", True),
        ("U+200A HAIR SPACE", "\u200a", True),
        ("U+2028 LINE SEPARATOR", "\u2028", True),
        ("U+2029 PARAGRAPH SEPARATOR", "\u2029", True),
        ("U+202F NARROW NBSP", "\u202f", True),
        ("U+205F MEDIUM MATHEMATICAL SPACE", "\u205f", True),
        ("U+3000 IDEOGRAPHIC SPACE", "\u3000", True),
        ("U+FEFF BOM — blank to the twin, not to str.isspace", "\ufeff", True),
        ("U+001C FILE SEPARATOR — content to the twin, whitespace to str.isspace", "\x1c", False),
        ("U+001D GROUP SEPARATOR — content to the twin, whitespace to str.isspace", "\x1d", False),
        ("U+001E RECORD SEPARATOR — content to the twin, whitespace to str.isspace", "\x1e", False),
        ("U+001F UNIT SEPARATOR — content to the twin, whitespace to str.isspace", "\x1f", False),
        ("U+0085 NEXT LINE — content to the twin, whitespace to str.isspace", "\x85", False),
        ("U+200B ZERO WIDTH SPACE — content on both sides", "\u200b", False),
        ("U+180E MONGOLIAN VOWEL SEPARATOR — content on both sides", "\u180e", False),
    ]

    # (topic, source) — every one read by the twin as "no files"
    NO_FILES_SOURCES: ClassVar[list[tuple[str, str | None]]] = [
        ("the empty string", ""),
        ("whitespace only", "   "),
        ("a mix of every whitespace kind, the BOM included", " \n\t\r \ufeff "),
        ("None, a field never set", None),
        ("the empty JSON array", "[]"),
        ("the empty JSON array with trailing whitespace", "[]  "),
        ("the empty JSON array with leading whitespace", "  []"),
    ]

    # (topic, source) — every one refused by the twin with PipelineRequestError
    CONTRACT_VIOLATIONS: ClassVar[list[tuple[str, str]]] = [
        ("raw bundle text is the legacy shape, not the catalog array", "domain = 'x'"),
        ("a BOM before the array is not JSON on either side", "\ufeff[]"),
        ("a JSON object, even one shaped like an entry", '{"name":"a.py","content":"x"}'),
        ("JSON null", "null"),
        ("a JSON string", '"abc"'),
        ("a JSON number", "1"),
        ("a bare NaN, refused by the decoder now and by the array check regardless", "NaN"),
        ("an entry missing content", '[{"name":"a.py"}]'),
        ("an entry that is a bare string", '["a.py"]'),
        ("an entry that is null", "[null]"),
        ("an entry that is an array", "[[]]"),
        ("an entry whose name is not a string", '[{"name":1,"content":"x"}]'),
        ("an entry whose content is not a string", '[{"name":"a","content":1}]'),
        ("an entry whose content is null", '[{"name":"a","content":null}]'),
        ("one good entry does not excuse a bad one", '[{"name":"a","content":"x"},{"name":"b"}]'),
        # `json.loads` accepts these three as a Python extension and the twin's `JSON.parse`
        # throws on every one. A bare `NaN` above is caught by the array check whatever the
        # decoder does; inside an ignored member nothing downstream would ever look, so these
        # are the cases that actually pin `parse_constant`.
        ("NaN inside an ignored extra member", '[{"name":"a","content":"x","extra":NaN}]'),
        ("Infinity inside an ignored extra member", '[{"name":"a","content":"x","extra":Infinity}]'),
        ("-Infinity nested in an ignored member's array", '[{"name":"a","content":"x","extra":[1,-Infinity]}]'),
        ("Infinity as a whole entry", "[Infinity]"),
    ]

    # (topic, content, the exact string the twin's `JSON.stringify` printed for that one file)
    # `json.dumps(ensure_ascii=False)` writes an unpaired surrogate raw, which is not UTF-8
    # encodable at all, so these fail at the storage boundary rather than at the typed surface.
    LONE_SURROGATES: ClassVar[list[tuple[str, str, str]]] = [
        ("a lone high surrogate", "\ud800", '[{"name":"f","content":"\\ud800"}]'),
        ("a lone low surrogate", "\udfff", '[{"name":"f","content":"\\udfff"}]'),
        ("a lone surrogate between text", "a\ud800b", '[{"name":"f","content":"a\\ud800b"}]'),
        ("an astral character stays raw, being one code point", "\U0001f642", '[{"name":"f","content":"\U0001f642"}]'),
    ]

    # (topic, content, the exact string the twin's `JSON.stringify` printed for that one file)
    # A Python `str` addresses code points and can hold the two halves of a pair as two of them,
    # where the twin — addressing UTF-16 code units — holds one astral character and writes it
    # raw. The pair is combined before the dump, so these are the twin's bytes and not two
    # escapes. Built with `chr` so no source encoding can quietly collapse a pair into one code
    # point, which is exactly the mistake that hides this case.
    SURROGATE_PAIRS: ClassVar[list[tuple[str, str, str]]] = [
        ("a pair is the astral character it encodes", chr(0xD83D) + chr(0xDE42), '[{"name":"f","content":"\U0001f642"}]'),
        ("the lowest pair", chr(0xD800) + chr(0xDC00), '[{"name":"f","content":"\U00010000"}]'),
        ("the highest pair", chr(0xDBFF) + chr(0xDFFF), '[{"name":"f","content":"\U0010ffff"}]'),
        (
            "a lone high before a pair stays lone, the pair still combines",
            chr(0xD800) + chr(0xD800) + chr(0xDC00),
            '[{"name":"f","content":"\\ud800\U00010000"}]',
        ),
        ("a low before a high is two lone surrogates", chr(0xDC00) + chr(0xD800), '[{"name":"f","content":"\\udc00\\ud800"}]'),
        (
            "a pair followed by a lone low",
            chr(0xD83D) + chr(0xDE42) + chr(0xDFFF),
            '[{"name":"f","content":"\U0001f642\\udfff"}]',
        ),
    ]

    # A JSON integer long enough to exceed `sys.get_int_max_str_digits()` makes Python's decoder
    # raise a bare `ValueError` from `int()` — not a `JSONDecodeError` — where the twin, having one
    # number type and no such limit, parses the same bytes. The limit is 4300 digits by default.
    OVERSIZED_INTEGER_DIGITS: ClassVar[int] = 4301


class LegacyAnswerBodies:
    """Error answers that are no problem document of the protocol, as a runner or a gateway in front of it may send them.

    `UNKNOWN_MODEL_AT_LOAD` is the dev plane's `POST /v1/execute` refusal of a bundle naming an unknown
    model, captured on 2026-09-27 through `MthdsAPIClient` against `https://api-dev.pipelex.com`
    (pipelex-api v0.29.0 on pipelex 0.67.0) and kept verbatim: an RFC 9457 document written before the
    protocol's core members existed, with no `code`, `domain`, `retry` or `next_step`, so a reader of
    the protocol reads it as an answer it cannot read. The rest are the other shapes a runner or a
    gateway may answer.
    """

    UNKNOWN_MODEL_AT_LOAD: ClassVar[str] = (
        '{"type":"https://docs.pipelex.com/latest/errors/validate-bundle-error/","title":"Validate bundle","status":422,'
        "\"detail\":\"Pipe 'draft_pitch' (PipeLLM), field 'model': Model handle 'gpt-5.1' was not found in the model deck\\n\\n"
        'Did you mean: gpt-5.5, gpt-5.4, gpt-5.6-sol, gpt-5.4-pro, gpt-5.6-luna","instance":"/v1/execute",'
        '"request_id":"req_a3dd6900-7909-48d3-b551-0140e73ac7fc","error_category":"configuration","error_domain":"input",'
        '"retryable":false,"error_type":"ValidateBundleError","validation_errors":[{"category":"pipe_validation",'
        "\"message\":\"Pipe 'draft_pitch' (PipeLLM), field 'model': Model handle 'gpt-5.1' was not found in the model deck\\n\\n"
        'Did you mean: gpt-5.5, gpt-5.4, gpt-5.6-sol, gpt-5.4-pro, gpt-5.6-luna","error_type":"unknown_model",'
        '"pipe_code":"draft_pitch","domain_code":"sales_copy","field_path":"pipe.draft_pitch.model","field_name":"model",'
        '"model_reference":"gpt-5.1","model_type":"llm","suggestions":["gpt-5.5","gpt-5.4","gpt-5.6-sol","gpt-5.4-pro","gpt-5.6-luna"]}],'
        '"user_action":{"kind":"change_input","detail":"Edit the bundle as each validation error says: apply its suggested fix '
        'where it has one, after confirming an unsafe one"}}'
    )
    # An older runner answer: `HTTPException` with a dict detail, no RFC 9457 members.
    LEGACY_DETAIL_OBJECT: ClassVar[str] = '{"detail":{"error_type":"PipeRunError","message":"Pipe \'summarize\' failed: the input is empty"}}'
    # A framework's unmatched-route answer.
    PLAIN_DETAIL_STRING: ClassVar[str] = '{"detail":"Not Found"}'
    # A gateway's page in front of the runner: no JSON at all.
    GATEWAY_HTML: ClassVar[str] = "<html><head><title>502 Bad Gateway</title></head><body><h1>502 Bad Gateway</h1></body></html>"


class ProblemBodies:
    """Problem documents of the protocol, as a runner writes them from the core registry."""

    MODEL_UNKNOWN: ClassVar[dict[str, Any]] = {
        "type": "https://mthds.ai/errors/model.unknown",
        "title": "A model the method names is unknown",
        "status": 422,
        "detail": "The method names the llm model 'gpt-5.1', which no catalog knows.",
        "code": "model.unknown",
        "domain": "method",
        "retry": "no",
        "next_step": {"kind": "contact_owner", "detail": "Ask the method's owner to name a model that exists in place of 'gpt-5.1'."},
        "params": {"model": "gpt-5.1", "model_type": "llm", "suggestions": ["gpt-5.5", "gpt-5.4"]},
        "location": {"pipe": "condense_article", "path": ["digest_article", "condense_article"]},
        "pipeline_run_id": "run_b7d2c66f",
        "request_id": "req_b7d2c66f-b2d5-4dc7-bd4f-6cf98abfbdc0",
    }
    MODEL_UNKNOWN_BODY: ClassVar[str] = json.dumps(MODEL_UNKNOWN)

    METHOD_INVALID: ClassVar[dict[str, Any]] = {
        "type": "https://mthds.ai/errors/method.invalid",
        "title": "The method does not validate",
        "status": 422,
        "detail": "The method does not validate.",
        "code": "method.invalid",
        "domain": "method",
        "retry": "no",
        "next_step": {"kind": "contact_owner", "detail": "Ask the method's owner to fix the faults the problem's errors list."},
        "errors": [
            {
                "code": "method.concept_unresolved",
                "detail": "The method names the concept 'legal.Clausee', which no library declares.",
                "params": {"concept": "legal.Clausee", "suggestions": ["legal.Clause"]},
                "location": {"pipe": "extract_clauses", "file": "contracts.mthds", "line": 30},
                "suggestions": ["legal.Clause"],
                "suggested_fix": {
                    "fix_code": "rename-concept-reference",
                    "description": "Rename the concept 'legal.Clausee' to 'legal.Clause'.",
                    "safety": "unsafe",
                    "ops": [
                        {
                            "kind": "remap_value",
                            "table_path": ["pipe", "extract_clauses"],
                            "key": "output",
                            "mapping": {"legal.Clausee": "legal.Clause"},
                        }
                    ],
                },
            }
        ],
    }
    METHOD_INVALID_BODY: ClassVar[str] = json.dumps(METHOD_INVALID)

    RATE_LIMITED: ClassVar[dict[str, Any]] = {
        "type": "https://mthds.ai/errors/account.rate_limited",
        "title": "The account is over its request rate",
        "status": 429,
        "detail": "The account sent more than 60 requests in 60 seconds.",
        "code": "account.rate_limited",
        "domain": "account",
        "retry": "yes",
        "next_step": {"kind": "wait", "detail": "Wait for the rate window to pass, then send the request again."},
        "params": {"limit": 60, "window": 60},
    }
    RATE_LIMITED_BODY: ClassVar[str] = json.dumps(RATE_LIMITED)


class ProblemReadingCases:
    """The shared problem-reading cases, which the TypeScript client reads too: every answer a client can meet, and the problem it reads as."""

    PATH: ClassVar[Path] = Path(__file__).resolve().parents[1] / "data" / "problem-reading-cases.json"
    DOCUMENT: ClassVar[dict[str, Any]] = json.loads(PATH.read_text(encoding="utf-8"))
    CASES: ClassVar[list[dict[str, Any]]] = DOCUMENT["cases"]


class VendoredRegistry:
    """The vendored core error registry and the generator that turns it into a module."""

    REPO_ROOT: ClassVar[Path] = Path(__file__).resolve().parents[2]
    DIRECTORY: ClassVar[Path] = REPO_ROOT / "vendor" / "mthds-error-registry"
    SNAPSHOT_PATH: ClassVar[Path] = DIRECTORY / "mthds-error-registry.json"
    SCHEMA_PATH: ClassVar[Path] = DIRECTORY / "mthds-error-registry.schema.json"
    SIDECAR_PATH: ClassVar[Path] = DIRECTORY / "source.json"
    GENERATOR_PATH: ClassVar[Path] = REPO_ROOT / "scripts" / "generate_error_registry.py"
    SNAPSHOT: ClassVar[dict[str, Any]] = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
    SCHEMA: ClassVar[dict[str, Any]] = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    SIDECAR: ClassVar[dict[str, Any]] = json.loads(SIDECAR_PATH.read_text(encoding="utf-8"))


class MethodFileMaps:
    """`files` maps as a caller passes them, and the exact JSON text each travels as."""

    BUNDLE: ClassVar[str] = 'domain = "answer"\nmain_pipe = "answer"\n'
    LOGO: ClassVar[bytes] = b"\x89PNG\r\n\x1a\n"
    CARD: ClassVar[bytes] = b"<p>Hello</p>\n"
    CARD_SHA256: ClassVar[str] = "3e9b68b71cc667168399f0bccfb64b2d16314cdc0ed78fac4819aba0dda121a0"

    ONE_BUNDLE: ClassVar[dict[str, FileEntry]] = {"main.mthds": BUNDLE}

    # One entry of each form: text, Base64 and hash.
    MIXED: ClassVar[dict[str, FileEntry]] = {
        "main.mthds": BUNDLE,
        "templates/logo.png": Base64FileEntry(base64="iVBORw0KGgo="),
        "templates/card.html": HashFileEntry(sha256=CARD_SHA256, size=13),
    }
    MIXED_WIRE: ClassVar[str] = (
        '{"main.mthds":"domain = \\"answer\\"\\nmain_pipe = \\"answer\\"\\n",'
        '"templates/logo.png":{"base64":"iVBORw0KGgo="},'
        '"templates/card.html":{"sha256":"3e9b68b71cc667168399f0bccfb64b2d16314cdc0ed78fac4819aba0dda121a0","size":13}}'
    )

    # The inline forms only, for a receiver that keeps no blob store.
    INLINE: ClassVar[dict[str, FileEntry]] = {
        "main.mthds": BUNDLE,
        "templates/logo.png": Base64FileEntry(base64="iVBORw0KGgo="),
    }

    # Bytes that are no UTF-8, so they travel as Base64, a third larger: 1 KiB under 256 KiB raw, well over it inline.
    BINARY_UNDER_THRESHOLD: ClassVar[bytes] = bytes(range(128, 256)) * 2040

    # Text a JSON writer escapes (a quote, a tab, a backslash), with a character UTF-8 writes as two bytes.
    ESCAPED_TEXT: ClassVar[bytes] = 'title = "Café"\n\tbody \\ end\n'.encode()


class PipeCodeCases:
    """Pipe codes a caller hands the pipelex CLI runner: references of the standard's grammar, and codes it refuses."""

    # (topic, pipe code): each form the standard writes a pipe reference in.
    VALID: ClassVar[list[tuple[str, str]]] = [
        ("a bare pipe code", "answer"),
        ("a code with digits and doubled underscores", "step__2_"),
        ("a domain-qualified reference", "legal.contracts.answer"),
        ("a package-qualified reference", "docproc->extraction.extract_text"),
    ]

    # (topic, pipe code): codes outside the grammar, those starting with a dash first, which the CLI would read as options.
    INVALID: ClassVar[list[tuple[str, str]]] = [
        ("a short option", "-L"),
        ("a long option with its value", "--output-dir=elsewhere"),
        ("the end of options", "--"),
        ("a help flag", "--help"),
        ("a dash-led domain", "-x.answer"),
        ("a concept code", "Answer"),
        ("a code starting with a digit", "1answer"),
        ("a trailing dot", "answer."),
        ("consecutive dots", "legal..answer"),
        ("a space", "answer --dry-run"),
        ("an empty alias", "->extraction.answer"),
        ("a package alias with no domain", "docproc->extract_text"),
        ("a bundle path", "methods/main.mthds"),
    ]


class BlobWireBodies:
    """`POST /blobs/missing` bodies, as a sender writes them and as a runner answers."""

    CARD_SHA256: ClassVar[str] = "3e9b68b71cc667168399f0bccfb64b2d16314cdc0ed78fac4819aba0dda121a0"
    TREE_DIGEST: ClassVar[str] = "sha256:801fca61b41566e46d3fb1923e323590da7a539fd3e7af7455e7cba3934d4674"

    REQUEST_WITH_DIGEST: ClassVar[str] = (
        '{"blobs":[{"sha256":"3e9b68b71cc667168399f0bccfb64b2d16314cdc0ed78fac4819aba0dda121a0","size":13}],'
        '"digest":"sha256:801fca61b41566e46d3fb1923e323590da7a539fd3e7af7455e7cba3934d4674"}'
    )
    REQUEST_WITHOUT_DIGEST: ClassVar[str] = '{"blobs":[{"sha256":"3e9b68b71cc667168399f0bccfb64b2d16314cdc0ed78fac4819aba0dda121a0","size":13}]}'

    # A presigned object-store target: its query carries the signature that grants the write.
    UPLOAD_URL: ClassVar[str] = (
        "https://bucket.example/org_1/blobs/3e9b68b71cc667168399f0bccfb64b2d16314cdc0ed78fac4819aba0dda121a0"
        "?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Signature=0123abcd"
    )
    UPLOAD_URL_WITHOUT_QUERY: ClassVar[str] = "https://bucket.example/org_1/blobs/3e9b68b71cc667168399f0bccfb64b2d16314cdc0ed78fac4819aba0dda121a0"
    # A target whose authority carries a credential, with a query and a fragment: none of the three may reach an error.
    UPLOAD_URL_WITH_USERINFO: ClassVar[str] = "https://uploader:pa55word@bucket.example:8443/org_1/blobs/card?X-Amz-Signature=0123abcd#part"
    UPLOAD_URL_WITH_USERINFO_STRIPPED: ClassVar[str] = "https://bucket.example:8443/org_1/blobs/card"
    # Targets the client cannot send to, each carrying the three credentials: httpx refuses the first's port, and the second's scheme.
    UPLOAD_URL_WITH_INVALID_PORT: ClassVar[str] = "https://uploader:pa55word@bucket.example:abc/org_1/blobs/card?X-Amz-Signature=0123abcd#part"
    UPLOAD_URL_WITH_INVALID_PORT_STRIPPED: ClassVar[str] = "https://bucket.example:abc/org_1/blobs/card"
    UPLOAD_URL_WITH_OTHER_SCHEME: ClassVar[str] = "ftp://uploader:pa55word@bucket.example/org_1/blobs/card?X-Amz-Signature=0123abcd#part"
    UPLOAD_URL_WITH_OTHER_SCHEME_STRIPPED: ClassVar[str] = "ftp://bucket.example/org_1/blobs/card"
    # A header value that may be a credential, which no error may quote, in the two headers the client cannot write:
    # httpx cannot encode the first in ASCII, and h11 refuses the line break of the second before writing anything.
    HEADER_SECRET: ClassVar[str] = "s3cr3t-hdr"
    UNWRITABLE_TARGET_HEADERS: ClassVar[list[tuple[str, dict[str, str]]]] = [
        ("a header value that is not ASCII", {"If-None-Match": "*", "x-amz-meta-owner": f"tökén-{HEADER_SECRET}"}),
        ("a header value holding a line break", {"If-None-Match": "*", "x-amz-meta-owner": f"owner\r\nAuthorization: {HEADER_SECRET}"}),
    ]
    UPLOAD_HEADERS: ClassVar[dict[str, str]] = {
        "If-None-Match": "*",
        "Content-Type": "application/octet-stream",
        "x-amz-checksum-sha256": "PptotxzGZxaDmfC8z7ZLLRYxTNwO14+sSBmroN2hIaA=",
    }
    ONE_MISSING: ClassVar[dict[str, Any]] = {
        "missing": [
            {
                "sha256": "3e9b68b71cc667168399f0bccfb64b2d16314cdc0ed78fac4819aba0dda121a0",
                "size": 13,
                "upload": {"method": "PUT", "url": UPLOAD_URL, "headers": UPLOAD_HEADERS},
            }
        ],
        "expires_in": 900,
    }

    MALFORMED_MISSING_BLOBS: ClassVar[list[tuple[str, dict[str, Any]]]] = [
        (
            "a size written with a fraction",
            {"sha256": CARD_SHA256, "size": 13.0, "upload": {"method": "PUT", "url": UPLOAD_URL, "headers": {}}},
        ),
        (
            "an uppercase hash",
            {"sha256": CARD_SHA256.upper(), "size": 13, "upload": {"method": "PUT", "url": UPLOAD_URL, "headers": {}}},
        ),
        ("no upload target", {"sha256": CARD_SHA256, "size": 13}),
        ("an upload target without headers", {"sha256": CARD_SHA256, "size": 13, "upload": {"method": "PUT", "url": UPLOAD_URL}}),
    ]

    # A presigned target whose signature neither an error's message nor its problem may show.
    SECRET_SIGNATURE: ClassVar[str] = "secret-5f1c9e0a"
    SIGNED_UPLOAD_URL: ClassVar[str] = f"https://bucket.example/org_1/blobs/{CARD_SHA256}?X-Amz-Signature={SECRET_SIGNATURE}"
    # An object store's refusal of a presigned write, shaped as S3's `SignatureDoesNotMatch`: it echoes the key id, the string
    # it signed and the signature it was given early in the body, and the presigned query later, all synthetic.
    FAKE_ACCESS_KEY_ID: ClassVar[str] = "FAKE-ACCESS-KEY-ID-0001"
    SIGNATURE_MISMATCH_BODY: ClassVar[str] = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<Error><Code>SignatureDoesNotMatch</Code>"
        "<Message>The request signature we calculated does not match the signature you provided.</Message>"
        f"<AWSAccessKeyId>{FAKE_ACCESS_KEY_ID}</AWSAccessKeyId>"
        "<StringToSign>AWS4-HMAC-SHA256\n20261018T000000Z\n20261018/us-east-1/s3/aws4_request\n0f1e2d3c4b5a6978</StringToSign>"
        f"<SignatureProvided>{SECRET_SIGNATURE}</SignatureProvided>"
        f"<CanonicalRequest>PUT\n/org_1/blobs/{CARD_SHA256}\n"
        f"X-Amz-Algorithm=AWS4-HMAC-SHA256&amp;X-Amz-Credential={FAKE_ACCESS_KEY_ID}&amp;X-Amz-Signature={SECRET_SIGNATURE}</CanonicalRequest>"
        "<RequestId>FAKEREQUEST0001</RequestId></Error>"
    )
    # `/blobs/missing` successes the client cannot read, each naming the signed target, for a request listing the card's blob alone.
    UNREADABLE_SIGNED_ANSWERS: ClassVar[list[tuple[str, dict[str, Any]]]] = [
        (
            "a malformed answer",
            {"missing": [{"sha256": CARD_SHA256, "size": 13.0, "upload": {"method": "PUT", "url": SIGNED_UPLOAD_URL, "headers": {}}}]},
        ),
        (
            "an answer naming a blob the request did not list",
            {"missing": [{"sha256": "f" * 64, "size": 13, "upload": {"method": "PUT", "url": SIGNED_UPLOAD_URL, "headers": {}}}]},
        ),
    ]


class AbsenceDocuments:
    """Absence documents as the standard's CLI I/O contract page defines them."""

    DECLARED_ABSENT: ClassVar[dict[str, Any]] = {
        "_absent": True,
        "variable_name": "discount",
        "kind": "declared_absent",
        "reason": "The condition 'pick_discount' continued without a result.",
        "producing_pipe": "pick_discount",
    }
    NOT_PROVIDED: ClassVar[dict[str, Any]] = {
        "_absent": True,
        "variable_name": "instructions",
        "kind": "not_provided",
        "reason": "The caller left out the optional input 'instructions'.",
    }
    # The page's own example.
    FAILED: ClassVar[dict[str, Any]] = {
        "_absent": True,
        "variable_name": "reading",
        "kind": "failed",
        "reason": "The model 'some-model' or its provider refused the request's content on policy grounds.",
        "producing_pipe": "read_group",
        "problem": {
            "type": "https://mthds.ai/errors/model.content_refused",
            "title": "The provider refused the content",
            "detail": "The model 'some-model' or its provider refused the request's content on policy grounds.",
            "code": "model.content_refused",
            "domain": "input",
            "retry": "no",
            "next_step": {
                "kind": "change_input",
                "detail": "Change the inputs so that they meet the provider's content policy, then send the request again.",
            },
            "params": {"model": "some-model"},
            "location": {"pipe": "read_group", "path": ["read_group"]},
        },
    }
    UPSTREAM: ClassVar[dict[str, Any]] = {key: value for key, value in FAILED.items() if key != "_absent"}
    SKIPPED: ClassVar[dict[str, Any]] = {
        "_absent": True,
        "variable_name": "report",
        "kind": "skipped",
        "reason": "The pipe 'write_report' was skipped, since its input 'reading' is absent.",
        "producing_pipe": "write_report",
        "upstream": UPSTREAM,
    }
    # The gap of an item that a stopped batch never started, from the page's example of a list with gaps.
    NOT_ATTEMPTED: ClassVar[dict[str, Any]] = {
        "_absent": True,
        "variable_name": "readings",
        "kind": "not_attempted",
        "reason": "This item was not started, because the provider's quota ran out on an earlier item.",
        "producing_pipe": "read_group",
    }
