from typing import Any

import pytest
from pydantic import ValidationError

from mthds.protocol.file_formats import FileFormat
from mthds.protocol.input_form import (
    Aggregate,
    AudioField,
    ChoiceOption,
    ContractFormat,
    DocumentField,
    DocumentItem,
    EnumField,
    FileValuedItemBase,
    ImageItem,
    ListField,
    NumberField,
    ObjectField,
    OptionTone,
    PipeInputFormDescriptor,
    TextField,
    TextItem,
)
from mthds.protocol.output_form import PipeOutputFormDescriptor
from tests.unit.test_data import ContractFactWireNodes, FileFormatWireNodes


def _nested(node: dict[str, Any]) -> dict[str, Any]:
    """A descriptor holding the node as the one field of a top-level object, where no pipe-slot fact is due."""
    return {
        "fields": [{"kind": "object", "name": "record", "required": True, "presence": "plain", "gating": True, "fields": [node]}],
    }


class TestProtocolContractFacts:
    def test_the_standards_contract_fact_example_parses_and_round_trips(self):
        """The two nodes of the page's example parse, carry their facts typed, and dump back to exactly the wire."""
        wire = {"fields": [ContractFactWireNodes.INVOICE, ContractFactWireNodes.TOLERANCE]}
        descriptor = PipeInputFormDescriptor.model_validate(wire)
        invoice, tolerance = descriptor.fields
        assert isinstance(invoice, ObjectField)
        total = invoice.fields[0]
        assert isinstance(total, NumberField)
        assert total.unit == "EUR"
        assert total.aggregate == Aggregate.SUM
        assert total.minimum == 0
        assert isinstance(tolerance, NumberField)
        assert tolerance.unit == "percent"
        assert tolerance.aggregate is None
        assert tolerance.examples == [2]
        assert descriptor.model_dump() == wire

    def test_the_standards_choice_options_example_parses_and_round_trips(self):
        """An `enum` node's `options` parse as `ChoiceOption`s beside `choices`, and a word an option leaves out stays absent."""
        wire = _nested(ContractFactWireNodes.VERDICT)
        descriptor = PipeInputFormDescriptor.model_validate(wire)
        record = descriptor.fields[0]
        assert isinstance(record, ObjectField)
        verdict = record.fields[0]
        assert isinstance(verdict, EnumField)
        assert verdict.choices == ["accept", "negotiate", "refuse"]
        assert verdict.options == [
            ChoiceOption(value="accept", label="Accept", tone=OptionTone.POSITIVE),
            ChoiceOption(value="negotiate", label="Negotiate", tone=OptionTone.CAUTION, description="Acceptable once the wording changes"),
            ChoiceOption(value="refuse", label="Refuse", tone=OptionTone.NEGATIVE),
        ]
        assert verdict.hints == {"part": "verdict"}
        assert descriptor.model_dump() == wire

    def test_options_may_mix_words_and_bare_values(self):
        """One option carrying a word is enough for `options`, and an option without words, even an empty value, keeps its place."""
        node = {
            "kind": "enum",
            "name": "tier",
            "required": True,
            "choices": ["", "tactical"],
            "options": [{"value": ""}, {"value": "tactical", "tone": "neutral"}],
        }
        descriptor = PipeInputFormDescriptor.model_validate(_nested(node))
        record = descriptor.fields[0]
        assert isinstance(record, ObjectField)
        tier = record.fields[0]
        assert isinstance(tier, EnumField)
        assert tier.options is not None
        assert [option.carries_words for option in tier.options] == [False, True]
        assert descriptor.model_dump() == _nested(node)

    def test_text_facts_and_a_plural_slots_item_carry_their_facts(self):
        """The text constraint slots parse typed, and a plural slot's facts sit on its `item`, the list node carrying none."""
        descriptor = PipeInputFormDescriptor.model_validate(_nested(ContractFactWireNodes.TEXT_FACTS))
        record = descriptor.fields[0]
        assert isinstance(record, ObjectField)
        po_ref = record.fields[0]
        assert isinstance(po_ref, TextField)
        assert (po_ref.min_length, po_ref.max_length, po_ref.pattern, po_ref.examples) == (0, 9, "^PO-[0-9]{6}$", ["PO-004211"])

        plural = PipeInputFormDescriptor.model_validate({"fields": [ContractFactWireNodes.PLURAL_SLOT]})
        contacts = plural.fields[0]
        assert isinstance(contacts, ListField)
        assert isinstance(contacts.item, TextItem)
        assert contacts.item.format == ContractFormat.EMAIL
        assert contacts.item.examples == ["ana@example.com"]
        assert plural.model_dump() == {"fields": [ContractFactWireNodes.PLURAL_SLOT]}

    @pytest.mark.parametrize("format_value", [pytest.param(member.value, id=member.value) for member in ContractFormat])
    def test_every_language_format_and_time_parses(self, format_value: str):
        """`format` takes the language's seven formats and `time`, the one `is_time` singles out."""
        node = {"kind": "text", "name": "value", "required": True, "format": format_value}
        record = PipeInputFormDescriptor.model_validate(_nested(node)).fields[0]
        assert isinstance(record, ObjectField)
        value = record.fields[0]
        assert isinstance(value, TextField)
        assert value.format is not None
        assert value.format == ContractFormat(format_value)
        assert value.format.is_time is (format_value == "time")

    @pytest.mark.parametrize(
        ("node", "refusal"),
        [pytest.param(node, refusal, id=topic) for topic, node, refusal in ContractFactWireNodes.REFUSED],
    )
    def test_a_fact_outside_its_shape_is_refused(self, node: dict[str, Any], refusal: str):
        """A fact on a kind that has no slot for it, or a value outside its slot's shape, fails the parse."""
        with pytest.raises(ValidationError, match=refusal):
            PipeInputFormDescriptor.model_validate(_nested(node))

    def test_an_output_node_carries_the_same_facts(self):
        """The output-form descriptor reuses the node, so an output field states its unit, aggregate and options the same way."""
        wire = {
            "field": {
                "kind": "object",
                "name": "output",
                "concept_ref": "billing.Invoice",
                "required": True,
                "fields": [ContractFactWireNodes.INVOICE["fields"][0], ContractFactWireNodes.VERDICT],
            }
        }
        descriptor = PipeOutputFormDescriptor.model_validate(wire)
        output = descriptor.field
        assert isinstance(output, ObjectField)
        total, verdict = output.fields
        assert isinstance(total, NumberField)
        assert total.aggregate == Aggregate.SUM
        assert isinstance(verdict, EnumField)
        assert verdict.options is not None
        assert descriptor.model_dump() == wire

    def test_programmatic_construction_states_the_facts_it_is_given(self):
        """An engine builds a node with its facts as keyword arguments, and the dump states only those it gave."""
        node = NumberField(name="budget", required=False, integer=False, unit="EUR", aggregate=Aggregate.SUM, examples=[1200.5])
        assert node.model_dump() == {
            "kind": "number",
            "name": "budget",
            "required": False,
            "integer": False,
            "examples": [1200.5],
            "unit": "EUR",
            "aggregate": "sum",
        }

    @pytest.mark.parametrize(
        ("wire_node", "file_formats"),
        [
            pytest.param(FileFormatWireNodes.NDA_SLOT, ["docx"], id="the-slots-own-list"),
            pytest.param(FileFormatWireNodes.NDA_SLOT_INHERITED, ["pdf", "docx"], id="the-concepts-list"),
            pytest.param(FileFormatWireNodes.CLAIM_FORM_SLOT, ["pdf", "jpeg"], id="a-document-taking-an-image-format"),
        ],
    )
    def test_a_document_node_carries_its_effective_file_formats(self, wire_node: dict[str, Any], file_formats: list[str]):
        """The page's example parses: the slot's effective list rides its `document` node as typed tokens, in declared order."""
        wire = {"fields": [wire_node]}
        descriptor = PipeInputFormDescriptor.model_validate(wire)
        nda = descriptor.fields[0]
        assert isinstance(nda, DocumentField)
        assert nda.file_formats == [FileFormat(token) for token in file_formats]
        assert descriptor.model_dump() == wire
        assert descriptor.model_dump(mode="json") == wire

    def test_a_plural_slots_file_formats_sit_on_its_item_and_audio_takes_every_audio_format(self):
        """On a plural slot the list rides the `item`, the `list` node carrying none; an `audio` node takes the four audio formats."""
        wire = {"fields": [FileFormatWireNodes.PLURAL_PHOTOS_SLOT, FileFormatWireNodes.RECORDING_SLOT]}
        descriptor = PipeInputFormDescriptor.model_validate(wire)
        photos, recording = descriptor.fields
        assert isinstance(photos, ListField)
        assert isinstance(photos.item, ImageItem)
        assert photos.item.file_formats == [FileFormat.PNG, FileFormat.JPEG]
        assert isinstance(recording, AudioField)
        assert recording.file_formats == [FileFormat.MP3, FileFormat.WAV, FileFormat.M4A, FileFormat.OGG]
        assert descriptor.model_dump(mode="json") == wire

    def test_a_file_node_without_formats_states_none(self):
        """A site with no effective file formats has no `file_formats` member, so a method declaring none keeps its descriptor."""
        node = DocumentItem(concept_ref="native.Document", required=True)
        assert node.file_formats is None
        assert node.model_dump() == {"kind": "document", "concept_ref": "native.Document", "required": True}

    @pytest.mark.parametrize(
        ("node", "refusal"),
        [pytest.param(node, refusal, id=topic) for topic, node, refusal in FileFormatWireNodes.REFUSED],
    )
    def test_file_formats_outside_their_shape_are_refused(self, node: dict[str, Any], refusal: str):
        """A list that is empty, repeats a token, names no token, or names a token the node's file class does not take fails the parse."""
        top_level = {"name": "attachment", "required": True, "presence": "plain", "gating": True, **node}
        with pytest.raises(ValidationError, match=refusal):
            PipeInputFormDescriptor.model_validate({"fields": [top_level]})

    @pytest.mark.parametrize(
        ("model", "tokens"),
        [pytest.param(model, tokens, id=model.__name__) for model, tokens in FileFormatWireNodes.SCHEMA_TOKENS],
    )
    def test_the_schema_states_the_file_formats_the_parser_takes(self, model: type[FileValuedItemBase], tokens: list[str]):
        """The generated schema states what the parse takes: an optional, non-null list of unique tokens of the node's own file classes.

        A server embedding these models (FastAPI, and the OpenAPI artifact it generates in
        serialization mode) publishes this schema, so it must neither offer `pdf` on an image node,
        nor a repeated token, nor `null`, all of which the parse refuses.
        """
        for mode in ("validation", "serialization"):
            schema = model.model_json_schema(mode=mode)
            root = schema["$defs"][model.__name__] if "$ref" in schema else schema
            assert "file_formats" not in root.get("required", [])
            assert root["properties"]["file_formats"] == {
                "title": "File Formats",
                "type": "array",
                "items": {"type": "string", "enum": tokens},
                "minItems": 1,
                "uniqueItems": True,
            }

        node = {"kind": model.model_fields["kind"].default, "required": True}
        if "name" in model.model_fields:
            node["name"] = "attachment"
        for token in FileFormat:
            if token in tokens:
                assert model.model_validate({**node, "file_formats": [token]}).file_formats == [token]
            else:
                with pytest.raises(ValidationError, match="does not take"):
                    model.model_validate({**node, "file_formats": [token]})

    def test_an_output_node_carries_its_concepts_file_formats(self):
        """The output node states its concept's effective file formats, so a consumer knows a step writes a Word document before any run."""
        wire = {
            "field": {
                "kind": "document",
                "name": "output",
                "concept_ref": "legal.Redline",
                "refines": ["native.Document"],
                "required": True,
                "file_formats": ["docx"],
            }
        }
        descriptor = PipeOutputFormDescriptor.model_validate(wire)
        output = descriptor.field
        assert isinstance(output, DocumentField)
        assert output.file_formats == [FileFormat.DOCX]
        assert descriptor.model_dump(mode="json") == wire
