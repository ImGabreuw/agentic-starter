"""Conservative scope selection. Missing/invalid base always runs full checks."""
from __future__ import annotations

import os
import re
import subprocess
from pathlib import PurePosixPath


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
    if paths is None:
        base = ""  # secret scanner checks all reachable history.
    print(f"Scope: code={code}; workflows={workflows}; full-history={not bool(base)}")
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as file:
            file.write(f"base={base}\ncode={str(code).lower()}\n")
            file.write(f"workflows={str(workflows).lower()}\n")


if __name__ == "__main__":
    main()
