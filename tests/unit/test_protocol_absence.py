import copy
import json
from typing import Any

import pytest
from pydantic import BaseModel, ConfigDict, ValidationError

from mthds.protocol.absence import Absence, AbsenceDocument, AbsenceKind, ListWithGaps, is_absence_document
from mthds.protocol.problem.models import Problem
from mthds.protocol.problem.registry import CoreCode
from tests.unit.test_data import AbsenceDocuments


def _document(base: dict[str, Any], **members: Any) -> dict[str, Any]:
    """A copy of `base` with `members` replaced, a member given as `...` removed."""
    document = copy.deepcopy(base)
    for name, value in members.items():
        if value is ...:
            document.pop(name, None)
        else:
            document[name] = value
    return document


class _Result(BaseModel):
    output: AbsenceDocument


class _Reading(BaseModel):
    """A concept no field of which is required, and which admits unknown members: read alone, it accepts an absence document."""

    model_config = ConfigDict(extra="allow")

    readings: list[str] | None = None


class _ListResult(BaseModel):
    output: ListWithGaps[_Reading]


class TestProtocolAbsence:
    @pytest.mark.parametrize(
        ("topic", "wire", "kind"),
        [
            ("a declared absence", AbsenceDocuments.DECLARED_ABSENT, AbsenceKind.DECLARED_ABSENT),
            ("an input left out", AbsenceDocuments.NOT_PROVIDED, AbsenceKind.NOT_PROVIDED),
            ("the standard's example of a tolerated failure", AbsenceDocuments.FAILED, AbsenceKind.FAILED),
            ("a value skipped because of a failure", AbsenceDocuments.SKIPPED, AbsenceKind.SKIPPED),
            ("an item a stopped batch never started", AbsenceDocuments.NOT_ATTEMPTED, AbsenceKind.NOT_ATTEMPTED),
        ],
    )
    def test_a_document_reads_and_writes_back_the_same_members(self, topic: str, wire: dict[str, Any], kind: AbsenceKind) -> None:
        """Whichever way it is written, a document has the members it was read from, with no `null` and the marker under its wire name."""
        document = AbsenceDocument.model_validate(wire)

        assert document.kind is kind, topic
        assert document.as_wire() == wire
        assert next(iter(document.as_wire())) == "_absent"
        assert document.model_dump() == wire
        assert json.loads(document.model_dump_json()) == wire
        assert _Result(output=document).model_dump(mode="json") == {"output": wire}

    def test_a_tolerated_failure_carries_its_problem(self) -> None:
        document = AbsenceDocument.model_validate(AbsenceDocuments.FAILED)

        assert document.producing_pipe == "read_group"
        assert document.problem is not None
        assert document.problem.code == CoreCode.MODEL_CONTENT_REFUSED
        assert document.problem.status is None
        assert document.reason == document.problem.detail

    def test_the_origin_is_the_first_absence_of_the_chain(self) -> None:
        """The reason a person is shown is that of the absence which nothing caused."""
        chained = _document(AbsenceDocuments.SKIPPED, upstream=_document(AbsenceDocuments.SKIPPED, _absent=...))
        document = AbsenceDocument.model_validate(chained)

        assert document.origin.variable_name == "reading"
        assert document.origin.kind is AbsenceKind.FAILED
        assert document.origin.problem is not None
        alone = AbsenceDocument.model_validate(AbsenceDocuments.NOT_PROVIDED)
        assert alone.origin is alone

    @pytest.mark.parametrize(
        ("topic", "wire"),
        [
            ("no marker", _document(AbsenceDocuments.DECLARED_ABSENT, _absent=...)),
            ("a false marker", _document(AbsenceDocuments.DECLARED_ABSENT, _absent=False)),
            ("a marker that is no boolean", _document(AbsenceDocuments.DECLARED_ABSENT, _absent=1)),
            ("the former marker", _document(AbsenceDocuments.DECLARED_ABSENT, _absent=..., absent=True)),
            ("no variable name", _document(AbsenceDocuments.DECLARED_ABSENT, variable_name=...)),
            ("no kind", _document(AbsenceDocuments.DECLARED_ABSENT, kind=...)),
            ("no reason", _document(AbsenceDocuments.DECLARED_ABSENT, reason=...)),
            ("a null member", _document(AbsenceDocuments.DECLARED_ABSENT, upstream=None)),
            ("a null in the upstream", _document(AbsenceDocuments.SKIPPED, upstream={**AbsenceDocuments.UPSTREAM, "producing_pipe": None})),
            ("a failure without its problem", _document(AbsenceDocuments.FAILED, problem=...)),
            ("a problem off a failure", _document(AbsenceDocuments.DECLARED_ABSENT, problem=AbsenceDocuments.FAILED["problem"])),
            ("a problem with a status", _document(AbsenceDocuments.FAILED, problem={**AbsenceDocuments.FAILED["problem"], "status": 422})),
            ("a skip without its cause", _document(AbsenceDocuments.SKIPPED, upstream=...)),
            ("a cause off a skip", _document(AbsenceDocuments.FAILED, upstream=AbsenceDocuments.UPSTREAM)),
            ("a problem on an item never started", _document(AbsenceDocuments.NOT_ATTEMPTED, problem=AbsenceDocuments.FAILED["problem"])),
            ("a cause on an item never started", _document(AbsenceDocuments.NOT_ATTEMPTED, upstream=AbsenceDocuments.UPSTREAM)),
            ("a marked upstream", _document(AbsenceDocuments.SKIPPED, upstream=AbsenceDocuments.FAILED)),
        ],
    )
    def test_a_document_that_breaks_a_rule_is_refused(self, topic: str, wire: dict[str, Any]) -> None:
        assert topic
        with pytest.raises(ValidationError):
            AbsenceDocument.model_validate(wire)

    def test_a_kind_the_reader_does_not_know_is_still_an_absence(self) -> None:
        """The kinds can grow, and what a later one carries is not judged by the rules of the kinds known here."""
        wire = _document(AbsenceDocuments.FAILED, kind="withdrawn", upstream=AbsenceDocuments.UPSTREAM, position=3)

        assert is_absence_document(wire)
        document = AbsenceDocument.model_validate(wire)
        assert document.kind == "withdrawn"
        assert not isinstance(document.kind, AbsenceKind)
        assert document.reason == wire["reason"]
        assert document.model_extra == {"position": 3}
        assert document.as_wire() == wire
        assert document.origin is document

    @pytest.mark.parametrize("by_alias", [True, False])
    @pytest.mark.parametrize("undeclared", [False, "x", None])
    def test_an_undeclared_member_never_takes_the_place_of_the_marker(self, undeclared: object, by_alias: bool) -> None:
        """An `absent` beside `_absent` is a member like any other undeclared one, so a dump keeps both and is still an absence."""
        wire = _document(AbsenceDocuments.SKIPPED, absent=undeclared)
        document = AbsenceDocument.model_validate(wire)
        assert document.as_wire() == wire
        assert document.model_dump(by_alias=by_alias) == wire
        assert json.loads(document.model_dump_json(by_alias=by_alias)) == wire

    def test_a_dump_leaves_out_what_the_caller_excludes(self) -> None:
        """A caller that must not pass the problem on can leave it out, at any depth, and what stays is still the wire's."""
        failed = AbsenceDocument.model_validate(AbsenceDocuments.FAILED)
        assert failed.model_dump(exclude={"problem"}) == _document(AbsenceDocuments.FAILED, problem=...)
        assert failed.model_dump(include={"reason"}) == {"reason": AbsenceDocuments.FAILED["reason"]}
        without_params = {key: value for key, value in AbsenceDocuments.FAILED["problem"].items() if key != "params"}
        assert failed.model_dump(exclude={"problem": {"params"}}) == _document(AbsenceDocuments.FAILED, problem=without_params)

        items = [{"code": "input.invalid", "detail": f"Fault {position}.", "extension": None} for position in range(3)]
        listed = AbsenceDocument.model_validate(_document(AbsenceDocuments.FAILED, problem={**AbsenceDocuments.FAILED["problem"], "errors": items}))
        without_details = listed.model_dump(mode="json", exclude={"problem": {"errors": {"__all__": {"detail"}}}})
        assert without_details["problem"]["errors"] == [{"code": "input.invalid", "extension": None}] * 3
        assert listed.model_dump(mode="json", exclude={"problem": {"errors": {0}}})["problem"]["errors"] == items[1:]

        skipped = _Result(output=AbsenceDocument.model_validate(AbsenceDocuments.SKIPPED))
        kept = _document(AbsenceDocuments.SKIPPED, upstream=_document(AbsenceDocuments.UPSTREAM, problem=...))
        assert json.loads(skipped.model_dump_json(exclude={"output": {"upstream": {"problem"}}})) == {"output": kept}

    def test_a_runtime_builds_a_document_from_a_problem(self) -> None:
        """A problem that has a status gives it up, and an upstream absence is never itself a document."""
        problem = Problem.model_validate({**AbsenceDocuments.FAILED["problem"], "status": 422})
        document = AbsenceDocument(
            _absent=True,
            variable_name="reading",
            kind=AbsenceKind.FAILED,
            reason=problem.detail,
            producing_pipe="read_group",
            problem=problem.without_status(),
        )

        assert document.as_wire() == AbsenceDocuments.FAILED
        assert problem.status == 422
        with pytest.raises(ValidationError, match="not an 'AbsenceDocument'"):
            Absence(variable_name="report", kind=AbsenceKind.SKIPPED, reason="Skipped.", upstream=document)

    @pytest.mark.parametrize(
        ("topic", "value", "is_absence"),
        [
            ("a document", AbsenceDocuments.FAILED, True),
            ("a marked object that breaks the rules", {"_absent": True}, True),
            ("a value whose concept has fields of the same names", {"absent": True, "kind": "failed", "reason": "Ill"}, False),
            ("an upstream absence", AbsenceDocuments.UPSTREAM, False),
            ("a marker that is not true", {"_absent": False}, False),
            ("a marker that is the number one", {"_absent": 1}, False),
            ("a marker that is a string", {"_absent": "true"}, False),
            ("a list", [AbsenceDocuments.FAILED], False),
            ("a text", "_absent", False),
            ("null", None, False),
        ],
    )
    def test_the_marker_alone_tells_an_absence(self, topic: str, value: object, is_absence: bool) -> None:
        assert is_absence_document(value) is is_absence, topic

    @pytest.mark.parametrize("mode", ["validation", "serialization"])
    def test_the_json_schema_states_the_members(self, mode: Any) -> None:
        """A server embedding the model publishes its members under their wire names, not an opaque object."""
        schema = AbsenceDocument.model_json_schema(mode=mode)
        assert set(schema["properties"]) == {"_absent", "variable_name", "kind", "reason", "producing_pipe", "problem", "upstream"}
        assert set(schema["required"]) == {"_absent", "variable_name", "kind", "reason"}

    def test_a_list_with_gaps_reads_each_entry_by_its_marker(self) -> None:
        """Every slot keeps its place, a gap is never read as a value that would accept it, and the list dumps back unchanged."""
        wire = [{"readings": ["1204"]}, AbsenceDocuments.FAILED, {}, AbsenceDocuments.NOT_ATTEMPTED, {"absent": True, "kind": "failed"}]
        result = _ListResult.model_validate({"output": wire})

        assert [isinstance(entry, AbsenceDocument) for entry in result.output] == [is_absence_document(entry) for entry in wire]
        assert [type(entry) for entry in result.output] == [_Reading, AbsenceDocument, _Reading, AbsenceDocument, _Reading]
        assert result.model_dump(mode="json", exclude_unset=True) == {"output": wire}
        assert _ListResult.model_validate_json(result.model_dump_json()) == result

    @pytest.mark.parametrize("mode", ["validation", "serialization"])
    def test_the_json_schema_of_a_list_with_gaps_accepts_a_gap_the_value_accepts_too(self, mode: Any) -> None:
        """The standard's page publishes an entry as `anyOf` the two, the value first: `oneOf` refuses a gap that both branches match."""
        items = _ListResult.model_json_schema(mode=mode)["properties"]["output"]["items"]
        assert items == {"anyOf": [{"$ref": "#/$defs/_Reading"}, {"$ref": "#/$defs/AbsenceDocument"}]}

    def test_a_list_with_gaps_is_built_from_models(self) -> None:
        gap = AbsenceDocument.model_validate(AbsenceDocuments.NOT_ATTEMPTED)
        result = _ListResult(output=[_Reading(readings=["1204"]), gap])

        assert result.output[1] is gap
        assert result.model_dump(mode="json") == {"output": [{"readings": ["1204"]}, AbsenceDocuments.NOT_ATTEMPTED]}

    def test_a_gap_that_breaks_a_rule_is_refused_as_a_gap(self) -> None:
        """A marked entry is a gap whatever else it holds, so the refusal names the gap's fault and never tries it as a value."""
        with pytest.raises(ValidationError) as caught:
            _ListResult.model_validate({"output": [{}, _document(AbsenceDocuments.NOT_ATTEMPTED, reason=...)]})
        assert [error["loc"] for error in caught.value.errors()] == [("output", 1, "gap", "reason")]
