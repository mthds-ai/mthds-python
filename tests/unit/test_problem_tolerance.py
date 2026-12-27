from typing import NamedTuple

import pytest

from mthds.protocol.problem.registry import CORE_CODE_SPECS, CoreCode
from mthds.protocol.problem.tolerance import is_tolerable_code
from tests.unit.test_data import VendoredRegistry


class _ExtensionEntry(NamedTuple):
    """An extension registry's own entry type, which is no `CodeSpec`."""

    title: str
    tolerable: bool


_EXTENSION_ENTRIES = {
    "acme.storage.unavailable": _ExtensionEntry(title="Storage down", tolerable=True),
    "acme.config.invalid": _ExtensionEntry(title="Bad configuration", tolerable=False),
    # No extension owns a core code, so what this says of one is ignored.
    "run.cancelled": _ExtensionEntry(title="Not theirs", tolerable=True),
}


class TestProblemTolerance:
    def test_every_core_code_answers_as_the_snapshot_states(self) -> None:
        """An entry that does not state `tolerable` is not tolerable, and one that does is read as stated."""
        stated = {entry["code"]: entry.get("tolerable", False) for entry in VendoredRegistry.SNAPSHOT["codes"]}
        assert {code: spec.tolerable for code, spec in CORE_CODE_SPECS.items()} == stated
        assert {code: is_tolerable_code(code) for code in CORE_CODE_SPECS} == stated
        assert set(stated.values()) == {True, False}

    @pytest.mark.parametrize(
        ("topic", "code", "is_tolerable"),
        [
            ("content the provider refused", CoreCode.MODEL_CONTENT_REFUSED, True),
            ("a refused credential, a failure of the provider", CoreCode.PROVIDER_CREDENTIAL_REFUSED, True),
            ("a model the deployment does not serve", CoreCode.MODEL_UNAVAILABLE, False),
            ("a core code an extension claims to tolerate", "run.cancelled", False),
            ("an extension code its registry tolerates", "acme.storage.unavailable", True),
            ("an extension code its registry does not tolerate", "acme.config.invalid", False),
            ("a code no registry holds", "acme.storage.corrupted", False),
        ],
    )
    def test_a_code_is_asked_of_its_own_registry(self, topic: str, code: str, is_tolerable: bool) -> None:
        assert is_tolerable_code(code, _EXTENSION_ENTRIES) is is_tolerable, topic

    def test_an_extension_code_is_not_tolerable_without_its_registry(self) -> None:
        assert is_tolerable_code("acme.storage.unavailable") is False
