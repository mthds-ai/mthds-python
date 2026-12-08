import pytest

from mthds.protocol.input_form import DocumentField, PipeInputFormDescriptor, TextField
from mthds.protocol.intent_hints import (
    INTENT_WORD_SITES,
    HintKey,
    IntentSiteClass,
    IntentWord,
    PartWord,
    RoleWord,
    intent_word_applies_to,
)


class TestProtocolIntentHints:
    @pytest.mark.parametrize(
        ("vocabulary", "words"),
        [
            pytest.param(HintKey, ["intent", "role", "part"], id="keys"),
            pytest.param(
                IntentWord,
                ["prose", "label", "rating", "quantity", "code", "identifier", "question", "photo", "screenshot", "scan", "webpage"],
                id="intent",
            ),
            pytest.param(RoleWord, ["subject", "context", "guidance", "reference", "setting"], id="role"),
            pytest.param(PartWord, ["title", "summary", "verdict", "metric", "body", "evidence", "detail"], id="part"),
            pytest.param(IntentSiteClass, ["text", "number", "image", "document"], id="site-classes"),
        ],
    )
    def test_the_vocabularies_are_the_ones_pinned_at_11_1_0(
        self, vocabulary: type[HintKey | IntentWord | RoleWord | PartWord | IntentSiteClass], words: list[str]
    ):
        """Pinned deliberately: each enumeration copies a vocabulary of the standard's intent-hints page as `11.1.0` pins it."""
        assert [member.value for member in vocabulary] == words

    def test_every_intent_word_states_the_sites_it_applies_to(self):
        """The applicability table copies the "Applies to" column of the standard's intent vocabulary, in its order."""
        assert list(INTENT_WORD_SITES) == list(IntentWord)
        assert {word.value: [site.value for site in sites] for word, sites in INTENT_WORD_SITES.items()} == {
            "prose": ["text"],
            "label": ["text"],
            "rating": ["number"],
            "quantity": ["number"],
            "code": ["text"],
            "identifier": ["text"],
            "question": ["text"],
            "photo": ["image"],
            "screenshot": ["image"],
            "scan": ["image", "document"],
            "webpage": ["document"],
        }

    @pytest.mark.parametrize(
        ("word", "site", "applies"),
        [
            pytest.param("webpage", IntentSiteClass.DOCUMENT, True, id="webpage-on-a-document"),
            # On an image-valued, text-valued or number-valued site the word is inapplicable: a consumer
            # ignores it, and a validating implementation warns about it rather than refusing it.
            pytest.param("webpage", IntentSiteClass.IMAGE, False, id="webpage-on-an-image"),
            pytest.param("webpage", IntentSiteClass.TEXT, False, id="webpage-on-a-text"),
            pytest.param("webpage", IntentSiteClass.NUMBER, False, id="webpage-on-a-number"),
            pytest.param("scan", IntentSiteClass.IMAGE, True, id="scan-on-an-image"),
            pytest.param("scan", IntentSiteClass.DOCUMENT, True, id="scan-on-a-document"),
            pytest.param("scan", IntentSiteClass.TEXT, False, id="scan-on-a-text"),
            pytest.param("hologram", IntentSiteClass.TEXT, False, id="unknown-word-on-a-text"),
            pytest.param("hologram", IntentSiteClass.NUMBER, False, id="unknown-word-on-a-number"),
            pytest.param("hologram", IntentSiteClass.IMAGE, False, id="unknown-word-on-an-image"),
            pytest.param("hologram", IntentSiteClass.DOCUMENT, False, id="unknown-word-on-a-document"),
        ],
    )
    def test_an_intent_word_applies_to_the_sites_the_standard_names(self, word: str, site: IntentSiteClass, applies: bool):
        """`intent_word_applies_to` answers from the table, and a word this version does not define applies to no site."""
        assert intent_word_applies_to(word, site) is applies

    def test_a_webpage_hint_rides_a_document_node(self):
        """A document node carrying `webpage` parses, and its word reads as the `IntentWord` that applies to a document."""
        node = {"kind": "document", "name": "page", "required": True, "presence": "plain", "gating": True, "hints": {"intent": "webpage"}}
        field = PipeInputFormDescriptor.model_validate({"fields": [node]}).fields[0]
        assert isinstance(field, DocumentField)
        assert field.hints is not None
        assert IntentWord(field.hints[HintKey.INTENT]) == IntentWord.WEBPAGE
        assert intent_word_applies_to(field.hints[HintKey.INTENT], IntentSiteClass.DOCUMENT)

    def test_a_hints_map_stays_content_lenient(self):
        """The vocabularies type what a consumer compares against: a word they do not list still rides a node's `hints`."""
        node = {"kind": "text", "name": "nda", "required": True, "presence": "plain", "gating": True, "hints": {"role": "witness", "part": "title"}}
        field = PipeInputFormDescriptor.model_validate({"fields": [node]}).fields[0]
        assert isinstance(field, TextField)
        assert field.hints is not None
        assert field.hints[HintKey.ROLE] == "witness"
        assert field.hints[HintKey.PART] == PartWord.TITLE
