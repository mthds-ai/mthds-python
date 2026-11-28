"""The reasons of `method.package_invalid` that a manifest's own keys give.

The core registry types `method.package_invalid`'s `reason` as an open identifier, so its
generated parameters model reads it as a `str`; the manifest format names these values in its
rules for `result_line` and `examples` (`docs/spec/manifest-format.md`, "Result Line" and
"Example Inputs"), and this enumeration names them once for every runtime that reports them.
"""

from enum import StrEnum


class ManifestPackageReason(StrEnum):
    """The `reason` a runtime reports, under `method.package_invalid`, for a manifest breaking a rule of `result_line` or `examples`.

    `MethodsManifest` checks the three rules a manifest can break on its own, and
    `ManifestValidationError.reason` names which one it broke. `example_invalid` judges an example
    file's contents against the main pipe's inputs, which only a runtime holding the method's tree
    and its resolved library can do, so this package never raises it and a runtime reports it with
    the file's tree path. An `examples` entry naming no file of the tree is no package rule but
    `method.resource_missing`, and has no member here.
    """

    RESULT_LINE_INVALID = "result_line_invalid"
    """`result_line` is empty, does not parse as a Jinja2 template, or reads a free variable whose root is not `output`."""
    RESULT_LINE_WITHOUT_MAIN_PIPE = "result_line_without_main_pipe"
    """`result_line` is declared without the manifest's own `main_pipe`, whose output it reads."""
    EXAMPLE_INVALID = "example_invalid"
    """An example file is not a valid set of inputs for the main pipe."""
    EXAMPLES_WITHOUT_MAIN_PIPE = "examples_without_main_pipe"
    """`examples` is declared without the manifest's own `main_pipe`, whose inputs the examples fill."""
