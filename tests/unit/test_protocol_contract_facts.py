from typing import Any

import pytest
from pydantic import ValidationError

from mthds.protocol.input_form import (
    Aggregate,
    ChoiceOption,
    ContractFormat,
    EnumField,
    ListField,
    NumberField,
    ObjectField,
    OptionTone,
    PipeInputFormDescriptor,
    TextField,
    TextItem,
)
from mthds.protocol.output_form import PipeOutputFormDescriptor
from tests.unit.test_data import ContractFactWireNodes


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
