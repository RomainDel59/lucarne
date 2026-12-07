"""Release workflow tests: version, release notes and App Store package."""

import importlib.util
import tarfile
from pathlib import Path
from xml.etree import ElementTree

import pytest

SCRIPT = Path(__file__).parents[1] / ".github" / "scripts" / "release.py"
SPEC = importlib.util.spec_from_file_location("release", SCRIPT)
release = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(release)

TEMPLATE = (Path(__file__).parents[1] / ".github" / "pull_request_template.md").read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("labels", "expected"),
    [([], "1.3.2"), (["minor"], "1.4.0"), (["major"], "2.0.0"), (["dependencies", "minor"], "1.4.0")],
)
def test_the_labels_of_the_pull_request_choose_the_version(labels: list[str], expected: str) -> None:
    assert release.next_version("v1.3.1", labels) == expected


def test_the_first_release_has_a_version_too() -> None:
    assert release.next_version("", []) == "0.1.0"


def test_the_notes_keep_only_the_sections_that_were_written() -> None:
    description = TEMPLATE.replace("### Fixed\n", "### Fixed\n\n- Fix a bug.\n")

    notes = release.release_notes(description)

    assert notes == "### Fixed\n\n- Fix a bug."


def test_a_heading_left_without_any_written_section_is_removed() -> None:
    description = "## Changes\n\n### New\n\n### Fixed\n\n## Upgrade notes\n\n- Migrated."

    assert release.release_notes(description) == "## Upgrade notes\n\n- Migrated."


def test_the_links_to_the_closed_issues_stay_out_of_the_notes() -> None:
    description = "### Fixed\n\n- Fix a bug.\n\nCloses #16\nfixes #22\n\nThe fix closes #23 too."

    assert release.release_notes(description) == "### Fixed\n\n- Fix a bug.\n\nThe fix closes #23 too."


def test_an_unwritten_description_gives_a_maintenance_release() -> None:
    assert release.release_notes(TEMPLATE) == release.DEFAULT_NOTES
    assert release.release_notes("") == release.DEFAULT_NOTES


def test_the_package_holds_the_manifest_and_changelog_of_the_release(tmp_path: Path) -> None:
    release.package("1.4.0", "### New\r\n\r\n- Something new.\r\n", tmp_path)

    manifest = ElementTree.parse(tmp_path / "info.xml").getroot()  # noqa: S314
    assert manifest.findtext("version") == "1.4.0"
    assert manifest.findtext("./external-app/docker-install/image-tag") == "1.4.0"
    assert (tmp_path / "notes.md").read_text(encoding="utf-8") == "### New\n\n- Something new.\n"
    with tarfile.open(tmp_path / "lucarne-1.4.0.tar.gz") as archive:
        assert sorted(archive.getnames()) == ["lucarne/CHANGELOG.md", "lucarne/appinfo/info.xml"]
        changelog = archive.extractfile("lucarne/CHANGELOG.md").read().decode("utf-8")
        packaged = archive.extractfile("lucarne/appinfo/info.xml").read().decode("utf-8")
    # The App Store shows the entry of the changelog whose version is the one of the manifest.
    assert "\n## 1.4.0\n\n### New\n\n- Something new.\n" in changelog
    assert packaged == (tmp_path / "info.xml").read_text(encoding="utf-8")


def test_a_manifest_without_version_is_refused() -> None:
    with pytest.raises(ValueError):
        release.manifest("<info><id>lucarne</id></info>", "1.4.0")
