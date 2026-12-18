"""Run OSV-Scanner and fail CI for high or critical dependency vulnerabilities."""

import json
import subprocess
import sys


BLOCKING_CVSS = 7.0
BLOCKING_SEVERITIES = {"HIGH", "CRITICAL"}


def high_cvss(group: dict) -> bool:
    severity = group["max_severity"]
    if severity == "":
        return False
    if isinstance(severity, bool):
        raise ValueError("Invalid CVSS score")
    score = float(severity)
    if not 0 <= score <= 10:
        raise ValueError("Invalid CVSS score")
    return score >= BLOCKING_CVSS


def high_advisory(advisory: dict) -> bool:
    labels = [(advisory.get("database_specific") or {}).get("severity")]
    labels.extend(
        severity.get("score")
        for severity in advisory.get("severity") or []
        if severity.get("type") == "Ubuntu"
    )
    return any(
        isinstance(label, str) and label.upper() in BLOCKING_SEVERITIES
        for label in labels
    )


def has_blocking_vulnerabilities(report: dict, scanner_status: int) -> bool:
    if not isinstance(report, dict) or not isinstance(report.get("results"), list):
        raise ValueError("Missing results array")

    has_groups = False
    blocked = False
    for result in report["results"]:
        packages = result["packages"]
        if not isinstance(packages, list):
            raise ValueError("Invalid packages array")
        for package in packages:
            groups = package["groups"]
            advisories = package["vulnerabilities"]
            if not isinstance(groups, list) or not isinstance(advisories, list):
                raise ValueError("Invalid vulnerability arrays")
            if advisories and not groups:
                raise ValueError("Missing vulnerability groups")

            has_groups = has_groups or bool(groups)
            if any(high_cvss(group) for group in groups) or any(
                high_advisory(advisory) for advisory in advisories
            ):
                blocked = True

    if scanner_status == 1 and not has_groups:
        raise ValueError("Missing vulnerability groups")
    return blocked


def main() -> int:
    scan = subprocess.run(
        [
            "osv-scanner", "scan", "source", "--recursive", "--no-resolve",
            "--no-call-analysis=all", "--no-ignore", "--allow-no-lockfiles",
            "--format", "json", ".",
        ],
        stdout=subprocess.PIPE,
        text=True,
        check=False,
    )

    # Exit 1 reports vulnerabilities; other failures must still block CI.
    if scan.returncode not in (0, 1):
        return scan.returncode if scan.returncode > 0 else 1

    print(scan.stdout)
    try:
        blocked = has_blocking_vulnerabilities(json.loads(scan.stdout), scan.returncode)
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        print(f"::error::Invalid OSV-Scanner report: {error}", file=sys.stderr)
        return 1

    if blocked:
        print("::error::OSV-Scanner found high or critical vulnerabilities.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
