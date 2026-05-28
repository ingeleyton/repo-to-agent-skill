#!/usr/bin/env python3
"""Clone and summarize a GitHub repository for skill creation."""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urlparse

MAX_REPO_BYTES = 500 * 1024 * 1024
MAX_TEXT_BYTES = 160_000
MAX_TREE_FILES = 600
MAX_DOC_FILES = 16

SKIP_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".tox",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    "node_modules",
    "vendor",
    "dist",
    "build",
    "target",
    ".next",
    ".turbo",
    ".cache",
    "coverage",
}

DOC_NAMES = {
    "readme.md",
    "readme.rst",
    "readme.txt",
    "usage.md",
    "quickstart.md",
    "getting-started.md",
    "architecture.md",
    "api.md",
    "commands.md",
    "configuration.md",
}

MANIFEST_NAMES = {
    "package.json",
    "pyproject.toml",
    "requirements.txt",
    "setup.py",
    "setup.cfg",
    "go.mod",
    "cargo.toml",
    "pom.xml",
    "build.gradle",
    "gemfile",
    "dockerfile",
    "docker-compose.yml",
    "makefile",
    "justfile",
    "taskfile.yml",
}

LANG_BY_EXT = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".go": "Go",
    ".rs": "Rust",
    ".java": "Java",
    ".kt": "Kotlin",
    ".rb": "Ruby",
    ".php": "PHP",
    ".cs": "C#",
    ".cpp": "C++",
    ".c": "C",
    ".h": "C/C++",
    ".swift": "Swift",
    ".sh": "Shell",
    ".sql": "SQL",
    ".tf": "Terraform",
    ".yaml": "YAML",
    ".yml": "YAML",
    ".md": "Markdown",
}


def append_items(lines: list[str], items: list[str], formatter) -> None:
    if items:
        lines.extend(formatter(item) for item in items)
    else:
        lines.append("- None found")


@dataclass
class RepoInfo:
    url: str
    owner: str
    repo: str
    full_name: str
    clone_path: str
    metadata: dict
    languages: dict[str, int]
    manifests: list[str]
    docs: list[str]
    tree: list[str]
    suggested_skill_name: str
    suggested_references: list[str]
    suggested_workflows: list[str]


def validate_github_url(url: str) -> tuple[str, str, str]:
    parsed = urlparse(url)
    if parsed.scheme != "https":
        raise ValueError("GitHub URL must use https")
    if parsed.netloc not in {"github.com", "www.github.com"}:
        raise ValueError("URL host must be github.com")

    parts = [part for part in parsed.path.strip("/").split("/") if part]
    if len(parts) < 2:
        raise ValueError("GitHub URL must include owner and repository")

    owner = parts[0]
    repo = parts[1].removesuffix(".git")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", owner):
        raise ValueError("Invalid repository owner")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", repo):
        raise ValueError("Invalid repository name")

    return owner, repo, f"https://github.com/{owner}/{repo}.git"


def run(cmd: list[str], cwd: Path | None = None) -> None:
    subprocess.run(cmd, cwd=cwd, check=True, text=True)


def fetch_metadata(owner: str, repo: str) -> dict:
    url = f"https://api.github.com/repos/{owner}/{repo}"
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "repo-to-agent-skill",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return {}


def clone_repo(clone_url: str, clone_path: Path, force: bool) -> None:
    if clone_path.exists():
        if not force:
            return
        shutil.rmtree(clone_path)

    clone_path.parent.mkdir(parents=True, exist_ok=True)
    run(
        [
            "git",
            "clone",
            "--depth",
            "1",
            "--no-tags",
            "--recurse-submodules=no",
            clone_url,
            str(clone_path),
        ]
    )


def iter_files(repo_path: Path):
    for path in repo_path.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(repo_path).parts):
            continue
        yield path


def repo_size(repo_path: Path) -> int:
    return sum(path.stat().st_size for path in iter_files(repo_path))


def safe_read(path: Path) -> str:
    if path.stat().st_size > MAX_TEXT_BYTES:
        return f"[Skipped: file exceeds {MAX_TEXT_BYTES} bytes]"
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return f"[Could not read file: {exc}]"


def collect_tree(repo_path: Path) -> list[str]:
    files = sorted(str(path.relative_to(repo_path)) for path in iter_files(repo_path))
    return files[:MAX_TREE_FILES]


def collect_manifests(repo_path: Path) -> list[str]:
    manifests = []
    for path in iter_files(repo_path):
        rel = path.relative_to(repo_path)
        if path.name.lower() in MANIFEST_NAMES or str(rel).startswith(".github/workflows/"):
            manifests.append(str(rel))
    return sorted(manifests)[:80]


def collect_docs(repo_path: Path) -> list[str]:
    docs = []
    for path in iter_files(repo_path):
        rel = path.relative_to(repo_path)
        lower = path.name.lower()
        in_docs_dir = rel.parts and rel.parts[0].lower() in {
            "docs",
            "doc",
            "examples",
            "example",
            "samples",
            "tutorials",
        }
        if lower in DOC_NAMES or (in_docs_dir and path.suffix.lower() in {".md", ".rst", ".txt"}):
            docs.append(str(rel))
    return sorted(docs)[:MAX_DOC_FILES]


def detect_languages(repo_path: Path) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for path in iter_files(repo_path):
        language = LANG_BY_EXT.get(path.suffix.lower())
        if language:
            counts[language] += 1
    return dict(counts.most_common())


