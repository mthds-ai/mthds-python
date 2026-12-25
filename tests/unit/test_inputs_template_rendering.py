"""The projection's public entry point, on the ground the fixture corpus cannot cover.

The corpus pins the bytes for every captured pipe, which is the deliverable; what it cannot pin is
the behaviour on a form the capture holds no example of — a pipe that declares no inputs at all —
or the entry point's own contract on the format it is asked for. Those are stated here.
"""

import json
from typing import Any

import pytest

from mthds.protocol.input_form import InputFormField, PipeInputFormDescriptor
from mthds.protocol.inputs_template import (
    ENVELOPE_CONTENT_KEY,
    InputsTemplateFormat,
    format_slot_signature,
    keeps_envelope,
    project_inputs_template,
    render_inputs_template,
)
from tests.unit.test_data import AudioFormCases, CompactSlotCases, SlotSignatureCases

EMPTY_DESCRIPTOR = PipeInputFormDescriptor(fields=[])


class TestInputsTemplateRendering:
    @pytest.mark.parametrize("explicit", [False, True])
    def test_a_pipe_declaring_no_inputs_projects_to_an_empty_template(self, explicit: bool) -> None:
        # An empty input form is a valid form, and the projection says so rather than refusing: the
        # reference engine's own renderer is the one that raises on a pipe with no inputs.
        assert project_inputs_template(descriptor=EMPTY_DESCRIPTOR, explicit=explicit) == {}
        assert render_inputs_template(descriptor=EMPTY_DESCRIPTOR, explicit=explicit, output_format=InputsTemplateFormat.JSON) == "{}"
        assert render_inputs_template(descriptor=EMPTY_DESCRIPTOR, explicit=explicit, output_format=InputsTemplateFormat.TOML) == ""

    def test_the_format_is_accepted_in_its_wire_spelling(self) -> None:
        # It arrives as a plain string from a CLI flag or a request field — the parity suite passes
        # one — and a `str` naming a format must render the document its member renders.
        rendered_from_wire = render_inputs_template(descriptor=EMPTY_DESCRIPTOR, explicit=False, output_format="json")  # type: ignore[arg-type]
        assert rendered_from_wire == render_inputs_template(descriptor=EMPTY_DESCRIPTOR, explicit=False, output_format=InputsTemplateFormat.JSON)

    def test_an_unknown_format_is_refused_rather_than_rendered_empty(self) -> None:
        # The alternative is a match that falls through every arm and hands back `None`, which reads
        # downstream as a template with no content rather than as a caller error.
        with pytest.raises(ValueError, match="yaml"):
            render_inputs_template(descriptor=EMPTY_DESCRIPTOR, explicit=False, output_format="yaml")  # type: ignore[arg-type]

    @pytest.mark.parametrize(("topic", "field", "expected"), SlotSignatureCases.SIGNATURES)
    def test_a_slot_signature_is_rebuilt_from_the_descriptor_alone(self, topic: str, field: InputFormField, expected: str) -> None:
        # The `# concept: …` comment a compact TOML template carries is io-ref notation, and a client
        # projection has only the descriptor to rebuild it from: the concept reference, the `list`
        # node's own count, and the authored presence marker.
        assert format_slot_signature(field=field) == expected, topic
        # And the case is a slot a real payload could carry: without this, the notation is pinned
        # against field combinations the standard's own parse rejects.
        assert PipeInputFormDescriptor(fields=[field]).fields == [field], topic

    @pytest.mark.parametrize(("topic", "field", "expected"), CompactSlotCases.ENVELOPE_RETENTION)
    def test_a_plural_slot_keeps_its_envelope_on_the_same_terms_as_the_single_one(self, topic: str, field: InputFormField, expected: bool) -> None:
        # What a shaper is handed at a plural slot is one element at a time, so the envelope question
        # is the element's. The corpus captures no plural native slot at all, which is why the rule is
        # stated here: without it `native.Date[]` unwraps to a bare array of the very objects a single
        # `native.Date` keeps its envelope to avoid, and the template no longer runs.
        assert keeps_envelope(node=field) is expected, topic
        compact = project_inputs_template(descriptor=PipeInputFormDescriptor(fields=[field]), explicit=False)
        assert (ENVELOPE_CONTENT_KEY in compact[field.name]) is expected, topic

    @pytest.mark.parametrize(("topic", "field", "keeps", "compact"), CompactSlotCases.VERDICT_NATIVES)
    def test_a_verdict_native_keeps_its_envelope_unless_it_is_a_yes_or_no(self, topic: str, field: InputFormField, keeps: bool, compact: Any) -> None:
        # The standard's 3.0.0 natives reach the projection through the descriptor's own kinds, with
        # no table naming them: `Choice` and `Rating` as `object`s, `YesNo` still as a `boolean`. The
        # shared corpus captures them in `scaffold_verdict_natives`; each rule is also held here, so a
        # regression fails by name rather than as a wall of differing bytes.
        assert PipeInputFormDescriptor(fields=[field]).fields == [field], topic
        assert keeps_envelope(node=field) is keeps, topic
        compact_slot = project_inputs_template(descriptor=PipeInputFormDescriptor(fields=[field]), explicit=False)[field.name]
        assert compact_slot == compact, topic
        assert type(compact_slot) is type(compact), topic
        # The order too, which a dict comparison ignores: the pinned native set fixes each field's
        # place, and the TypeScript twin compares this rendered JSON byte for byte.
        rendered = render_inputs_template(descriptor=PipeInputFormDescriptor(fields=[field]), explicit=False, output_format=InputsTemplateFormat.JSON)
        assert rendered == json.dumps({field.name: compact}, indent=2, ensure_ascii=False), topic

    @pytest.mark.parametrize(("topic", "field", "compact"), CompactSlotCases.JSON_SLOTS)
    def test_a_json_slot_compacts_to_the_object_it_carries(self, topic: str, field: InputFormField, compact: Any) -> None:
        # A shaper reads a bare object at a `JSON` position literally, so the compact form is the
        # `json_obj` value itself. The corpus captures the single slot and a refining concept; the
        # plural slot it holds no example of is stated here.
        assert PipeInputFormDescriptor(fields=[field]).fields == [field], topic
        assert keeps_envelope(node=field) is False, topic
        assert project_inputs_template(descriptor=PipeInputFormDescriptor(fields=[field]), explicit=False)[field.name] == compact, topic

    @pytest.mark.parametrize("explicit", [False, True])
    def test_a_fixed_count_slot_shows_one_example_element(self, explicit: bool) -> None:
        # A list shows one element whatever count it declares, so a template's size follows the
        # method's text and never the number written in it. The slot's signature states the count.
        template = project_inputs_template(descriptor=PipeInputFormDescriptor(fields=[CompactSlotCases.FIXED_COUNT_SLOT]), explicit=explicit)
        slot: Any = template[CompactSlotCases.FIXED_COUNT_SLOT.name]
        elements: list[dict[str, Any]] = slot[ENVELOPE_CONTENT_KEY] if explicit else slot
        assert len(elements) == 1
        assert elements == [{"label": "label_value"}]

    @pytest.mark.parametrize("explicit", [False, True])
    def test_a_fixed_count_list_inside_a_structure_shows_one_example_element(self, explicit: bool) -> None:
        # The same rule below the top level, where a list is a field of the slot's own structure.
        template = project_inputs_template(descriptor=PipeInputFormDescriptor(fields=[CompactSlotCases.NESTED_FIXED_COUNT_SLOT]), explicit=explicit)
        slot: Any = template[CompactSlotCases.NESTED_FIXED_COUNT_SLOT.name]
        content: dict[str, Any] = slot[ENVELOPE_CONTENT_KEY] if explicit else slot
        assert len(content["tags"]) == 1
        assert content == {"tags": ["tags_item_value"]}

    def test_an_audio_slot_projects_as_a_file_leaf(self) -> None:
        # The shared corpus captures a native `Audio` slot, single and in a list, beside a
        # `Transcript`; this pins the positions it does not reach, an optional concept refining
        # `Audio` and an `audio` node nested in a structure: an `audio` node is a file leaf exactly
        # as an `image` or a `document` is, its compact form the bare URL a shaper takes back and its
        # explicit form the `{url}` content, while a `Transcript` keeps its envelope like every
        # object-shaped native.
        descriptor = PipeInputFormDescriptor.model_validate(AudioFormCases.DESCRIPTOR)
        assert project_inputs_template(descriptor=descriptor, explicit=False) == AudioFormCases.COMPACT_TEMPLATE
        assert project_inputs_template(descriptor=descriptor, explicit=True) == AudioFormCases.EXPLICIT_TEMPLATE
        compact_json = render_inputs_template(descriptor=descriptor, explicit=False, output_format=InputsTemplateFormat.JSON)
        assert compact_json == json.dumps(AudioFormCases.COMPACT_TEMPLATE, indent=2, ensure_ascii=False)
        assert render_inputs_template(descriptor=descriptor, explicit=False, output_format=InputsTemplateFormat.TOML) == AudioFormCases.COMPACT_TOML
