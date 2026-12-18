import io
import json
import subprocess
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from audit_dependencies import main


def package(score, *, github=None, ubuntu=None):
    advisory = {"id": "TEST-1"}
    if github is not None:
        advisory["database_specific"] = {"severity": github}
    if ubuntu is not None:
        advisory["severity"] = [{"type": "Ubuntu", "score": ubuntu}]
    return {
        "package": {"name": "example", "version": "1.0"},
        "groups": [{"ids": ["TEST-1"], "max_severity": score}],
        "vulnerabilities": [advisory],
    }


def report(*packages):
    return json.dumps({"results": [{"packages": list(packages)}]})


class DependencyAuditTests(unittest.TestCase):
    def check_scan(self, status, output, expected):
        result = subprocess.CompletedProcess([], status, stdout=output)
        with (
            patch("audit_dependencies.subprocess.run", return_value=result) as scan,
            redirect_stdout(io.StringIO()),
            redirect_stderr(io.StringIO()),
        ):
            self.assertEqual(main(), expected)
            scan.assert_called_once()

    def test_severity_policy(self):
        cases = [
            ("low", package("2.0"), 0),
            ("medium", package("6.9"), 0),
            ("high threshold", package("7.0"), 1),
            ("critical", package("9.9"), 1),
            ("unknown", package(""), 0),
            ("advisory high", package("", github="high"), 1),
            ("advisory critical", package("", github="CRITICAL"), 1),
            ("advisory medium", package("", github="medium"), 0),
            ("Ubuntu critical", package("", ubuntu="critical"), 1),
            ("mixed labels", package("5", github="medium", ubuntu="HIGH"), 1),
        ]
        for name, dependency, expected in cases:
            with self.subTest(name=name):
                self.check_scan(1, report(dependency), expected)

    def test_no_vulnerabilities(self):
        self.check_scan(0, '{"results": []}', 0)

    def test_mixed_vulnerabilities(self):
        self.check_scan(1, report(package("2"), package("8")), 1)

    def test_operational_errors(self):
        for status, expected in [(127, 127), (128, 128), (129, 129), (-9, 1)]:
            with self.subTest(status=status):
                self.check_scan(status, "", expected)

    def test_invalid_reports(self):
        cases = [
            (0, ""),
            (0, "{"),
            (0, "{}"),
            (0, '{"results": {}}'),
            (0, '{"results": [{"packages": {}}]}'),
            (1, '{"results": []}'),
            (1, report({"groups": [], "vulnerabilities": [{"id": "TEST-1"}]})),
            (1, report(package("not a score"))),
            (1, report(package("-1"))),
            (1, report(package("10.1"))),
            (1, report(package("nan"))),
            (1, report(package(True))),
            (0, '{"results": []} {"results": []}'),
        ]
        for status, output in cases:
            with self.subTest(status=status, output=output):
                self.check_scan(status, output, 1)


if __name__ == "__main__":
    unittest.main()
