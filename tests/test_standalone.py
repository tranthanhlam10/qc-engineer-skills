from pathlib import Path
import json
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Standalone(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        for folder in ("scripts", "config", "templates"):
            shutil.copytree(ROOT / folder, self.root / folder)
        self.folder = self.root / "work/QA-1"

    def cli(self, script, *args, payload=None):
        output = subprocess.check_output(["python3", "scripts/" + script + ".py", "--ticket", "QA-1", *args],
                                         input=payload, cwd=self.root, text=True, stderr=subprocess.PIPE)
        return json.loads(output)

    def source(self, role, rows):
        path = self.root / (role + ".json")
        path.write_text(json.dumps(rows))
        return self.cli("import-ticket-source", payload=json.dumps(dict(
            kind="local", role=role, locator=str(path), records=rows, mapping={"Expected": "expected"})))

    def test_report_and_stale(self):
        sid = self.source("execution", [dict(case_id="X", run_id=r, status="FAIL", priority="High",
                                            build="v2") for r in ("A", "B")])["id"]
        flags = ["--step", "7", "--source", sid, "--build", "v2", "--priority", "high"]
        self.assertEqual(self.cli("route-task", *flags)["status"], "BLOCKED")
        result = self.cli("route-task", *flags, "--run", "B")
        self.assertEqual(result["recommended_agent"], "antigravity", result)
        self.assertEqual([r["run_id"] for r in result["selected_records"]], ["B"])
        (self.root / "execution.json").write_text("changed")
        self.assertEqual(self.cli("route-task", *flags, "--run", "B")["status"], "BLOCKED")

    def test_ui_and_backend(self):
        self.source("test_cases", [dict(case_id="X")])
        flags = ["--input", "test_data=fixture-v2", "--environment", "testing"]
        self.assertEqual(self.cli("route-task", "--step", "5b", *flags)["status"], "BLOCKED")
        result = self.cli("route-task", "--step", "5b", *flags, "--build-ready",
                          "--build", "v3", "--browser", "codex")
        self.assertEqual(result["recommended_agent"], "codex")
        sample = ROOT / "skills/execute-testcases/references/backend-9432.md"
        (self.folder / "backend-runbook.md").write_text(sample.read_text().replace("YNMPECA-9432", "QA-1"))
        data = self.cli("route-task", "--step", "5a", *flags, "--verified-mcp", "codex=mysql_testing",
                        "--verified-mcp", "codex=clickhouse_testing")
        self.assertEqual(data["recommended_agent"], "codex")

    def test_retest(self):
        self.source("test_cases", [dict(case_id=k) for k in ("A", "B")])
        self.source("execution", [dict(case_id="A", run_id="R", status="PASS"),
                                  dict(case_id="B", run_id="R", status="FAIL")])
        result = self.cli("route-task", "--mode", "retest", "--step", "5b", "--run", "R",
                          "--environment", "testing", "--build", "v2", "--build-ready",
                          "--browser", "codex", "--input", "test_data=fixture")
        self.assertEqual(result["recommended_agent"], "codex")
        self.assertEqual([r["case_id"] for r in result["selected_records"]], ["B"])

    def test_modes_and_stop(self):
        self.source("execution", [dict(case_id="A",role=r,run_id="R",status="PASS")
                                  for r in ("user","admin")])
        before = {p:p.read_bytes() for p in self.folder.rglob("*") if p.is_file()}
        full = self.cli("route-task","--mode","full")
        self.assertEqual([s["step"] for s in full["steps"]],["1","2","3","3b","4","5a","5b","6","7"])
        self.assertEqual(self.cli("route-task","--mode","resume","--step","3","--end-step","4")["end_step"],"4")
        report = self.cli("route-task","--mode","standalone","--step","7","--run","R")
        self.assertEqual(len(report["selected_records"]),2)
        self.assertNotIn("steps",report)
        self.assertEqual(before,{p:p.read_bytes() for p in self.folder.rglob("*") if p.is_file()})
