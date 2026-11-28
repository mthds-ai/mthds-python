import textwrap

import pytest
from pydantic import ValidationError

from mthds.package.exceptions import ManifestValidationError
from mthds.package.manifest.package_reason import ManifestPackageReason
from mthds.package.manifest.parser import manifest_rule_reason, parse_methods_toml, serialize_manifest_to_toml
from mthds.package.manifest.schema import MethodsManifest

_RESULT_LINE = "{{ output.clauses | selectattr('verdict', 'equalto', 'negotiate') | list | length }} to negotiate"


def _manifest(package_lines: str) -> str:
    """A manifest exporting `review_nda`, its `[package]` table carrying the given extra lines."""
    return textwrap.dedent("""\
        [package]
        address     = "github.com/acme/nda-review"
        version     = "1.2.0"
        description = "Review an NDA clause by clause against the company playbook"
        {package_lines}

        [exports.legal]
        pipes = ["review_nda"]
    """).format(package_lines=package_lines)


class TestManifestPresentation:
    def test_result_line_and_examples_are_read_and_written_back(self):
        """Both keys parse beside `main_pipe`, and a rewrite carries them as written, quotes inside the template included."""
        manifest = parse_methods_toml(
            _manifest(f'main_pipe = "review_nda"\nresult_line = "{_RESULT_LINE}"\nexamples = ["examples/mutual-nda.json", "examples/b.json"]')
        )
        assert manifest.result_line == _RESULT_LINE
        assert manifest.examples == ["examples/mutual-nda.json", "examples/b.json"]
        rewritten = parse_methods_toml(serialize_manifest_to_toml(manifest))
        assert rewritten == manifest

    def test_neither_key_is_written_when_left_out(self):
        """A manifest declaring neither reads `result_line` as `None` and `examples` as `[]`, and writes neither back."""
        manifest = parse_methods_toml(_manifest('main_pipe = "review_nda"'))
        assert manifest.result_line is None
        assert manifest.examples == []
        output = serialize_manifest_to_toml(manifest)
        assert "result_line" not in output
        assert "examples" not in output

    @pytest.mark.parametrize(
        ("topic", "package_lines", "reason"),
        [
            (
                "a result line with no main pipe to read",
                'result_line = "{{ output.total }} due"',
                ManifestPackageReason.RESULT_LINE_WITHOUT_MAIN_PIPE,
            ),
            ("an empty result line", 'main_pipe = "review_nda"\nresult_line = ""', ManifestPackageReason.RESULT_LINE_INVALID),
            ("a result line of white space only", 'main_pipe = "review_nda"\nresult_line = " \\n "', ManifestPackageReason.RESULT_LINE_INVALID),
            ("examples with no main pipe to fill", 'examples = ["examples/mutual-nda.json"]', ManifestPackageReason.EXAMPLES_WITHOUT_MAIN_PIPE),
        ],
    )
    def test_a_broken_rule_refuses_the_manifest_naming_its_reason(self, topic: str, package_lines: str, reason: ManifestPackageReason):
        """The rules a manifest breaks on its own refuse it, and the error names the `method.package_invalid` reason."""
        with pytest.raises(ManifestValidationError) as exc_info:
            parse_methods_toml(_manifest(package_lines))
        assert exc_info.value.reason == reason, topic

    def test_an_empty_examples_array_needs_no_main_pipe(self):
        """`examples = []` declares no example, as leaving the key out does."""
        manifest = parse_methods_toml(_manifest("examples = []"))
        assert manifest.examples == []

    @pytest.mark.parametrize(
        ("topic", "package_lines"),
        [
            ("a result line that is not a string", 'main_pipe = "review_nda"\nresult_line = 3'),
            ("examples that are not an array of strings", 'main_pipe = "review_nda"\nexamples = "examples/mutual-nda.json"'),
            ("an example entry that is not a string", 'main_pipe = "review_nda"\nexamples = [3]'),
        ],
    )
    def test_a_rule_naming_no_reason_refuses_with_none(self, topic: str, package_lines: str):
        """A refusal the manifest format names no reason for leaves `reason` at `None`, for the runtime to report under its own."""
        with pytest.raises(ManifestValidationError) as exc_info:
            parse_methods_toml(_manifest(package_lines))
        assert exc_info.value.reason is None, topic

    def test_the_template_and_the_example_files_are_left_to_the_runtime(self):
        """A template that does not parse, a free variable other than `output` and an entry naming no file pass the model: the runtime judges them."""
        manifest = parse_methods_toml(_manifest('main_pipe = "review_nda"\nresult_line = "{{ counterparty "\nexamples = ["inputs.json"]'))
        assert manifest.result_line == "{{ counterparty "
        assert manifest.examples == ["inputs.json"]

    def test_direct_validation_exposes_the_reason_through_its_validation_error(self):
        """A caller validating a manifest itself reads the reason from pydantic's error with `manifest_rule_reason`."""
        with pytest.raises(ValidationError) as exc_info:
            MethodsManifest(address="github.com/acme/nda-review", version="1.2.0", description="Review", result_line="{{ output.total }} due")
        assert manifest_rule_reason(exc_info.value) == ManifestPackageReason.RESULT_LINE_WITHOUT_MAIN_PIPE
        with pytest.raises(ValidationError) as exc_info:
            MethodsManifest(address="github.com/acme/nda-review", version="1.2.0", description="")
        assert manifest_rule_reason(exc_info.value) is None
