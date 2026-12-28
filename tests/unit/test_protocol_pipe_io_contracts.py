"""Parity and strictness tests for `mthds.protocol.pipe_io_contracts` against the engine-produced fixture.

The fixture `tests/fixtures/protocol/pipe_io_contracts.json` is the reference engine's own emission,
committed byte-for-byte here and in `mthds-js` (its README carries the provenance). It is parsed the
way the artifact actually arrives: as a typed field declared on a model narrowing the validate
report — pydantic parses the whole map from the plain annotation, no adapter machinery involved.
Every entry must parse under the closed shapes — `extra="forbid"` on every model is what makes the
parse a real check — and dump back to exactly the input: on this artifact `item_count` is always on
the wire, `null` off the fixed arm, and a plain dump keeps it there.
"""

import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel, ConfigDict, ValidationError

from mthds.protocol.pipe_io_contracts import (
    IOMultiplicity,
    OutputPresenceMarker,
    PipeInputContract,
    PipeIOContract,
    PipeIOContracts,
    PipeOutputContract,
    PresenceMarker,
)
from tests.unit.test_data import PipeIOContractWireNodes, StoredNativeContractCases, with_output_presence


class NarrowedValidateReport(BaseModel):
    """How the artifact arrives: a typed field on a model narrowing the validate report.

    `pipelex-sdk-python` declares exactly this field (as `PipeIOContracts | None`) on its own report
    narrowing at Stage 3.4; a plain field annotation is the whole parse path.
    """

    model_config = ConfigDict(extra="forbid")

    pipe_io_contracts: PipeIOContracts


_FIXTURE_PATH = Path(__file__).resolve().parent.parent / "fixtures" / "protocol" / "pipe_io_contracts.json"
_RAW: dict[str, Any] = with_output_presence(json.loads(_FIXTURE_PATH.read_text(encoding="utf-8")))
_REPORT = NarrowedValidateReport.model_validate({"pipe_io_contracts": _RAW})
_CONTRACTS = _REPORT.pipe_io_contracts


