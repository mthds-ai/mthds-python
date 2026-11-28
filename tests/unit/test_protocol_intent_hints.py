import pytest

from mthds.protocol.input_form import PipeInputFormDescriptor, TextField
from mthds.protocol.intent_hints import HintKey, IntentWord, PartWord, RoleWord


class TestProtocolIntentHints:
    @pytest.mark.parametrize(
        ("vocabulary", "words"),
        [
            pytest.param(HintKey, ["intent", "role", "part"], id="keys"),
            pytest.param(
                IntentWord, ["prose", "label", "rating", "quantity", "code", "identifier", "question", "photo", "screenshot", "scan"], id="intent"
            ),
            pytest.param(RoleWord, ["subject", "context", "guidance", "reference", "setting"], id="role"),
            pytest.param(PartWord, ["title", "summary", "verdict", "metric", "body", "evidence", "detail"], id="part"),
        ],
    )
    def test_the_vocabularies_are_the_ones_pinned_at_9_2_0(self, vocabulary: type[HintKey | IntentWord | RoleWord | PartWord], words: list[str]):
        """Pinned deliberately: each enumeration copies a vocabulary of the standard's intent-hints page as `9.2.0` pins it."""
        assert [member.value for member in vocabulary] == words

    def test_a_hints_map_stays_content_lenient(self):
        """The vocabularies type what a consumer compares against: a word they do not list still rides a node's `hints`."""
        node = {"kind": "text", "name": "nda", "required": True, "presence": "plain", "gating": True, "hints": {"role": "witness", "part": "title"}}
        field = PipeInputFormDescriptor.model_validate({"fields": [node]}).fields[0]
        assert isinstance(field, TextField)
        assert field.hints is not None
        assert field.hints[HintKey.ROLE] == "witness"
        assert field.hints[HintKey.PART] == PartWord.TITLE
