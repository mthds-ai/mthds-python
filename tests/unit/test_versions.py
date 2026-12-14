import pytest

from mthds.package.manifest.schema import MTHDS_STANDARD_VERSION, is_mthds_version_satisfied, is_valid_semver, is_valid_version_constraint
from mthds.package.semver import SemVerError
from mthds.protocol.protocol import CORE_ERROR_REGISTRY_VERSION, PROTOCOL_VERSION


class TestVersions:
    """The numbers this library copies from the standard's cuts, and how a manifest constraint is evaluated against one of them."""

    def test_constants_match_the_standards_cut(self):
        # Pinned deliberately: these are copies of a cut made in the standard
        # (https://mthds.ai/latest/spec/versioning/), so a value moving here without a
        # cut moving there is exactly what this asserts against.
        assert MTHDS_STANDARD_VERSION == "12.0.0"
        assert PROTOCOL_VERSION == "2.1.0"
        assert CORE_ERROR_REGISTRY_VERSION == "12.0.0"
        assert is_valid_semver(MTHDS_STANDARD_VERSION)
        assert is_valid_semver(PROTOCOL_VERSION)
        assert is_valid_semver(CORE_ERROR_REGISTRY_VERSION)

    @pytest.mark.parametrize(
        ("topic", "constraint", "is_satisfied"),
        [
            ("the constraint every manifest written before the 2.0.0 cut carries", ">=1.0.0", True),
            ("an exact pin on the current standard", "12.0.0", True),
            ("the same exact pin with its operator", "==12.0.0", True),
            ("the constraint the standard's own manifest example carries", ">=12.0.0", True),
            ("a package needing the crate-key wire form", ">=2.1.0", True),
            ("a package needing the verdict natives", ">=3.0.0", True),
            ("a package needing the binding step", ">=4.0.0", True),
            ("a package needing the evidence-prompt PipeJudge and Rating.label", ">=5.0.0", True),
            ("a package needing plain stored names", ">=6.0.0", True),
            ("a package needing the method tree", ">=7.0.0", True),
            ("a package needing the problem document", ">=8.0.0", True),
            ("a package needing manifest categories", ">=8.1.0", True),
            ("a package needing the spreadsheet-reading PipeStructure", ">=8.2.0", True),
            ("a package needing stored Text, Html and JSON values", ">=9.0.0", True),
            ("a package needing a sheet range", ">=9.1.0", True),
            ("a package needing contract facts and choice options", ">=9.2.0", True),
            ("a package needing the audio natives", ">=10.0.0", True),
            ("a package needing bounded contract-fact patterns", ">=11.0.0", True),
            ("a package needing the webpage intent", ">=11.1.0", True),
            ("a package needing pipe hints and file formats", ">=11.2.0", True),
            ("a caret range over the current major", "^12.0.0", True),
            ("a tilde range over the current minor", "~12.0.0", True),
            ("a wildcard over the current minor", "12.0.*", True),
            ("a wildcard over the current major", "12.*", True),
            ("any standard version at all", "*", True),
            ("a compound range spelled with a space, as the manifest format documents it", ">=12.0.0, <13.0.0", True),
            ("the same compound range spelled without one", ">=12.0.0,<13.0.0", True),
            ("a compound range accepting the superseded major and the current one", ">=11.0.0, <13.0.0", True),
            ("an exact pin on the last cut of the superseded major", "11.2.1", False),
            ("the same exact pin with its operator", "==11.2.1", False),
            ("an exact pin on the cut this library implemented before", "11.2.0", False),
            ("a tilde range over the superseded major's last minor", "~11.2.0", False),
            ("a wildcard over the superseded major's last minor", "11.2.*", False),
            ("a caret range over the superseded major", "^11.0.0", False),
            ("a wildcard over the superseded major", "11.*", False),
            ("a package capped at the last cut of the superseded major", "<=11.2.1", False),
            ("a compound range closing below the current major", ">=11.2.0, <12.0.0", False),
            ("an exact pin on an earlier major", "10.0.0", False),
            ("a caret range over an older major this library implemented", "^10.0.0", False),
            ("a tilde range over an older major's minor", "~7.0.0", False),
            ("a package that predates the cut and says so", "<12.0.0", False),
            ("a package needing a standard that does not exist yet", ">=12.1.0", False),
        ],
    )
    def test_manifest_constraint_evaluated_against_the_standard_version(self, topic: str, constraint: str, is_satisfied: bool):
        assert is_valid_version_constraint(constraint), f"{topic}: the manifest format must accept this spelling"
        assert is_mthds_version_satisfied(constraint) is is_satisfied, topic

    def test_unparsable_constraint_raises(self):
        with pytest.raises(SemVerError, match="Invalid semver constraint"):
            is_mthds_version_satisfied("not valid!!")
