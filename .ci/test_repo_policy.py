import unittest

from repo_policy import sensitive_path, template_path, likely_manifest


class RepositoryPolicyTests(unittest.TestCase):
    def test_sensitive_files(self):
        for path in [
            ".env", "server/.env.prod", "keys/app.key", "data/example.sqlite",
            "nested/.aws/config", "terraform.tfstate.backup", "id_ed25519",
        ]:
            with self.subTest(path=path):
                self.assertTrue(sensitive_path(path))

    def test_allowed_examples(self):
        for path in [
            "config/.env.example", "app.py", "src/db/migrations/001.sql",
            "README.md", "images/logo.png",
        ]:
            with self.subTest(path=path):
                self.assertFalse(sensitive_path(path))

    def test_manifest(self):
        self.assertTrue(likely_manifest("backend/requirements-dev.txt"))
        self.assertTrue(likely_manifest("src/package-lock.json"))
        self.assertFalse(likely_manifest("README.md"))

    def test_template_mode(self):
        self.assertTrue(template_path(".ci/scope.py"))
        self.assertTrue(template_path("docs/setup.md"))
        self.assertFalse(template_path("src/main.go"))
        self.assertFalse(template_path("package.json"))
        self.assertFalse(template_path("docs/script.py"))


if __name__ == "__main__":
    unittest.main()
