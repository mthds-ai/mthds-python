import pytest

from mthds.protocol.input_form import DocumentField, PipeInputFormDescriptor, TextField
from mthds.protocol.intent_hints import (
    INTENT_WORD_SITES,
    PIPE_HINT_KEYS,
    VALUE_HINT_KEYS,
    FocusWord,
    HintKey,
    IntentSiteClass,
    IntentWord,
    PartWord,
    RoleWord,
    StageWord,
    StakesWord,
    TaskWord,
    intent_word_applies_to,
    is_focus_word,
    is_pipe_hint_key,
    is_stage_word,
    is_stakes_word,
    is_task_word,
    is_value_hint_key,
)


class TestProtocolIntentHints:
    @pytest.mark.parametrize(
        ("vocabulary", "words"),
        [
            pytest.param(HintKey, ["intent", "role", "part", "stage", "task", "focus", "stakes"], id="keys"),
            pytest.param(
                IntentWord,
                ["prose", "label", "rating", "quantity", "code", "identifier", "question", "photo", "screenshot", "scan", "webpage"],
                id="intent",
            ),
            pytest.param(RoleWord, ["subject", "context", "guidance", "reference", "setting"], id="role"),
            pytest.param(PartWord, ["title", "summary", "verdict", "metric", "body", "evidence", "detail"], id="part"),
            pytest.param(IntentSiteClass, ["text", "number", "image", "document"], id="site-classes"),
            pytest.param(StageWord, ["intake", "research", "analysis", "judgment", "drafting", "delivery", "review", "support"], id="stage"),
            pytest.param(
                TaskWord,
                [
                    "extraction",
                    "classification",
                    "scoring",
                    "comparison",
                    "decision",
                    "summarization",
                    "writing",
                    "translation",
                    "transformation",
                    "consolidation",
                    "planning",
                    "verification",
                    "ranking",
                    "calculation",
                    "inspection",
                ],
                id="task",
            ),
            pytest.param(FocusWord, ["key", "standard", "minor"], id="focus"),
            pytest.param(StakesWord, ["high"], id="stakes"),
        ],
    )
    def test_the_vocabularies_are_the_ones_pinned_at_11_2_0(
        self,
        vocabulary: type[HintKey | IntentWord | RoleWord | PartWord | IntentSiteClass | StageWord | TaskWord | FocusWord | StakesWord],
        words: list[str],
    ):
        """Pinned deliberately: each enumeration copies a vocabulary of the standard's intent-hints page as `11.2.0` pins it."""
        assert [member.value for member in vocabulary] == words

    def test_the_keys_split_into_value_keys_and_pipe_keys(self):
        """The value keys ride a concept, a field or a slot, the pipe keys a pipe's own `hints`, and no key is both."""
        assert [key.value for key in VALUE_HINT_KEYS] == ["intent", "role", "part"]
        assert [key.value for key in PIPE_HINT_KEYS] == ["stage", "task", "focus", "stakes"]
        assert [key.is_pipe_key for key in HintKey] == [False, False, False, True, True, True, True]

    @pytest.mark.parametrize(
        ("key", "is_value_key", "is_pipe_key"),
        [
            pytest.param("intent", True, False, id="intent"),
            pytest.param("part", True, False, id="part"),
            pytest.param("stage", False, True, id="stage"),
            pytest.param("stakes", False, True, id="stakes"),
            pytest.param("mood", False, False, id="an-unknown-key"),
            pytest.param("Stage", False, False, id="a-key-in-capitals"),
        ],
    )
    def test_a_key_reads_as_the_group_it_belongs_to(self, key: str, is_value_key: bool, is_pipe_key: bool):
        """`is_value_hint_key` and `is_pipe_hint_key` answer from the keys, and a key this version does not define is in neither group."""
        assert is_value_hint_key(key) is is_value_key
        assert is_pipe_hint_key(key) is is_pipe_key

    @pytest.mark.parametrize(
        ("word", "stage", "task", "focus", "stakes"),
        [
            pytest.param("intake", True, False, False, False, id="intake"),
            pytest.param("decision", False, True, False, False, id="decision"),
            pytest.param("key", False, False, True, False, id="key"),
            pytest.param("high", False, False, False, True, id="high"),
            pytest.param("review", True, False, False, False, id="review-is-a-stage-not-a-task"),
            pytest.param("verification", False, True, False, False, id="verification"),
            pytest.param("consolidation", False, True, False, False, id="consolidation"),
            pytest.param("guessing", False, False, False, False, id="an-unknown-word"),
            pytest.param("low", False, False, False, False, id="stakes-has-high-alone"),
            pytest.param("Key", False, False, False, False, id="a-word-in-capitals"),
        ],
    )
    def test_a_pipe_word_belongs_to_its_vocabulary(self, word: str, stage: bool, task: bool, focus: bool, stakes: bool):
        """Each guard answers from its own vocabulary, so a word warned about as unknown is one no guard admits."""
        assert (is_stage_word(word), is_task_word(word), is_focus_word(word), is_stakes_word(word)) == (stage, task, focus, stakes)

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
