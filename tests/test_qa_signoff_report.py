import csv
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[1]
api = runpy.run_path(str(ROOT / "skills/generate-qa-signoff-report/scripts/build_report.py"))


class SignoffReport(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def csv(self, name, fields, rows):
        path = self.root / name
        with path.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        return path

    def results(self, fields, rows):
        """Nguồn ghi đủ môi trường và build đích, nên mỗi test chỉ kiểm phần của nó."""
        return self.csv("results.csv", [*fields, "environment", "build"], [dict(r, environment="testing", build="b2") for r in rows])

    def report(self, scope, results, run="R2", **kwargs):
        args = SimpleNamespace(ticket="QA-1", scope=scope, results=results, run=run,
                               environment="testing", build="b2", bugs=None,
                               bug_means_fail=False)
        args.__dict__.update(kwargs)
        return api["build"](args)

    def test_counts_retest_blocked_and_missing(self):
        scope = self.csv("scope.csv", ["case_id", "role", "variant"], [
            {"case_id": "A", "role": "user", "variant": "v1"},
            {"case_id": "A", "role": "admin", "variant": "v1"},
            {"case_id": "B", "role": "user", "variant": ""},
            {"case_id": "C", "role": "", "variant": ""},
        ])
        (self.root / "a.png").write_bytes(b"png")
        results = self.results(["case_id", "role", "variant", "run_id", "status", "executed_at", "evidence"], [
            {"case_id": "A", "role": "user", "variant": "v1", "run_id": "R1", "status": "FAIL"},
            {"case_id": "A", "role": "user", "variant": "v1", "run_id": "R2", "status": "FAIL", "executed_at": "2026-12-18T09:00:00+07:00"},
            {"case_id": "A", "role": "user", "variant": "v1", "run_id": "R2", "status": "PASS", "executed_at": "2026-12-18T10:00:00+07:00", "evidence": "a.png"},
            {"case_id": "A", "role": "admin", "variant": "v1", "run_id": "R2", "status": "BLOCKED"},
            {"case_id": "B", "role": "user", "variant": "", "run_id": "R2", "status": "BUG"},
        ])
        text = self.report(scope, results)
        for row in ("| Tổng case trong scope | 4 |", "| PASS | 1 |", "| BLOCKED | 1 |",
                    "| CHƯA KẾT LUẬN | 1 |", "| THIẾU KẾT QUẢ | 1 |",
                    "| Pass rate = PASS / (PASS + FAIL) | 100.0% |",
                    "| Execution rate = (PASS + FAIL) / tổng scope | 25.0% |"):
            self.assertIn(row, text)
        mapped = self.report(scope, results, bug_means_fail=True)
        self.assertIn("| FAIL | 1 |", mapped)
        self.assertIn("| Pass rate = PASS / (PASS + FAIL) | 50.0% |", mapped)

    def test_pass_needs_real_evidence(self):
        (self.root / "empty.png").touch()
        (self.root / "ok.png").write_bytes(b"png")
        cases = {"A": "ok.png", "B": "", "C": "da xem tren man hinh", "D": "empty.png", "E": "https://drive.example/shot"}
        results = self.results(["case_id", "run_id", "status", "evidence"], [
            *({"case_id": k, "run_id": "R2", "status": "PASS", "evidence": v} for k, v in cases.items()),
            {"case_id": "F", "run_id": "R2", "status": "FAIL", "evidence": ""}])
        text = self.report(None, results)
        self.assertIn("| PASS | 2 |", text)
        self.assertIn("| CHƯA KẾT LUẬN | 3 |", text)
        self.assertIn("| FAIL | 1 |", text)  # thiếu bằng chứng không được làm mất một FAIL
        self.assertIn("FAIL chưa có bằng chứng gốc: F.", text)
        self.assertIn("PASS chỉ có link bằng chứng, mở kiểm trước khi chốt: E.", text)

    def test_zero_denominator_and_unknown_scope(self):
        scope = self.csv("empty.csv", ["case_id", "role", "variant"], [])
        results = self.csv("results.csv", ["case_id", "run_id", "status"], [])
        text = self.report(scope, results)
        self.assertIn("| Tổng case trong scope | 0 |", text)
        self.assertIn("| Execution rate = (PASS + FAIL) / tổng scope | N/A |", text)
        with self.assertRaisesRegex(ValueError, "chưa xác định scope"):
            self.report(None, results)

    def test_source_without_environment_or_build_is_not_concluded(self):
        (self.root / "ok.png").write_bytes(b"png")
        results = self.csv("results.csv", ["case_id", "run_id", "status", "evidence"], [
            {"case_id": "A", "run_id": "R2", "status": "PASS", "evidence": "ok.png"}])
        for target, why in ((dict(build=None), "PASS, nguồn không ghi môi trường"), (dict(environment=None), "PASS, nguồn không ghi build")):
            text = self.report(None, results, **target)
            self.assertIn("| PASS | 0 |", text)
            self.assertIn(why, text)
        text = self.report(None, results, build=None, environment=None)
        self.assertIn("| PASS | 1 |", text)
        self.assertIn("1 kết quả không ghi môi trường", text)

    def test_conflicting_duplicate_rejected(self):
        results = self.csv("results.csv", ["case_id", "run_id", "status"], [
            {"case_id": "A", "run_id": "R2", "status": "PASS"},
            {"case_id": "A", "run_id": "R2", "status": "FAIL"},
        ])
        with self.assertRaisesRegex(ValueError, "Retest trùng"):
            self.report(None, results)

    def test_bugs_are_optional_and_grouped(self):
        scope = self.csv("scope.csv", ["case_id", "role", "variant"], [])
        results = self.csv("results.csv", ["case_id", "run_id", "status"], [])
        self.assertIn("chưa xác minh", self.report(scope, results))
        bugs = self.csv("bugs.csv", ["issue", "severity", "is_open"], [
            {"issue": "QA-10", "severity": "Critical", "is_open": "true"},
            {"issue": "QA-11", "severity": "Major", "is_open": ""},
        ])
        text = self.report(scope, results, bugs=bugs)
        self.assertIn("Bug mở Critical: 1 (QA-10)", text)
        self.assertIn("Bug chưa rõ trạng thái: QA-11", text)

    def test_build_mismatch_and_no_overwrite(self):
        scope = self.csv("scope.csv", ["case_id", "role", "variant"], [
            {"case_id": "A", "role": "", "variant": ""}])
        results = self.csv("results.csv", ["case_id", "run_id", "status", "build"], [
            {"case_id": "A", "run_id": "R2", "status": "PASS", "build": "wrong"}])
        with self.assertRaisesRegex(ValueError, "Build không khớp"):
            self.report(scope, results)
        output = self.root / "04-results.md"
        output.write_text("old")
        proc = subprocess.run(["python3", str(ROOT / "skills/generate-qa-signoff-report/scripts/build_report.py"),
                               "--ticket", "QA-1", "--scope", str(scope), "--results", str(results),
                               "--run", "R2", "--output", str(output)], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(output.read_text(), "old")


if __name__ == "__main__":
    unittest.main()