def suggest_skill_name(owner: str, repo: str) -> str:
    raw = re.sub(r"[^a-zA-Z0-9]+", "-", repo).strip("-").lower()
    if not raw:
        raw = re.sub(r"[^a-zA-Z0-9]+", "-", owner).strip("-").lower()
    return f"{raw}-guide"[:63].strip("-")


def suggest_workflows(manifests: list[str], tree: list[str], languages: dict[str, int]) -> list[str]:
    workflows = ["Set up the repository locally", "Run the repo validation commands"]
    joined = "\n".join(manifests + tree).lower()
    if "package.json" in joined:
        workflows.append("Work with Node package scripts and frontend/tooling workflows")
    if "pyproject.toml" in joined or "requirements.txt" in joined or "setup.py" in joined:
        workflows.append("Work with Python package, test, and lint workflows")
    if "go.mod" in joined:
        workflows.append("Work with Go module build and test workflows")
    if "cargo.toml" in joined:
        workflows.append("Work with Rust crate build and test workflows")
    if ".github/workflows" in joined:
        workflows.append("Mirror CI checks before finalizing changes")
    if any("examples" in item.lower() or "samples" in item.lower() for item in tree):
        workflows.append("Adapt examples for common use cases")
    if "Terraform" in languages:
        workflows.append("Review infrastructure plans and environment configuration")
    return workflows[:6]


def suggest_references(manifests: list[str], docs: list[str], tree: list[str]) -> list[str]:
    refs = ["repo-guide.md"]
    joined = "\n".join(manifests + docs + tree).lower()
    if "api" in joined or "src/" in joined or "lib/" in joined:
        refs.append("api-and-architecture.md")
    if "examples" in joined or "samples" in joined:
        refs.append("examples-catalog.md")
    return refs[:3]


def write_analysis(info: RepoInfo, output_dir: Path) -> None:
    analysis_json = output_dir / "analysis.json"
    analysis_md = output_dir / "analysis.md"
    analysis_json.write_text(json.dumps(asdict(info), indent=2), encoding="utf-8")

    metadata = info.metadata or {}
    lines = [
        f"# Repository Analysis: {info.full_name}",
        "",
        f"- URL: {info.url}",
        f"- Clone path: `{info.clone_path}`",
        f"- Description: {metadata.get('description') or 'Not available'}",
        f"- Default branch: {metadata.get('default_branch') or 'unknown'}",
        f"- Suggested skill name: `{info.suggested_skill_name}`",
        "",
        "## Languages",
        "",
    ]
    if info.languages:
        lines.extend(f"- {name}: {count} files" for name, count in info.languages.items())
    else:
        lines.append("- No language signals detected")

    lines.extend(["", "## Manifests and Workflow Files", ""])
    append_items(lines, info.manifests, lambda item: f"- `{item}`")

    lines.extend(["", "## Documentation Candidates", ""])
    append_items(lines, info.docs, lambda item: f"- `{item}`")

    lines.extend(["", "## Suggested Skill Workflows", ""])
    lines.extend(f"- {item}" for item in info.suggested_workflows)

    lines.extend(["", "## Suggested Reference Files", ""])
    lines.extend(f"- `{item}`" for item in info.suggested_references)

    lines.extend(["", "## Tree Sample", ""])
    lines.extend(f"- `{item}`" for item in info.tree[:120])

    lines.extend(["", "## Key Document Excerpts", ""])
    repo_path = Path(info.clone_path)
    for rel in info.docs[:8] + info.manifests[:8]:
        path = repo_path / rel
        if path.exists() and path.is_file():
            lines.extend([f"### `{rel}`", "", "```text", safe_read(path)[:6000], "```", ""])

    analysis_md.write_text("\n".join(lines), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Clone and summarize a GitHub repo for AI-agent skill creation."
    )
    parser.add_argument("repo_url", help="GitHub repository URL")
    parser.add_argument(
        "--output",
        default=".repo-skill-work",
        help="Directory for clones and analysis output",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-clone even when a clone directory already exists",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    owner, repo, clone_url = validate_github_url(args.repo_url)
    safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", f"{owner}_{repo}")
    output_dir = Path(args.output).resolve() / safe_name
    clone_path = output_dir / "repo"

    metadata = fetch_metadata(owner, repo)
    clone_repo(clone_url, clone_path, force=args.force)

    size = repo_size(clone_path)
    if size > MAX_REPO_BYTES:
        shutil.rmtree(clone_path)
        raise RuntimeError(f"Repository exceeds {MAX_REPO_BYTES} bytes after clone")

    tree = collect_tree(clone_path)
    manifests = collect_manifests(clone_path)
    docs = collect_docs(clone_path)
    languages = detect_languages(clone_path)
    info = RepoInfo(
        url=f"https://github.com/{owner}/{repo}",
        owner=owner,
        repo=repo,
        full_name=f"{owner}/{repo}",
        clone_path=str(clone_path),
        metadata=metadata,
        languages=languages,
        manifests=manifests,
        docs=docs,
        tree=tree,
        suggested_skill_name=suggest_skill_name(owner, repo),
        suggested_references=suggest_references(manifests, docs, tree),
        suggested_workflows=suggest_workflows(manifests, tree, languages),
    )
    write_analysis(info, output_dir)

    print(f"analysis_md={output_dir / 'analysis.md'}")
    print(f"analysis_json={output_dir / 'analysis.json'}")
    print(f"clone_path={clone_path}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (subprocess.CalledProcessError, OSError, ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1)
