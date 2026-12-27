"""Which failures the output marker `??` tolerates, asked from a problem's code.

Mirrors "Tolerable Codes" of the standard's error registry page. The core registry states it for each
core code (`CodeSpec.tolerable`), and the owner of an extension prefix states it for its own codes, in
its own registry, which this package does not hold.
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
