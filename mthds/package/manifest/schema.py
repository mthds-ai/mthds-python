import re
import unicodedata
from typing import Any, Final, Self, cast

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from mthds.method_tree.gitignore import check_exclude_patterns
from mthds.package.exceptions import ManifestRuleError
from mthds.package.manifest.package_reason import ManifestPackageReason
from mthds.package.manifest.validation import is_domain_code_valid, is_pipe_code_valid
from mthds.package.semver import parse_constraint, parse_version, version_satisfies

# Semver regex: MAJOR.MINOR.PATCH with optional pre-release and build metadata
SEMVER_PATTERN = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?"
    r"(?:\+([0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$"
)

# Version constraint pattern: supports standard range syntax used by Poetry/uv.
# A single constraint is: optional operator + semver (with optional wildcard minor/patch).
# Multiple constraints can be comma-separated (e.g., ">=1.0.0, <2.0.0").
# Supported forms: "1.0.0", "^1.0.0", "~1.0.0", ">=1.0.0", "<=1.0.0", ">1.0.0", "<1.0.0",
# "==1.0.0", "!=1.0.0", ">=1.0.0, <2.0.0", "*", "1.*", "1.0.*"
_SINGLE_CONSTRAINT = (
    r"(?:"
    r"\*"  # wildcard: *
    r"|(?:(?:\^|~|>=?|<=?|==|!=)?(?:0|[1-9]\d*)(?:\.(?:0|[1-9]\d*|\*)(?:\.(?:0|[1-9]\d*|\*))?)?)"  # [op]MAJOR[.MINOR[.PATCH]]
    r"(?:-(?:(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?)"  # optional prerelease
)
VERSION_CONSTRAINT_PATTERN = re.compile(rf"^{_SINGLE_CONSTRAINT}(?:\s*,\s*{_SINGLE_CONSTRAINT})*$")

# Address pattern: must contain at least one dot before a slash (hostname pattern)
# e.g. "github.com/org/repo", "example.io/pkg"
# The host's first label ends at its first dot; the labels after it may hold more dots.
ADDRESS_PATTERN = re.compile(r"^[a-zA-Z0-9._-][a-zA-Z0-9_-]*\.[a-zA-Z0-9._-]+/[a-zA-Z0-9._/-]+$")

RESERVED_DOMAINS: frozenset[str] = frozenset({"native", "mthds", "pipelex"})

MTHDS_STANDARD_VERSION: Final[str] = "14.0.0"
"""The MTHDS standard version this library implements.

This is a copy of a cut made by the standard, and the only place this library
states it. One number versions the language, the native concept set, the
`METHODS.toml` and `methods.lock` formats, the library crate format and the
namespace resolution rules — see https://mthds.ai/latest/spec/versioning/ ("The
Standard Version") for what bumps it, and for the rule that resolves the pinned
native set an implementation of this version materializes.

Two artifacts carry it and mean different things: a manifest's `mthds_version`
is a *constraint*, evaluated against this value by
`is_mthds_version_satisfied`, and a library crate's `mthds_version` is a *stamp*
of the value the crate was normalized against.
"""

# Method name: snake_case, 2-25 chars, must start with a letter
METHOD_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9_]{1,24}$")

# Category: a lowercase slug, the standard's pattern as it spells it, which holds for an entry as a whole
CATEGORY_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def is_valid_method_name(name: str) -> bool:
    """Check if a method name is valid (2-25 lowercase snake_case chars, starts with letter, allows digits/underscores)."""
    return METHOD_NAME_PATTERN.match(name) is not None


def is_valid_category(category: str) -> bool:
    """Check if a category is a lowercase slug: runs of lowercase ASCII letters and digits joined by single hyphens.

    It uses `fullmatch` because the pattern holds for the entry as a whole, and with `match` the `$`
    would also let through an entry ending in a line feed.
    """
    return CATEGORY_PATTERN.fullmatch(category) is not None


def is_reserved_domain_path(domain_path: str) -> bool:
    """Check if a domain path starts with a reserved domain segment."""
    first_segment = domain_path.split(".", maxsplit=1)[0]
    return first_segment in RESERVED_DOMAINS


def is_valid_semver(version: str) -> bool:
    """Check if a version string is valid semver."""
    return SEMVER_PATTERN.match(version) is not None


