"""Conservative scope selection. Missing/invalid base always runs full checks."""
from __future__ import annotations

import os
import re
import subprocess
from pathlib import PurePosixPath


TEMPLATE_FILES = {
    ".ci/scan.sh",
    ".ci/scope.py",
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


def has_application_files(paths: list[str]) -> bool:
    return any(path not in TEMPLATE_FILES and not is_docs(path) for path in paths)


def is_docs(path: str) -> bool:
    return path == "README.md" or (
        path.startswith("docs/") and path.lower().endswith(".md")
    )


def is_policy(path: str) -> bool:
    return (
        path.startswith((".github/", ".ci/"))
        or PurePosixPath(path).name in {
            "zizmor.yml", "zizmor.yaml", ".zizmor.yml", ".zizmor.yaml", ".pre-commit-config.yaml",
            ".gitignore", ".gitattributes", ".semgrepignore",
            ".gitleaks.toml", ".gitleaksignore", "osv-scanner.toml",
        }
    )


def scope(paths: list[str] | None) -> tuple[bool, bool]:
    if not paths:
        # Empty or unknown diff: never skip.
        return True, True
    return not all(is_docs(p) for p in paths), any(is_policy(p) for p in paths)


def main() -> None:
    base = os.getenv("BASE_SHA", "")
    paths = None
    if re.fullmatch(r"[0-9a-f]{40}", base):
        result = subprocess.run(
            ["git", "diff", "--name-only", "-z", "--no-renames", base, "HEAD", "--"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        )
        if result.returncode == 0:
            paths = [
                item.decode("utf-8", "surrogateescape")
                for item in result.stdout.split(b"\0") if item
            ]
    code, workflows = scope(paths)
    tracked = subprocess.check_output(["git", "ls-files", "-z"])
    tracked_paths = [
        item.decode("utf-8", "surrogateescape") for item in tracked.split(b"\0") if item
    ]
    application = has_application_files(tracked_paths)
    manifests = any(likely_manifest(path) for path in tracked_paths)
    if paths is None:
        base = ""  # secret scanner checks all reachable history.
    print(f"Scope: code={code}; workflows={workflows}; full-history={not bool(base)}")
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as file:
            file.write(f"base={base}\ncode={str(code).lower()}\n")
            file.write(f"workflows={str(workflows).lower()}\n")
            file.write(f"application={str(application).lower()}\n")
            file.write(f"manifest={str(manifests).lower()}\n")


if __name__ == "__main__":
    main()