class TestPipeIOContractsProtocolModels:
    @pytest.mark.parametrize("pipe_ref", [pytest.param(pipe_ref, id=pipe_ref) for pipe_ref in _RAW])
    def test_fixture_entry_parses_strictly_and_round_trips(self, pipe_ref: str) -> None:
        """Each per-pipe contract parses under the closed shapes and dumps back to the exact input."""
        contract = PipeIOContract.model_validate(_RAW[pipe_ref])
        assert contract.model_dump(mode="json") == _RAW[pipe_ref]
        assert json.loads(contract.model_dump_json()) == _RAW[pipe_ref]

    def test_the_capture_states_no_output_presence(self) -> None:
        """The capture predates the output's `presence`: when this fails, remove `with_output_presence` and the README's drift entry."""
        captured: dict[str, Any] = json.loads(_FIXTURE_PATH.read_text(encoding="utf-8"))
        assert not any("presence" in entry["output"] for entry in captured.values())

    def test_whole_artifact_round_trips(self) -> None:
        """Parsed as the typed field it rides in on, the whole payload dumps back unchanged."""
        assert list(_CONTRACTS) == list(_RAW)
        assert _REPORT.model_dump(mode="json") == {"pipe_io_contracts": _RAW}
        assert json.loads(_REPORT.model_dump_json()) == {"pipe_io_contracts": _RAW}

    def test_item_count_is_always_on_the_wire(self) -> None:
        """`item_count` rides every input and output contract, `null` off the fixed arm, even through a plain dump."""
        dumped = _REPORT.model_dump(mode="json")["pipe_io_contracts"]
        for pipe_ref, entry in dumped.items():
            assert "item_count" in entry["output"], pipe_ref
            for input_name, input_contract in entry["inputs"].items():
                assert "item_count" in input_contract, f"{pipe_ref}.{input_name}"
        opt = dumped["input_semantics_probe.probe_markers"]["inputs"]["opt"]
        assert opt["item_count"] is None
        assert dumped["input_semantics_probe.probe_markers"]["output"]["item_count"] is None

    def test_presence_and_multiplicity_are_read_together(self) -> None:
        """The three presence values, the three multiplicities, and the item-count pair are stated as authored."""
        markers = _CONTRACTS["input_semantics_probe.probe_markers"]
        assert list(markers.inputs) == ["opt", "many", "two", "forced"]

        opt = markers.inputs["opt"]
        assert opt.concept_ref == "input_semantics_probe.Widget"
        assert opt.presence is PresenceMarker.OPTIONAL
        assert opt.presence.is_optional is True
        assert opt.multiplicity is IOMultiplicity.SINGLE
        assert opt.item_count is None
        assert opt.json_schema["type"] == "object"

        many = markers.inputs["many"]
        assert many.presence is PresenceMarker.PLAIN
        assert many.multiplicity is IOMultiplicity.VARIABLE
        assert many.multiplicity.is_plural is True
        assert many.item_count is None
        assert many.json_schema["type"] == "array"
        assert "minItems" not in many.json_schema

        two = markers.inputs["two"]
        assert two.concept_ref == "input_semantics_probe.Gadget"
        assert two.multiplicity is IOMultiplicity.FIXED
        assert two.item_count == 2
        assert two.json_schema["type"] == "array"
        assert two.json_schema["minItems"] == 2
        assert two.json_schema["maxItems"] == 2

        forced = markers.inputs["forced"]
        assert forced.concept_ref == "native.Text"
        assert forced.presence is PresenceMarker.FORCE
        assert forced.presence.is_optional is False

        output = markers.output
        assert output.concept_ref == "native.Text"
        assert output.multiplicity is IOMultiplicity.SINGLE
        assert output.item_count is None
        assert output.presence is OutputPresenceMarker.PLAIN
        assert output.optional is False

    def test_every_pipe_has_an_entry_with_both_members(self) -> None:
        """Keys are namespaced pipe refs, and every entry states `inputs` and `output`."""
        for pipe_ref, contract in _CONTRACTS.items():
            domain, pipe_code = pipe_ref.rsplit(".", 1)
            assert domain
            assert pipe_code
            assert isinstance(contract.output, PipeOutputContract)
            for input_contract in contract.inputs.values():
                assert isinstance(input_contract, PipeInputContract)
                assert "." in input_contract.concept_ref
        natives = _CONTRACTS["input_semantics_probe.probe_native_inputs"].inputs
        assert list(natives) == ["text_in", "image_in", "document_in", "page_in", "number_in", "date_in", "time_in", "html_in", "yesno_in"]
        assert natives["document_in"].concept_ref == "native.Document"

    def test_a_storable_native_holds_its_value_or_a_url(self) -> None:
        """Text, Html and JSON slots state their inline value beside a stored value's fields, none required."""
        inputs = _CONTRACTS[StoredNativeContractCases.PIPE_REF].inputs
        assert list(inputs) == list(StoredNativeContractCases.VALUE_FIELD_BY_SLOT)
        for slot_name, value_field in StoredNativeContractCases.VALUE_FIELD_BY_SLOT.items():
            json_schema = inputs[slot_name].json_schema
            properties: dict[str, Any] = json_schema["properties"]
            assert value_field in properties, slot_name
            for stored_field in StoredNativeContractCases.STORED_VALUE_FIELDS:
                assert stored_field in properties, (slot_name, stored_field)
            assert "required" not in json_schema, slot_name

    def test_every_storable_native_slot_states_the_stored_form(self) -> None:
        """Wherever the capture holds a single Text, Markdown, Html or JSON slot, its schema states both forms and requires neither."""
        natives_seen: set[str] = set()
        for pipe_ref, contract in _CONTRACTS.items():
            for input_name, input_contract in contract.inputs.items():
                value_field = StoredNativeContractCases.VALUE_FIELD_BY_NATIVE.get(input_contract.concept_ref)
                if value_field is None or input_contract.multiplicity is not IOMultiplicity.SINGLE:
                    continue
                properties: dict[str, Any] = input_contract.json_schema["properties"]
                assert value_field in properties, (pipe_ref, input_name)
                for stored_field in StoredNativeContractCases.STORED_VALUE_FIELDS:
                    assert stored_field in properties, (pipe_ref, input_name, stored_field)
                assert "required" not in input_contract.json_schema, (pipe_ref, input_name)
                natives_seen.add(input_contract.concept_ref)
        # Every storable native is reached at least once, so the check cannot pass vacuously.
        assert natives_seen == set(StoredNativeContractCases.VALUE_FIELD_BY_NATIVE)

    @pytest.mark.parametrize(
        "node",
        [
            pytest.param(PipeIOContractWireNodes.INPUT_UNKNOWN_MEMBER, id="unknown member on an input"),
            pytest.param(PipeIOContractWireNodes.INPUT_ITEM_COUNT_MISSING, id="item_count omitted"),
            pytest.param(PipeIOContractWireNodes.INPUT_FIXED_WITHOUT_COUNT, id="fixed without a count"),
            pytest.param(PipeIOContractWireNodes.INPUT_SINGLE_WITH_COUNT, id="single with a count"),
            pytest.param(PipeIOContractWireNodes.INPUT_FIXED_COUNT_OF_ONE, id="fixed with a count of one"),
            pytest.param(PipeIOContractWireNodes.INPUT_UNKNOWN_PRESENCE, id="presence outside the vocabulary"),
            pytest.param(PipeIOContractWireNodes.INPUT_TOLERANT, id="an output's marker"),
            pytest.param(PipeIOContractWireNodes.INPUT_VARIABLE_OPTIONAL, id="variable marked optional"),
            pytest.param(PipeIOContractWireNodes.INPUT_FIXED_FORCED, id="fixed marked forced"),
            pytest.param(PipeIOContractWireNodes.INPUT_SINGLE_WITH_OPTIONAL_ITEMS, id="optional items on a single slot"),
            pytest.param(PipeIOContractWireNodes.INPUT_FIXED_WITH_OPTIONAL_ITEMS, id="optional items on a fixed count"),
            pytest.param(PipeIOContractWireNodes.INPUT_VARIABLE_OPTIONAL_WITH_OPTIONAL_ITEMS, id="optional items on a slot marked optional"),
            pytest.param(PipeIOContractWireNodes.INPUT_OPTIONAL_ITEMS_NULL, id="null optional items"),
        ],
    )
    def test_input_contract_is_a_closed_shape(self, node: dict[str, Any]) -> None:
        """A member the standard does not define, an omitted member, or a broken pair rule fails the parse."""
        with pytest.raises(ValidationError):
            PipeInputContract.model_validate(node)

    @pytest.mark.parametrize(
        "node",
        [
            pytest.param(PipeIOContractWireNodes.OUTPUT_UNKNOWN_MEMBER, id="an input-slot member"),
            pytest.param(PipeIOContractWireNodes.OUTPUT_WITHOUT_PRESENCE, id="presence omitted"),
            pytest.param(PipeIOContractWireNodes.OUTPUT_WITHOUT_OPTIONAL, id="optional omitted"),
            pytest.param(PipeIOContractWireNodes.OUTPUT_FORCED, id="an input's marker"),
            pytest.param(PipeIOContractWireNodes.OUTPUT_PLAIN_AND_OPTIONAL, id="plain and optional"),
            pytest.param(PipeIOContractWireNodes.OUTPUT_OPTIONAL_DENIED, id="marked optional and not optional"),
            pytest.param(PipeIOContractWireNodes.OUTPUT_TOLERANT_AND_NOT_OPTIONAL, id="tolerant and not optional"),
            pytest.param(PipeIOContractWireNodes.OUTPUT_VARIABLE_TOLERANT, id="variable marked tolerant"),
            pytest.param(PipeIOContractWireNodes.OUTPUT_WITHOUT_SCHEMA, id="output without a payload schema"),
            pytest.param(PipeIOContractWireNodes.OUTPUT_ITEM_COUNT_MISSING, id="item_count omitted"),
            pytest.param(PipeIOContractWireNodes.OUTPUT_FIXED_WITHOUT_COUNT, id="fixed without a count"),
            pytest.param(PipeIOContractWireNodes.OUTPUT_FIXED_OPTIONAL, id="fixed marked optional"),
            pytest.param(PipeIOContractWireNodes.OUTPUT_SINGLE_WITH_OPTIONAL_ITEMS, id="optional items on a single output"),
            pytest.param(PipeIOContractWireNodes.OUTPUT_FIXED_WITH_OPTIONAL_ITEMS, id="optional items on a fixed count"),
            pytest.param(PipeIOContractWireNodes.OUTPUT_VARIABLE_OPTIONAL_WITH_OPTIONAL_ITEMS, id="optional items on an output marked optional"),
            pytest.param(PipeIOContractWireNodes.OUTPUT_OPTIONAL_ITEMS_NOT_A_BOOLEAN, id="optional items that are no boolean"),
        ],
    )
    def test_output_contract_is_a_closed_shape(self, node: dict[str, Any]) -> None:
        """An output states its payload schema, carries no input-slot member, and is plural or optional but never both."""
        with pytest.raises(ValidationError):
            PipeOutputContract.model_validate(node)

    @pytest.mark.parametrize(
        "node",
        [
            pytest.param(PipeIOContractWireNodes.ENTRY_WITHOUT_INPUTS, id="inputs omitted"),
            pytest.param(PipeIOContractWireNodes.ENTRY_UNKNOWN_MEMBER, id="unknown member on an entry"),
        ],
    )
    def test_entry_is_a_closed_shape_with_both_members(self, node: dict[str, Any]) -> None:
        """An entry names both `inputs` and `output` and nothing else."""
        with pytest.raises(ValidationError):
            PipeIOContract.model_validate(node)

    def test_accepted_edges(self) -> None:
        """An empty input map is a stated fact, and a single optional output carries its flag with a null count."""
        entry = PipeIOContract.model_validate(PipeIOContractWireNodes.ENTRY_WITHOUT_DECLARED_INPUTS)
        assert entry.inputs == {}
        assert entry.model_dump()["inputs"] == {}
        output = PipeOutputContract.model_validate(PipeIOContractWireNodes.OUTPUT_SINGLE_OPTIONAL)
        assert output.multiplicity is IOMultiplicity.SINGLE
        assert output.item_count is None
        assert output.optional is True
        assert output.presence is OutputPresenceMarker.OPTIONAL
        assert output.presence.may_be_absent is True
        assert output.presence.is_tolerant is False
        tolerant = PipeOutputContract.model_validate(PipeIOContractWireNodes.OUTPUT_SINGLE_TOLERANT)
        assert tolerant.presence is OutputPresenceMarker.TOLERANT
        assert tolerant.presence.may_be_absent is True
        assert tolerant.presence.is_tolerant is True
        assert tolerant.model_dump(mode="json") == PipeIOContractWireNodes.OUTPUT_SINGLE_TOLERANT

    def test_a_list_with_gaps_states_its_optional_items(self) -> None:
        """`optional_items` rides the wire as `true` on both sides, and the slot is otherwise that of an open list."""
        wire = {"inputs": {"clauses": PipeIOContractWireNodes.INPUT_LIST_WITH_GAPS}, "output": PipeIOContractWireNodes.OUTPUT_LIST_WITH_GAPS}
        contract = PipeIOContract.model_validate(wire)

        assert contract.inputs["clauses"].optional_items is True
        assert contract.inputs["clauses"].multiplicity is IOMultiplicity.VARIABLE
        assert contract.output.optional_items is True
        assert contract.output.optional is False
        assert contract.model_dump(mode="json") == wire
        assert json.loads(contract.model_dump_json()) == wire

    def test_a_contract_without_optional_items_reads_as_false_and_never_dumps_it(self) -> None:
        """A contract written before the member existed dumps unchanged, and so does one an engine builds with `False`."""
        for contract in _CONTRACTS.values():
            assert contract.output.optional_items is False
            assert not any(slot.optional_items for slot in contract.inputs.values())
        built = PipeOutputContract(
            concept_ref="legal.Clause",
            multiplicity=IOMultiplicity.VARIABLE,
            item_count=None,
            optional_items=False,
            presence=OutputPresenceMarker.PLAIN,
            optional=False,
            json_schema={},
        )
        assert built.model_dump(mode="json") == {
            "concept_ref": "legal.Clause",
            "multiplicity": "variable",
            "item_count": None,
            "presence": "plain",
            "optional": False,
            "json_schema": {},
        }

    @pytest.mark.parametrize("side", ["input", "output"])
    def test_a_wire_contract_never_writes_false_optional_items(self, side: str) -> None:
        entry: dict[str, Any] = {
            "inputs": {"clauses": {**PipeIOContractWireNodes.INPUT_LIST_WITH_GAPS}},
            "output": {**PipeIOContractWireNodes.OUTPUT_LIST_WITH_GAPS},
        }
        slot = entry["output"] if side == "output" else entry["inputs"]["clauses"]
        slot["optional_items"] = False
        with pytest.raises(ValidationError, match="optional_items: false"):
            PipeIOContract.model_validate(entry)

    @pytest.mark.parametrize("model", [PipeInputContract, PipeOutputContract])
    def test_the_json_schema_offers_optional_items_as_true_alone(self, model: type[BaseModel]) -> None:
        """The published schema is the wire's, in both modes: `optional_items` is not required, and only `true`."""
        schema = model.model_json_schema(mode="serialization")
        assert schema == model.model_json_schema(mode="validation")
        assert schema["properties"]["optional_items"] == {"const": True, "title": "Optional Items", "type": "boolean"}
        assert set(schema["required"]) == set(model.model_fields) - {"optional_items"}