def is_valid_version_constraint(constraint: str) -> bool:
    """Check if a version constraint string is valid.

    Supports standard range syntax used by Poetry/uv:
    - Exact: "1.0.0"
    - Caret: "^1.0.0" (compatible release)
    - Tilde: "~1.0.0" (approximately compatible)
    - Comparison: ">=1.0.0", "<=1.0.0", ">1.0.0", "<1.0.0", "==1.0.0", "!=1.0.0"
    - Compound: ">=1.0.0, <2.0.0"
    - Wildcard: "*", "1.*", "1.0.*"
    """
    return VERSION_CONSTRAINT_PATTERN.match(constraint.strip()) is not None


def is_mthds_version_satisfied(constraint: str) -> bool:
    """Check whether the standard version this library implements satisfies a manifest constraint.

    A manifest's `mthds_version` is evaluated against `MTHDS_STANDARD_VERSION`
    and against nothing else — never against the release version of this
    package, of a runner, or of the protocol, which are separate numbers moving
    on separate cadences (https://mthds.ai/latest/spec/versioning/).

    Evaluating the constraint is deliberately not part of parsing a manifest: a
    package declaring a standard version this runtime does not implement is a
    well-formed manifest, and what to do about it — warn, refuse to load, refuse
    to validate — is the runtime's call.

    Args:
        constraint: The `mthds_version` constraint from a manifest (e.g. ">=2.0.0").

    Returns:
        True if the implemented standard version satisfies the constraint.

    Raises:
        SemVerError: If the constraint is not a parsable version constraint.
    """
    parsed_constraint = parse_constraint(constraint)
    return version_satisfies(parse_version(MTHDS_STANDARD_VERSION), constraint=parsed_constraint)


def is_valid_address(address: str) -> bool:
    """Check if an address contains at least one dot before a slash (hostname pattern)."""
    return ADDRESS_PATTERN.match(address) is not None


class DomainExports(BaseModel):
    """Exports for a single domain within a package."""

    model_config = ConfigDict(extra="forbid")

    pipes: list[str] = Field(default_factory=list)

    @field_validator("pipes")
    @classmethod
    def validate_pipes(cls, pipes: list[str]) -> list[str]:
        for pipe_name in pipes:
            if not is_pipe_code_valid(pipe_name):
                msg = f"Invalid pipe name '{pipe_name}' in [exports]. Pipe names must be in snake_case."
                raise ValueError(msg)
        return pipes


def _walk_exports_table(table: dict[str, Any], prefix: str = "") -> dict[str, dict[str, Any]]:
    """Recursively walk nested exports sub-tables to reconstruct dotted domain paths.

    Given a TOML structure like:
        [exports.legal.contracts]
        pipes = ["extract_clause"]

    This produces {"legal.contracts": {"pipes": ["extract_clause"]}}.
    """
    result: dict[str, dict[str, Any]] = {}

    for key, value in table.items():
        current_path = f"{prefix}.{key}" if prefix else str(key)

        if isinstance(value, dict):
            value_dict = cast("dict[str, Any]", value)
            if "pipes" in value_dict:
                pipes_value: Any = value_dict["pipes"]
                if not isinstance(pipes_value, list):
                    msg = f"'pipes' in domain '{current_path}' must be a list, got {type(pipes_value).__name__}"
                    raise ValueError(msg)
                pipes_list = cast("list[str]", pipes_value)
                result[current_path] = {"pipes": pipes_list}

                # Also recurse into remaining sub-tables (a domain can have both pipes and sub-domains)
                for sub_key, sub_value in value_dict.items():
                    if sub_key != "pipes" and isinstance(sub_value, dict):
                        sub_dict = cast("dict[str, Any]", {sub_key: sub_value})
                        result.update(_walk_exports_table(sub_dict, prefix=current_path))
            else:
                result.update(_walk_exports_table(value_dict, prefix=current_path))

    return result


_KNOWN_TOP_LEVEL_KEYS = frozenset({"package", "exports"})


