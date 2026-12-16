import unittest
from scope import has_application_files, likely_manifest, scope


class ScopeTests(unittest.TestCase):
    def test_docs_only(self):
        self.assertEqual(scope(["README.md", "docs/usage.md"]), (False, False))

    def test_source_change(self):
        self.assertEqual(scope(["src/app.ts"]), (True, False))

    def test_control_change(self):
        self.assertEqual(scope([".github/workflows/ci.yml"]), (True, True))
        self.assertEqual(scope([".ci/scan.sh"]), (True, True))
        self.assertEqual(scope([".pre-commit-config.yaml"]), (True, True))

    def test_application_files(self):
        self.assertFalse(has_application_files(["README.md", ".ci/scope.py", ".ci/scan.sh"]))
        self.assertTrue(has_application_files(["README.md", "src/main.py"]))
        self.assertTrue(has_application_files([".ci/custom-script.py"]))

    def test_manifest_detection(self):
        self.assertTrue(likely_manifest("backend/requirements-dev.txt"))
        self.assertTrue(likely_manifest("src/package-lock.json"))
        self.assertFalse(likely_manifest("README.md"))

    def test_missing_or_empty_diff(self):
        self.assertEqual(scope(None), (True, True))
        self.assertEqual(scope([]), (True, True))


if __name__ == "__main__":
    unittest.main()
