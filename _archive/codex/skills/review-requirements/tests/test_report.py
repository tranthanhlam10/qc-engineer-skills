import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from report import render, review


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "assets/example.json").read_text(encoding="utf-8"))
        self.items = self.data["items"]

    def test_priority_and_scope(self):
        self.items.reverse()
        status, questions = review(self.data)
        self.assertEqual([q["id"] for q in questions], ["Q01", "Q02"])
        self.assertIn("một phần", status)
        self.items[0]["block"] = "ALL"
        self.assertIn("Chưa thể", review(self.data)[0])

    def test_closed_not_reopened(self):
        self.items[1]["state"] = "CONFIRMED"
        with self.assertRaises(ValueError):
            review(self.data)
        self.items[1].pop("question")
        self.assertEqual([q["id"] for q in review(self.data)[1]], ["Q02"])

    def test_missing_sources(self):
        for refs in (["BA"], ["BA","BA"], ["BA","UNREAD"]):
            self.items[1]["refs"] = refs
            with self.assertRaises(ValueError):
                review(self.data)

    def test_duplicate(self):
        self.items[2]["question"] = self.items[1]["question"].upper()
        with self.assertRaises(ValueError):
            review(self.data)

    def test_partial_with_no_questions(self):
        del self.items[1:]
        self.data["partial"] = True
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "result"
            self.assertIn("sơ bộ", render(self.data, out))
            with (out/"00-need-confirm.csv").open(encoding="utf-8-sig") as f:
                self.assertEqual(len(list(csv.reader(f))), 1)
            with self.assertRaises(FileExistsError):
                render(self.data, out)

    def test_export(self):
        self.items[1]["owner"] = "=demo"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "result"
            render(self.data, out)
            with (out/"00-need-confirm.csv").open(encoding="utf-8-sig") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(rows[0]["Owner"], "'=demo")
            self.assertEqual(len(rows), 2)
            self.assertIn(self.items[0]["fact"], (out/"00-context.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