class MethodsManifest(BaseModel):
    """The METHODS.toml package manifest model.

    Can be constructed in two ways:
    - From raw TOML dict: ``MethodsManifest.model_validate(raw_toml_dict)``
    - Directly: ``MethodsManifest(address=..., version=..., ...)``
    """

    model_config = ConfigDict(extra="forbid")

    name: str | None = None
    address: str
    display_name: str | None = None
    version: str
    description: str
    authors: list[str] = Field(default_factory=list)
    license: str | None = None
    mthds_version: str | None = None
    main_pipe: str | None = None
    exclude: list[str] = Field(default_factory=list)
    categories: list[str] = Field(default_factory=list)
    result_line: str | None = None
    """A Jinja2 template wording a finished run of `main_pipe` in one line, reading the main pipe's output as `output`."""
    examples: list[str] = Field(default_factory=list)
    """Files of the method's tree, each holding a complete set of example inputs for `main_pipe`, in the order a consumer offers them."""

    exports: dict[str, DomainExports] = Field(default_factory=dict)

    @model_validator(mode="before")
    @classmethod
    def _from_raw_toml(cls, data: Any) -> Any:
        """Accept raw TOML dict shape and reshape it for field validation.

        Detects raw TOML format (has a ``package`` dict key) vs. direct
        construction (has ``address`` key directly) and handles both.
        """
        if not isinstance(data, dict):
            return data
        raw = cast("dict[str, Any]", data)

        # If "package" is a dict, we're dealing with raw TOML input
        pkg_section: Any = raw.get("package")
        if not isinstance(pkg_section, dict):
            return raw

        # Reject [dependencies] — removed from the MTHDS standard
        if "dependencies" in raw:
            msg = "[dependencies] section is not supported. Dependencies have been removed from the MTHDS standard."
            raise ValueError(msg)

        # Reject unknown top-level sections
        unknown = set(raw.keys()) - _KNOWN_TOP_LEVEL_KEYS
        if unknown:
            msg = f"Unknown sections in METHODS.toml: {', '.join(sorted(unknown))}"
            raise ValueError(msg)

        # Flatten [package] section to top-level fields
        result: dict[str, Any] = dict(cast("dict[str, Any]", pkg_section))

        # Walk nested [exports] tables into flat list
        exports_section: Any = raw.get("exports", {})
        if isinstance(exports_section, dict):
            result["exports"] = _walk_exports_table(cast("dict[str, Any]", exports_section))

        return result

    @field_validator("name")
    @classmethod
    def validate_name(cls, name: str | None) -> str | None:
        if name is not None and not is_valid_method_name(name):
            msg = f"Invalid method name '{name}'. Must be 2-25 lowercase snake_case chars (letters, digits, underscores), starting with a letter."
            raise ValueError(msg)
        return name

    @field_validator("main_pipe")
    @classmethod
    def validate_main_pipe(cls, main_pipe: str | None) -> str | None:
        if main_pipe is not None and not is_pipe_code_valid(main_pipe):
            msg = f"Invalid main_pipe '{main_pipe}'. Must be a valid snake_case pipe code."
            raise ValueError(msg)
        return main_pipe

    @field_validator("address")
    @classmethod
    def validate_address(cls, address: str) -> str:
        if not is_valid_address(address):
            msg = f"Invalid package address '{address}'. Address must follow hostname/path pattern (e.g. 'github.com/org/repo')."
            raise ValueError(msg)
        return address

    @field_validator("version")
    @classmethod
    def validate_version(cls, version: str) -> str:
        if not is_valid_semver(version):
            msg = f"Invalid version '{version}'. Must be valid semver (e.g. '1.0.0', '2.1.3-beta.1')."
            raise ValueError(msg)
        return version

    @field_validator("display_name")
    @classmethod
    def validate_display_name(cls, display_name: str | None) -> str | None:
        if display_name is None:
            return None
        stripped = display_name.strip()
        if not stripped:
            msg = "Display name must not be empty or whitespace when provided."
            raise ValueError(msg)
        if len(stripped) > 128:
            msg = f"Display name must not exceed 128 characters (got {len(stripped)})."
            raise ValueError(msg)
        if any(unicodedata.category(char) == "Cc" for char in stripped):
            msg = "Display name must not contain control characters."
            raise ValueError(msg)
        return stripped

    @field_validator("description")
    @classmethod
    def validate_description(cls, description: str) -> str:
        stripped = description.strip()
        if not stripped:
            msg = "Package description must not be empty."
            raise ValueError(msg)
        return stripped

    @field_validator("authors")
    @classmethod
    def validate_authors(cls, authors: list[str]) -> list[str]:
        for index_author, author in enumerate(authors):
            if not author.strip():
                msg = f"Author at index {index_author} must not be empty or whitespace."
                raise ValueError(msg)
        return authors

    @field_validator("license")
    @classmethod
    def validate_license(cls, license_value: str | None) -> str | None:
        if license_value is not None and not license_value.strip():
            msg = "License must not be empty or whitespace when provided."
            raise ValueError(msg)
        return license_value

    @field_validator("exclude")
    @classmethod
    def validate_exclude(cls, exclude: list[str]) -> list[str]:
        """Each entry is one pattern in `.gitignore` syntax, keeping files out of the method tree, and holds no line break."""
        check_exclude_patterns(exclude)
        return exclude

    @field_validator("categories")
    @classmethod
    def validate_categories(cls, categories: list[str]) -> list[str]:
        """Each entry must be a slug. A repeated entry, the order and a value no catalog knows are never errors, and stay as written."""
        for category in categories:
            if not is_valid_category(category):
                msg = (
                    f"Invalid category {category!r}. A category is a lowercase slug, such as 'legal' or 'customer-support': "
                    "lowercase ASCII letters and digits, joined by single hyphens."
                )
                raise ValueError(msg)
        return categories

    @field_validator("result_line")
    @classmethod
    def validate_result_line(cls, result_line: str | None) -> str | None:
        """A result line is a template with something in it; the template itself is checked by the runtime that renders it.

        An empty template, or one holding only white space, which would render to no line at all, is
        refused with the reason `result_line_invalid`. Whether the text parses as a Jinja2 template
        and reads no free variable but `output` is left to the runtime, which holds the template
        engine and the main pipe's output concept, and reports a fault under that same reason.
        """
        if result_line is not None and not result_line.strip():
            msg = "result_line must not be empty: it is a template wording a finished run of the main pipe in one line."
            raise ManifestRuleError(msg, reason=ManifestPackageReason.RESULT_LINE_INVALID)
        return result_line

    @field_validator("mthds_version")
    @classmethod
    def validate_mthds_version(cls, mthds_version: str | None) -> str | None:
        if mthds_version is not None and not is_valid_version_constraint(mthds_version):
            msg = f"Invalid mthds_version constraint '{mthds_version}'. Must be a valid version constraint (e.g. '1.0.0', '^1.0.0', '>=1.0.0')."
            raise ValueError(msg)
        return mthds_version

    @model_validator(mode="after")
    def validate_export_domains(self) -> Self:
        """Ensure all export domain path keys are valid and not reserved."""
        for domain_path in self.exports:
            if not is_domain_code_valid(domain_path):
                msg = f"Invalid domain path '{domain_path}' in [exports]. Domain paths must be dot-separated snake_case segments."
                raise ValueError(msg)
            if is_reserved_domain_path(domain_path):
                first_segment = domain_path.split(".", maxsplit=1)[0]
                msg = (
                    f"Domain path '{domain_path}' uses reserved domain '{first_segment}'. "
                    f"Reserved domains ({', '.join(sorted(RESERVED_DOMAINS))}) cannot be used in package exports."
                )
                raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def validate_main_pipe_for_presentation(self) -> Self:
        """`result_line` and `examples` each require the manifest's own `main_pipe`: one reads its output, the other fills its inputs.

        An empty `examples` array declares no example, as leaving the key out does, so it needs no
        main pipe. Whether each example names a file of the tree and holds a valid set of inputs is
        the runtime's to judge, holding the tree and the main pipe's resolved inputs.
        """
        if self.main_pipe is not None:
            return self
        if self.result_line is not None:
            msg = "result_line requires main_pipe: the result line reads the output of the manifest's own main pipe."
            raise ManifestRuleError(msg, reason=ManifestPackageReason.RESULT_LINE_WITHOUT_MAIN_PIPE)
        if self.examples:
            msg = "examples requires main_pipe: each example is a set of inputs for the manifest's own main pipe."
            raise ManifestRuleError(msg, reason=ManifestPackageReason.EXAMPLES_WITHOUT_MAIN_PIPE)
        return self

    @model_validator(mode="after")
    def validate_main_pipe_in_exports(self) -> Self:
        """Ensure main_pipe, when set, appears in at least one domain's exported pipes."""
        if self.main_pipe is None:
            return self
        all_exported_pipes: set[str] = set()
        for domain_exports in self.exports.values():
            all_exported_pipes.update(domain_exports.pipes)
        if self.main_pipe not in all_exported_pipes:
            msg = f"main_pipe '{self.main_pipe}' is not listed in any domain's exported pipes."
            raise ValueError(msg)
        return self
