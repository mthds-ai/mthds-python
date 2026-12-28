from typing import NamedTuple

import pytest

from mthds.protocol.problem.registry import CORE_CODE_SPECS, CoreCode
from mthds.protocol.problem.tolerance import is_batch_stopping_code, is_tolerable_code
from tests.unit.test_data import VendoredRegistry


class _ExtensionEntry(NamedTuple):
    """An extension registry's own entry type, which is no `CodeSpec`."""

    title: str
    tolerable: bool
    stops_batch: bool = False


_EXTENSION_ENTRIES = {
    "acme.storage.unavailable": _ExtensionEntry(title="Storage down", tolerable=True),
    "acme.config.invalid": _ExtensionEntry(title="Bad configuration", tolerable=False),
    "acme.billing.credit_exhausted": _ExtensionEntry(title="Credit spent", tolerable=True, stops_batch=True),
    # An entry that breaks the registry's rule: only a tolerable code may stop a batch.
    "acme.config.expired": _ExtensionEntry(title="Expired configuration", tolerable=False, stops_batch=True),
    # No extension owns a core code, so what this says of one is ignored.
    "run.cancelled": _ExtensionEntry(title="Not theirs", tolerable=True, stops_batch=True),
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

    def test_every_core_code_says_whether_it_stops_a_batch_as_the_snapshot_states(self) -> None:
        """An entry that does not state `stops_batch` does not stop one, and only a tolerable code does."""
        stated = {entry["code"]: entry.get("stops_batch", False) for entry in VendoredRegistry.SNAPSHOT["codes"]}
        assert {code: spec.stops_batch for code, spec in CORE_CODE_SPECS.items()} == stated
        assert {code: is_batch_stopping_code(code) for code in CORE_CODE_SPECS} == stated
        assert {code for code, stops in stated.items() if stops} == {CoreCode.ACCOUNT_QUOTA_EXHAUSTED, CoreCode.PROVIDER_QUOTA_EXHAUSTED}
        assert all(spec.tolerable for spec in CORE_CODE_SPECS.values() if spec.stops_batch)

    @pytest.mark.parametrize(
        ("topic", "code", "is_stopping"),
        [
            ("a spent quota of the provider", CoreCode.PROVIDER_QUOTA_EXHAUSTED, True),
            ("a rate limit, which may end while the batch runs", CoreCode.PROVIDER_RATE_LIMITED, False),
            ("a core code an extension claims to stop a batch", "run.cancelled", False),
            ("an extension code its registry says stops a batch", "acme.billing.credit_exhausted", True),
            ("an extension code its registry only tolerates", "acme.storage.unavailable", False),
            ("an extension code that stops a batch and is not tolerable", "acme.config.expired", False),
            ("a code no registry holds", "acme.storage.corrupted", False),
        ],
    )
    def test_a_batch_stops_on_what_the_code_s_own_registry_says(self, topic: str, code: str, is_stopping: bool) -> None:
        assert is_batch_stopping_code(code, _EXTENSION_ENTRIES) is is_stopping, topic

    def test_an_extension_code_stops_no_batch_without_its_registry(self) -> None:
        assert is_batch_stopping_code("acme.billing.credit_exhausted") is False
