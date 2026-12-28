"""What the error registry says of a failure by its code: whether the output marker `??` tolerates it, and whether it stops a batch.

Mirrors "Tolerable Codes" and "Codes That Stop a Batch" of the standard's error registry page. The core
registry states both for each core code (`CodeSpec.tolerable`, `CodeSpec.stops_batch`), and the owner of
an extension prefix states them for its own codes, in its own registry, which this package does not hold.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, TypeVar, cast

from mthds.protocol.problem.registry import CORE_CODE_SPECS

if TYPE_CHECKING:
    from collections.abc import Mapping

ExtensionCodeT = TypeVar("ExtensionCodeT", bound=str)


class TolerableEntry(Protocol):
    """An entry of a registry that says whether `??` tolerates its code: a `CodeSpec`, or an extension registry's own type."""

    @property
    def tolerable(self) -> bool: ...


class BatchStoppingEntry(TolerableEntry, Protocol):
    """An entry that also says whether a batch stops after a failure with its code: a `CodeSpec`, or an extension registry's own type."""

    @property
    def stops_batch(self) -> bool: ...


def is_tolerable_code(code: str, extension_entries: Mapping[ExtensionCodeT, TolerableEntry] | None = None) -> bool:
    """Whether a pipe whose output is declared `??` turns a failure with this code into an absence.

    Args:
        code: The code of the failure's problem, a core code or an extension one.
        extension_entries: The entries of the extension registries the runtime knows, by code. They
            never change the answer for a core code, which the core registry alone decides.

    Returns:
        What the code's entry states, and `False` for a code that no registry given here holds, since
        a code that says nothing is not tolerable.
    """
    core_spec = CORE_CODE_SPECS.get(code)
    if core_spec is not None:
        return core_spec.tolerable
    entry = cast("Mapping[str, TolerableEntry]", extension_entries or {}).get(code)
    return entry is not None and entry.tolerable


def is_batch_stopping_code(code: str, extension_entries: Mapping[ExtensionCodeT, BatchStoppingEntry] | None = None) -> bool:
    """Whether a batch starts no other item once one of its items failed with this code, since what the items draw on is spent.

    The items left are gaps of the kind `not_attempted` (`mthds.protocol.absence.AbsenceKind`).

    Args:
        code: The code of the failure's problem, a core code or an extension one.
        extension_entries: The entries of the extension registries the runtime knows, by code. They
            never change the answer for a core code, which the core registry alone decides.

    Returns:
        What the code's entry states, and `False` for a code that no registry given here holds. An
        extension entry that says its code stops a batch and is not tolerable breaks the registry's
        rule, and does not stop one: a failure that nothing tolerates fails the batch instead.
    """
    core_spec = CORE_CODE_SPECS.get(code)
    if core_spec is not None:
        return core_spec.stops_batch
    entry = cast("Mapping[str, BatchStoppingEntry]", extension_entries or {}).get(code)
    return entry is not None and entry.tolerable and entry.stops_batch
