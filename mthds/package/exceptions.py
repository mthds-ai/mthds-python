from mthds.package.manifest.package_reason import ManifestPackageReason


class MthdsPackageError(Exception):
    """Base exception for all mthds package management errors."""

    def __init__(self, message: str = "") -> None:
        self.message = message
        super().__init__(message)


class ManifestError(MthdsPackageError):
    pass


class ManifestParseError(ManifestError):
    pass


class ManifestValidationError(ManifestError):
    """Raised when a parsed manifest breaks a rule of the manifest format.

    `reason` names the `method.package_invalid` reason the broken rule gives when the format names
    one, such as `result_line_without_main_pipe`, and is `None` for every other rule, which a
    runtime reports under a reason of its own.
    """

    def __init__(self, message: str = "", *, reason: ManifestPackageReason | None = None) -> None:
        self.reason = reason
        super().__init__(message)


class ManifestRuleError(ValueError):
    """Raised by a `MethodsManifest` validator for a rule whose `method.package_invalid` reason the manifest format names.

    A `ValueError`, so that pydantic reports it as any refused value, keeping the instance in the
    error's context; `parse_methods_toml` reads the reason back from there into
    `ManifestValidationError.reason`.
    """

    def __init__(self, message: str, *, reason: ManifestPackageReason) -> None:
        self.reason = reason
        super().__init__(message)


class ManifestReadError(ManifestError):
    """Raised when a manifest, or a directory on the way to it, cannot be read, or a `METHODS.toml` is not a regular file."""


class VCSFetchError(MthdsPackageError):
    """Raised when a git clone or tag listing operation fails."""


class VersionResolutionError(MthdsPackageError):
    """Raised when no version satisfying the constraint can be found in remote tags."""


class PackageCacheError(MthdsPackageError):
    """Raised when cache operations (lookup, store) fail."""


class LockFileError(MthdsPackageError):
    """Raised when lock file parsing, generation, or I/O fails."""


class IntegrityError(MthdsPackageError):
    """Raised when a cached package does not match its lock file hash."""


class DependencyResolveError(MthdsPackageError):
    """Raised when a dependency cannot be resolved."""


class TransitiveDependencyError(MthdsPackageError):
    """Raised for cycles or unsatisfiable diamond constraints in transitive resolution."""
