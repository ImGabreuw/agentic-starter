"""Stack-independent policy for tracked files. Does not execute project code."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path, PurePosixPath

LIMIT_BYTES = 5 * 1024 * 1024
BLOCKED_SUFFIXES = (
    ".key", ".p12", ".pfx", ".jks", ".keystore",
    ".sqlite", ".sqlite3", ".db", ".dump", ".sql.gz",
    ".tfstate", ".tfstate.backup", ".tfplan",
)
BLOCKED_NAMES = {
    "id_rsa", "id_ed25519", "id_dsa", "id_ecdsa",
    ".netrc", ".pypirc", "credentials.json", "service-account.json",
}
# Changes to this list or sensitive-file exceptions require review.
TEMPLATE_FILES = {
    ".ci/repo_policy.py",
    ".ci/scan.sh",
    ".ci/scope.py",
    ".ci/test_repo_policy.py",
    ".ci/test_scope.py",
    ".github/workflows/ci.yml",
    ".github/dependabot.yml",
    ".github/pull_request_template.md",
    ".gitignore",
    ".gitattributes",
    ".editorconfig",
    "README.md",
    "SECURITY.md",
    "AGENTS.md",
    "LICENSE",
    "LICENSE.md",
}


def tracked_entries() -> list[tuple[str, str]]:
    result = subprocess.run(
        ["git", "ls-files", "--stage", "-z"],
        check=True, stdout=subprocess.PIPE,
    )
    entries = []
    for entry in result.stdout.split(b"\0"):
        if not entry:
            continue
        meta, raw_path = entry.split(b"\t", 1)
        mode = meta.split(b" ", 1)[0].decode("ascii")
        entries.append((mode, raw_path.decode("utf-8", "surrogateescape")))
    return entries


def sensitive_path(path: str) -> bool:
    p = PurePosixPath(path.lower())
    name = p.name
    if name == ".env" or name.startswith(".env."):
        return not name.endswith((".example", ".sample", ".template"))
    if name in BLOCKED_NAMES or name.endswith(BLOCKED_SUFFIXES):
        return True
    return ".ssh" in p.parts or ".aws" in p.parts


def template_path(path: str) -> bool:
    return (
        path in TEMPLATE_FILES
        or (path.startswith("docs/") and path.lower().endswith(".md"))
    )


def likely_manifest(path: str) -> bool:
    """Common ecosystem files; absence is not proof of no dependencies."""
    name = PurePosixPath(path.lower()).name
    return name in {
        "package.json", "package-lock.json", "npm-shrinkwrap.json", "yarn.lock",
        "pnpm-lock.yaml", "bun.lock", "bun.lockb", "deno.lock", "deno.json",
        "pyproject.toml", "uv.lock", "poetry.lock", "pipfile", "pipfile.lock",
        "pdm.lock", "go.mod", "go.sum", "cargo.toml", "cargo.lock",
        "pom.xml", "build.gradle", "build.gradle.kts", "gradle.lockfile",
        "packages.lock.json", "packages.config", "gemfile", "gemfile.lock",
        "composer.json", "composer.lock", "mix.exs", "mix.lock",
        "pubspec.yaml", "pubspec.lock", "renv.lock", "package.resolved",
        "conan.lock", "conanfile.txt", "conanfile.py",
    } or (name.startswith("requirements") and name.endswith(".txt")) or (
        name.endswith((".csproj", ".fsproj", ".vbproj", ".lock"))
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--empty-project", action="store_true")
    parser.add_argument("--has-manifest", action="store_true")
    args = parser.parse_args()
    root = Path(subprocess.check_output(
        ["git", "rev-parse", "--show-toplevel"], text=True
    ).strip())
    entries = tracked_entries()
    if args.empty_project:
        return 0 if all(template_path(path) for _, path in entries) else 1
    if args.has_manifest:
        return 0 if any(likely_manifest(path) for _, path in entries) else 1
    errors = []
    for mode, path in entries:
        if mode in {"120000", "160000"}:
            errors.append(f"Symlink/submodule requires explicit review: {path!r}")
            continue
        if sensitive_path(path):
            errors.append(f"Potentially sensitive file: {path!r}")
        file = root / path
        if not file.is_file():
            errors.append(f"Tracked file missing from checkout: {path!r}")
            continue
        if file.stat().st_size > LIMIT_BYTES:
            errors.append(f"Tracked file exceeds 5 MiB: {path!r}")
    # Compare all committed files against the empty tree. Suppress diff
    # output because code/comments may contain confidential information.
    empty = subprocess.check_output(
        ["git", "hash-object", "-w", "-t", "tree", "--stdin"],
        input=b"",
    ).decode("ascii").strip()
    whitespace = subprocess.run(
        ["git", "diff", "--check", empty, "HEAD", "--"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    if whitespace.returncode != 0:
        errors.append("Whitespace check failed. Run git diff --check locally.")
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    print("Repository policy passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
