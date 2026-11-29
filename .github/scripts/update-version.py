#!/usr/bin/env python3

import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
VERSION_PATTERN = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
DOC_EXTENSIONS = {".md", ".html", ".js", ".css", ".yml", ".yaml", ".json", ".txt"}


def replace_version(text, pattern, current, new, description):
    matches = list(re.finditer(pattern, text, flags=re.MULTILINE))
    if len(matches) != 1 or matches[0].group("version") != current:
        raise ValueError(f"{description} must contain exactly one version matching {current}")
    match = matches[0]
    return text[:match.start("version")] + new + text[match.end("version"):]


def main():
    if len(sys.argv) != 2 or not re.fullmatch(VERSION_PATTERN, sys.argv[1]):
        raise ValueError(f"usage: {sys.argv[0]} <major.minor.patch> (non-negative integers, no leading zeros)")

    version = sys.argv[1]
    major, minor, patch = version.split(".")
    json_path = ROOT / "library.json"
    properties_path = ROOT / "library.properties"
    header_path = ROOT / "src" / "MycilaWebSerial.h"

    json_text = json_path.read_text(encoding="utf-8")
    current = json.loads(json_text)["version"]
    if not isinstance(current, str) or not re.fullmatch(VERSION_PATTERN, current):
        raise ValueError("library.json contains an invalid version")
    current_major, current_minor, current_patch = current.split(".")

    updates = {
        json_path: replace_version(
            json_text, r'^  "version"\s*:\s*"(?P<version>[^"]+)"', current, version, "library.json"
        ),
        properties_path: replace_version(
            properties_path.read_text(encoding="utf-8"),
            r"^version=(?P<version>[^\r\n]+)", current, version, "library.properties"
        ),
    }

    header = header_path.read_text(encoding="utf-8")
    for macro, old, new in (
        ("WSL_VERSION", f'"{current}"', f'"{version}"'),
        ("WSL_VERSION_MAJOR", current_major, major),
        ("WSL_VERSION_MINOR", current_minor, minor),
        ("WSL_VERSION_REVISION", current_patch, patch),
    ):
        header = replace_version(
            header, rf"^#define\s+{macro}\s+(?P<version>\S+)", old, new, macro
        )
    updates[header_path] = header

    old_version = re.compile(rf"(?<![0-9.]){re.escape(current)}(?![0-9.])")
    documentation = [ROOT / "README.md"]
    documentation.extend(
        path for path in (ROOT / "docs").rglob("*")
        if path.is_file() and path.suffix.lower() in DOC_EXTENSIONS
    )
    for path in documentation:
        text = path.read_text(encoding="utf-8")
        updated = old_version.sub(version, text)
        if updated != text:
            updates[path] = updated

    for path, text in updates.items():
        path.write_text(text, encoding="utf-8")
        print(f"Updated {path.relative_to(ROOT)}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(1)
