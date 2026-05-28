#!/usr/bin/env python3
"""Validate a generated AI-agent skill folder."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

MAX_SKILL_NAME_LENGTH = 64
ALLOWED_FRONTMATTER_KEYS = {
    "name",
    "description",
    "license",
    "allowed-tools",
    "metadata",
}


def parse_frontmatter(content: str) -> tuple[dict[str, str], str]:
    match = re.match(r"^---\n(.*?)\n---\n?(.*)$", content, re.DOTALL)
    if not match:
        raise ValueError("SKILL.md must start with YAML frontmatter")

    frontmatter: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            raise ValueError(f"Invalid frontmatter line: {line}")
        key, value = line.split(":", 1)
        frontmatter[key.strip()] = value.strip().strip("\"'")
    return frontmatter, match.group(2)


def validate_skill_name(name: str) -> list[str]:
    errors = []
    if not re.fullmatch(r"[a-z0-9-]+", name):
        errors.append("name must use lowercase letters, digits, and hyphens only")
    if name.startswith("-") or name.endswith("-") or "--" in name:
        errors.append("name cannot start/end with hyphen or contain consecutive hyphens")
    if len(name) > MAX_SKILL_NAME_LENGTH:
        errors.append(f"name must be <= {MAX_SKILL_NAME_LENGTH} characters")
    return errors


def validate_references(skill_dir: Path, body: str) -> list[str]:
    errors = []
    references_dir = skill_dir / "references"
    if not references_dir.exists():
        return errors

    for ref in references_dir.iterdir():
        if ref.is_file() and ref.name not in body:
            errors.append(f"reference is not mentioned from SKILL.md: {ref.name}")
    return errors


def validate(path: Path) -> list[str]:
    errors = []
    skill_md = path / "SKILL.md"
    if not skill_md.exists():
        return ["SKILL.md not found"]

    try:
        frontmatter, body = parse_frontmatter(skill_md.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return [str(exc)]

    unexpected = set(frontmatter) - ALLOWED_FRONTMATTER_KEYS
    if unexpected:
        errors.append(f"unexpected frontmatter keys: {', '.join(sorted(unexpected))}")

    name = frontmatter.get("name", "")
    description = frontmatter.get("description", "")
    if not name:
        errors.append("missing frontmatter field: name")
    else:
        errors.extend(validate_skill_name(name))

    if not description:
        errors.append("missing frontmatter field: description")
    elif len(description) > 1024:
        errors.append("description must be <= 1024 characters")

    if len(body.strip()) < 100:
        errors.append("SKILL.md body is too short to guide an agent")

    errors.extend(validate_references(path, body))
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a skill folder.")
    parser.add_argument("skill_dir", help="Path to the skill folder")
    args = parser.parse_args()

    errors = validate(Path(args.skill_dir))
    if errors:
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        return 1

    print("Skill is valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
