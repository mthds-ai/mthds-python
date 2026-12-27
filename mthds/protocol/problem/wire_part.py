"""The base of the models that read a document of the protocol whose members are left out rather than written as `null`.

The problem document (`mthds.protocol.problem.models`) and the absence document
(`mthds.protocol.absence`) share these rules, and a module of their own lets both use them.
"""

from __future__ import annotations

from typing import Any, cast

from pydantic import BaseModel, ConfigDict, SerializerFunctionWrapHandler, model_serializer, model_validator
from pydantic_core import to_jsonable_python


class WirePart(BaseModel):
    """A part of such a document: open to undeclared members, closed to `null` declared ones.

    The protocol leaves a member with no value out and never writes it as `null`, so a declared
    member given as `null` is a mistyped member, and the document holding it does not validate.
    """

    model_config = ConfigDict(extra="allow")

    @model_validator(mode="before")
    @classmethod
    def _refuse_null_members(cls, data: object) -> object:
        if not isinstance(data, dict):
            return data
        members = cast("dict[str, Any]", data)
        for field_name, field in cls.model_fields.items():
            name = field.alias or field_name
            if name in members and members[name] is None:
                msg = f"The member '{name}' is null; a member with no value is left out."
                raise ValueError(msg)
        return members

    @model_serializer(mode="wrap")
    def _dump_under_wire_names(self, handler: SerializerFunctionWrapHandler):
        """Leave the members with no value out of pydantic's own dump, and name the others as the wire does.

        Pydantic calls this for every part it meets, so a part nested in another model dumps the same
        way, and the caller's `include` and `exclude` apply at every depth. A `null` inside an
        undeclared member stays. The return is unannotated so that pydantic keeps the model's own
        serialization schema.
        """
        dumped: dict[str, Any] = handler(self)
        undeclared = self.model_extra or {}
        members: dict[str, Any] = {}
        declared_keys: set[str] = set()
        for field_name, field in type(self).model_fields.items():
            name = field.alias or field_name
            # Pydantic uses the wire name only when it dumps by alias.
            key = name if name in dumped else field_name
            if key not in dumped:
                continue
            declared_keys.add(key)
            # An undeclared member may bear the Python name of a field whose wire name differs, such as
            # an `absent` beside `_absent`. Pydantic then keeps only the undeclared one under that key.
            is_overwritten = key != name and key in undeclared
            value = _wire_value(getattr(self, field_name)) if is_overwritten else dumped[key]
            if value is not None:
                members[name] = value
        members.update({key: value for key, value in dumped.items() if key in undeclared or key not in declared_keys})
        return members

    def as_wire(self) -> dict[str, Any]:
        """The members this was read or built from, in JSON types, undeclared members included.

        The members are written by walking the model, each declared member that was set in the order
        the model declares it, under its name on the wire, then each undeclared one, rather than
        through pydantic's serializer, which refuses a value nested past its own depth limit of a few
        hundred levels as a circular reference. A reader accepts a body nested up to
        `mthds.protocol.problem.answers.MAX_BODY_NESTING`, so every problem it reads can be written back.
        """
        wire: dict[str, Any] = {}
        for field_name, field in type(self).model_fields.items():
            if field_name in self.model_fields_set:
                wire[field.alias or field_name] = _wire_value(getattr(self, field_name))
        for name, value in (self.model_extra or {}).items():
            wire[name] = _wire_value(value)
        return wire


def _wire_value(value: Any) -> Any:
    """A member's value in JSON types, a container walked one level per call, with no depth limit of its own."""
    if isinstance(value, WirePart):
        return value.as_wire()
    if isinstance(value, dict):
        wire_object: dict[str, Any] = {}
        for key, item in cast("dict[str, Any]", value).items():
            wire_object[key] = _wire_value(item)
        return wire_object
    if isinstance(value, list | tuple):
        wire_array: list[Any] = []
        for item in cast("list[Any] | tuple[Any, ...]", value):
            wire_array.append(_wire_value(item))
        return wire_array
    # A string, a member of a string enum among them, a number, a boolean or null is already a JSON value.
    if value is None or isinstance(value, str | int | float):
        return value
    return to_jsonable_python(value)
