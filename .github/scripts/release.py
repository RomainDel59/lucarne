"""Steps of the release workflow that are worth testing: version, release notes and App Store package.

Usage:
    release.py version <last tag> [labels...]   print the next version
    release.py package <version> <directory>    read the pull request description on stdin and write, in the
                                                directory, notes.md, info.xml and lucarne-<version>.tar.gz
"""

from __future__ import annotations

import io
import re
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP_ID = "lucarne"
DEFAULT_NOTES = "Maintenance release."
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
HEADING = re.compile(r"^#{1,6}\s")
# Lines that link the pull request to the issues it closes: they are for GitHub, not for the notes.
CLOSING = re.compile(r"^\s*(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s+#\d+\s*$", re.IGNORECASE)


def next_version(last_tag: str, labels: list[str]) -> str:
    """The version after the last tag: a `major` or `minor` label chooses the bump, a patch otherwise."""
    if not last_tag:
        return "0.1.0"
    major, minor, patch = (int(part) for part in last_tag.removeprefix("v").split("."))
    if "major" in labels:
        return f"{major + 1}.0.0"
    if "minor" in labels:
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def release_notes(description: str) -> str:
    """The pull request description without the comments of its template, its links to the issues it closes,
    and the sections left empty."""
    text = COMMENT.sub("", description.replace("\r\n", "\n"))
    lines = [line for line in text.split("\n") if not CLOSING.match(line)]
    while True:
        kept = [line for index, line in enumerate(lines) if not empty_section(line, lines[index + 1 :])]
        if kept == lines:
            break
        # Removing a section can leave its parent heading empty in turn.
        lines = kept
    notes = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    return notes or DEFAULT_NOTES


def empty_section(line: str, following_lines: list[str]) -> bool:
    """A heading followed by nothing, or by a heading of the same or a higher level, has an empty section."""
    if not HEADING.match(line):
        return False
    following = next((item for item in following_lines if item.strip()), None)
    return following is None or bool(HEADING.match(following) and heading_level(following) <= heading_level(line))


def heading_level(line: str) -> int:
    return len(line) - len(line.lstrip("#"))


def manifest(text: str, version: str) -> str:
    """The AppAPI manifest of a release: its version, and the image published for it."""
    text, versions = re.subn(r"<version>[^<]*</version>", f"<version>{version}</version>", text, count=1)
    text, tags = re.subn(r"<image-tag>[^<]*</image-tag>", f"<image-tag>{version}</image-tag>", text, count=1)
    if versions != 1 or tags != 1:
        raise ValueError("The manifest has no version or image tag to set.")
    return text


def changelog(version: str, notes: str) -> str:
    """The changelog of the App Store package: the store shows the entry whose version is the released one."""
    return f"# Changelog\n\n## {version}\n\n{notes}\n"


def package(version: str, description: str, directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    notes = release_notes(description)
    info = manifest((ROOT / "appinfo" / "info.xml").read_text(encoding="utf-8"), version)
    (directory / "notes.md").write_text(notes + "\n", encoding="utf-8")
    (directory / "info.xml").write_text(info, encoding="utf-8")
    # The App Store expects a single top-level folder named after the app.
    with tarfile.open(directory / f"{APP_ID}-{version}.tar.gz", "w:gz") as archive:
        for name, content in ((f"{APP_ID}/appinfo/info.xml", info), (f"{APP_ID}/CHANGELOG.md", changelog(version, notes))):
            data = content.encode("utf-8")
            member = tarfile.TarInfo(name)
            member.size = len(data)
            member.mode = 0o644
            archive.addfile(member, io.BytesIO(data))


def main(arguments: list[str]) -> None:
    command, *rest = arguments
    if command == "version":
        print(next_version(rest[0] if rest else "", rest[1:]))
    elif command == "package":
        package(rest[0], sys.stdin.read(), Path(rest[1]))
    else:
        raise SystemExit(f"Unknown command: {command}")


if __name__ == "__main__":
    main(sys.argv[1:])
