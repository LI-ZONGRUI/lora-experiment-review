"""Verify the portable Markdown skill, including a standalone project copy."""

import argparse
import re
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "lora-experiment-review"
SOURCE = ROOT / "skills" / NAME


def validate_tree(directory):
    contents = {}
    for path in sorted(directory.rglob("*")):
        rel = path.relative_to(directory)
        if path.is_symlink():
            raise ValueError(f"Unexpected link in installed package: {rel}")
        if path.is_dir():
            if rel.parts[0] != "references":
                raise ValueError(f"Unexpected package directory: {rel}")
            continue
        if rel.as_posix() not in {"SKILL.md", "LICENSE"} and not (
            rel.parts[0] == "references" and path.suffix == ".md"
        ):
            raise ValueError(f"Unexpected package file: {rel}")
        contents[rel.as_posix()] = path.read_bytes()
        for target in re.findall(r"\[[^\]]*\]\(([^ ()]+)\)", path.read_text(encoding="utf-8")):
            if target.startswith(("https://", "http://", "#")):
                continue
            dest = (path.parent / target.split("#", 1)[0]).resolve()
            if not dest.is_relative_to(directory.resolve()) or not dest.is_file():
                raise ValueError(f"Broken or external local link: {rel} -> {target}")
    if contents.get("LICENSE") != (ROOT / "LICENSE").read_bytes():
        raise ValueError("Package license must match the repository MIT license")
    entry = contents.get("SKILL.md", b"").decode("utf-8")
    lines = entry.splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError("Missing SKILL.md frontmatter")
    fields = lines[1:lines.index("---", 1)]
    if f"name: {NAME}" not in fields or not any(
        line.startswith("description: ") and line[13:].strip() for line in fields
    ):
        raise ValueError("Missing skill name or description")
    if not any(name.startswith("references/") for name in contents):
        raise ValueError("Missing skill references")
    return contents


def verify_install(directory, expected):
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError(f"Expected a standalone directory: {directory}")
    if validate_tree(directory) != expected:
        raise ValueError("Installed paths or content differ from the source package")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", type=Path, help="also check an actual copy-mode installation")
    args = parser.parse_args()
    entry = ROOT / ".agents" / "skills" / NAME
    if entry.is_symlink():
        valid = entry.resolve() == SOURCE.resolve()
    elif entry.is_file():
        # Git can materialize a symlink as its target text on Windows.
        valid = (entry.parent / entry.read_text(encoding="utf-8").strip()).resolve() == SOURCE.resolve()
    else:
        valid = False
    if not valid:
        raise ValueError("Checkout project entry does not point to the canonical source")
    expected = validate_tree(SOURCE)
    with tempfile.TemporaryDirectory() as temporary:
        installed = Path(temporary) / "consumer space 项目" / ".agents" / "skills" / NAME
        shutil.copytree(SOURCE, installed)
        verify_install(installed, expected)
    if args.installed:
        verify_install(args.installed, expected)
    print(f"Verified the standalone package ({len(expected)} files)")


if __name__ == "__main__":
    main()
