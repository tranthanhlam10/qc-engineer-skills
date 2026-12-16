import os
import tempfile
import unittest
from pathlib import Path

from jira_bug_skill.env_loader import load_dotenv_file, _parse_dotenv_line


class TestEnvLoader(unittest.TestCase):
    def test_parse_dotenv_line(self) -> None:
        self.assertEqual(_parse_dotenv_line('JIRA_BASE_URL="https://jira.example.com"'), ("JIRA_BASE_URL", "https://jira.example.com"))
        self.assertIsNone(_parse_dotenv_line("# comment"))
        self.assertEqual(_parse_dotenv_line("export JIRA_AUTH_MODE=bearer"), ("JIRA_AUTH_MODE", "bearer"))

    def test_load_does_not_override_existing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / ".env"
            path.write_text("JIRA_BASE_URL=https://from-file.example.com\n", encoding="utf-8")
            os.environ["JIRA_BASE_URL"] = "https://from-shell.example.com"
            try:
                count = load_dotenv_file(path)
                self.assertEqual(count, 0)
                self.assertEqual(os.environ["JIRA_BASE_URL"], "https://from-shell.example.com")
            finally:
                os.environ.pop("JIRA_BASE_URL", None)


if __name__ == "__main__":
    unittest.main()
