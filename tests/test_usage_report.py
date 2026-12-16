import json
from pathlib import Path
import runpy
import unittest

ROOT = Path(__file__).resolve().parents[1]
api = runpy.run_path(str(ROOT / "scripts/usage-report.py"))
NOW = api["instant"]("2026-12-16T14:00:00+07:00")
BASE = dict(time=NOW.isoformat(), task_id="TC-1", run_id="r1", step="3", skill="write-test-cases",
            agent="codex", provider="openai", result="failed")
Q = dict(window="5h", source="cli", measured_at=BASE["time"], used_percent=0)


def report(*rows):
    return api["report"]([json.dumps(r) for r in rows], NOW)


class Usage(unittest.TestCase):
    def test_null_zero_retry_duplicate_cache(self):
        first = dict(BASE, input_tokens=50, cache_tokens=30, output_tokens=0)
        retry = dict(BASE, run_id="r2", result="accepted", input_tokens=10, output_tokens=2)
        data = report(first, retry, first, dict(BASE, run_id="r3"))
        self.assertEqual((data["runs"], data["duplicates"]), (3, 1))
        group = data["groups"][0]
        self.assertEqual(group["measured_sums"]["total_tokens"], 62)
        self.assertEqual(group["missing_runs"]["output_tokens"], 1)
        self.assertEqual(group["missing_runs"]["total_tokens"], 1)
        self.assertIsNone(group["measured_sums"]["duration_ms"])
        self.assertEqual(group["outcomes"], {"accepted": 1, "failed": 2})

    def test_separate_providers_and_tasks(self):
        data = report(BASE, dict(BASE, run_id="r2", provider="anthropic", agent="claude_code"),
                      dict(BASE, run_id="r3", task_id="TC-2"))
        self.assertEqual(len(data["groups"]), 3)
        self.assertEqual(data["quota"]["codex/openai"]["action"], "unknown")

    def test_boundaries(self):
        for n, expected in [(None, "unknown"), (0, "normal"), (49.9, "normal"), (50, "economize"),
                            (75, "consider_fallback"), (90, "reserve"), (100, "exhausted")]:
            data = report(dict(BASE, quota=[dict(Q, used_percent=n)]))
            self.assertEqual(data["quota"]["codex/openai"]["action"], expected)

    def test_windows(self):
        old = dict(Q, measured_at="2026-12-16T12:00:00+07:00", used_percent=100)
        expired = dict(old, reset_at="2026-12-16T13:00:00+07:00")
        self.assertEqual(report(dict(BASE, quota=[expired]))["quota"]["codex/openai"]["action"], "unknown")
        data = report(dict(BASE, quota=[Q, dict(Q, window="weekly", used_percent=91)]),
                      dict(BASE, run_id="r2", quota=[old]))
        self.assertEqual(data["quota"]["codex/openai"]["used_percent"], 91)

    def test_invalid(self):
        for change in [dict(prompt="example"), dict(input_tokens=-1), dict(quota=[dict(Q, used_percent=101)]),
                       dict(input_tokens=0, cache_tokens=1), dict(actual_model="sk-test")]:
            with self.assertRaises(ValueError):
                report(dict(BASE, **change))
        with self.assertRaises(ValueError):
            report(BASE, dict(BASE, result="accepted"))
