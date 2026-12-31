from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import runpy
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
api = runpy.run_path(str(ROOT / "scripts/route-task.py"))
CFG = api["yaml_file"]("skill-routing.yaml")
AGENTS = api["yaml_file"]("models.yaml")["agents"]


class Route(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name).resolve() / "QC-1"
        shutil.copytree(ROOT / "templates/ticket", self.folder)
        self.agents = deepcopy(AGENTS)

    def go(self, *args, skill="write-test-cases"):
        parsed = api["args_for"](["--ticket", "QC-1", "--skill", skill, *args])
        return api["route"](parsed, self.folder, CFG, self.agents)

    def test_shared_claude_only_for_planning(self):
        for name, route in CFG["skills"].items():
            if name != "write-test-plan":
                self.assertNotIn("claude_code", (route["primary_agent"], route["fallback_agent"]))
        self.assertEqual(self.go(skill="write-test-plan")["recommended_agent"], "claude_code")
        self.assertEqual(self.go("--quota", "claude_code=100", skill="write-test-plan")["recommended_agent"], "antigravity")
        self.agents["antigravity"]["models"] = [
            dict(id="claude-opus", tier="L3", smoke_test="passed"),
            dict(id="gemini-example", tier="L3", smoke_test="passed")]
        self.assertEqual(self.go("--complexity", "high")["model_id"], "gemini-example")
        self.agents["antigravity"]["models"].pop()
        result = self.go("--complexity", "high")
        self.assertEqual((result["recommended_agent"], result["model_id"]), ("antigravity", "claude-opus"))
        self.agents["antigravity"]["models"][0]["smoke_test"] = "not_run"
        self.assertIsNone(self.go("--complexity", "high")["model_id"])

    def test_unknown_and_tier(self):
        d = self.go("--complexity", "high")
        self.assertEqual(d["quota"]["antigravity"]["action"], "unknown")
        self.assertEqual((d["recommended_agent"], d["model_tier"], d["model_id"]),
                         ("antigravity", "L3", None))
        self.assertEqual(self.go("--risk", "ws_ms_pricing")["model_tier"], "L3")

    def test_exhausted(self):
        args = ["--quota", "antigravity=100"]
        self.assertEqual(self.go(*args)["recommended_agent"], "codex")
        self.assertEqual(self.go(*args, "--quota", "codex=100")["status"], "BLOCKED")

    def test_no_agent(self):
        d = self.go("--exclude", "antigravity", "--exclude", "codex")
        self.assertIsNone(d["recommended_agent"])
        self.assertEqual(d["status"], "BLOCKED")

    def test_mcp(self):
        args = ["--require-mcp", "mysql_testing"]
        self.assertEqual(self.go(*args)["status"], "BLOCKED")
        d = self.go(*args, "--verified-mcp", "codex=mysql_testing")
        self.assertEqual(d["recommended_agent"], "codex")
        self.assertIsNone(d["fallback_agent"])

    def test_mcp_alias_preserves_agent_scope(self):
        for required, verified in (("google_sheets", "google-sheets"), ("google-sheets", "google_sheets")):
            result = self.go("--require-mcp", required, "--verified-mcp", "antigravity=" + verified)
            self.assertEqual(result["recommended_agent"], "antigravity")
            self.assertIsNone(result["fallback_agent"])
            self.assertIn("--verified-mcp codex=", " ".join(result["excluded"]["codex"]))

    def test_build_and_browser(self):
        args = ["--environment", "testing", "--browser", "codex"]
        self.assertEqual(self.go(*args, skill="test-ui")["status"], "BLOCKED")
        d = self.go(*args, "--build-ready", skill="test-ui")
        self.assertEqual(d["recommended_agent"], "codex")
        self.assertIsNone(d["fallback_agent"])

    def test_log(self):
        now = datetime.now(timezone.utc).isoformat()
        row = dict(time=now, task_id="A", run_id="r1", step="3", skill="write-test-cases",
                   agent="antigravity", provider="google", result="accepted",
                   quota=[dict(window="5h", source="cli", measured_at=now, used_percent=100)])
        log = self.folder / "usage-log.jsonl"
        log.write_text(json.dumps(row))
        self.assertEqual(self.go()["recommended_agent"], "codex")
        self.assertEqual(log.read_text(), json.dumps(row))

    def test_version_and_missing(self):
        h = self.folder / "HANDOFF.md"
        h.write_text(h.read_text().replace("01-test-plan.md", "plan-v2.md"))
        self.assertEqual(self.go()["status"], "BLOCKED")
        (self.folder / "plan-v2.md").touch()
        d = self.go()
        self.assertIn("plan-v2.md", d["context_files"])
        self.assertNotIn("01-test-plan.md", d["context_files"])
        self.assertTrue(d["warnings"])

    def test_script_only(self):
        d = self.go("--stage", "check_structure", skill="review-test-artifacts")
        self.assertEqual(d["status"], "SCRIPT_ONLY")
        self.assertIsNone(d["recommended_agent"])

    def test_orca_fallback_and_escalation(self):
        fallback = self.go("--quota", "claude_code=100", skill="write-test-plan")
        self.assertIsNone(fallback["orca_surface"])
        self.assertEqual(fallback["orca_candidate"], "--agent antigravity --model gemini-4-neon --effort medium")
        high = self.go("--risk", "multiple_services", skill="write-test-plan")
        self.assertEqual(high["orca_candidate"], "--agent antigravity --model claude-opus-5-5 --effort high")
        low = self.go("--stage", "extract_sources", skill="review-requirements")
        self.assertEqual(low["orca_candidate"], "--agent antigravity --model gemini-4-neon --effort low")

    def test_orca_unknown_model_or_effort(self):
        model = self.agents["codex"]["models"][0]
        for change in (dict(efforts="unknown"), dict(id="unknown", efforts=["medium"], tier="L2", smoke_test="passed")):
            model.update(change)
            result = self.go("--exclude", "antigravity")
            self.assertIsNone(result["orca_candidate"])
            self.assertEqual(result["status"], "NEEDS_VERIFICATION")
            self.assertIn("orca agent models", result["missing"][0])

    def test_verified_model(self):
        m = self.agents["codex"]["models"][0]
        m.update(tier="L2", smoke_test="passed")
        result = self.go()
        self.assertEqual(result["model_id"], m["id"])
        self.assertEqual(result["status"], "RECOMMENDED")
        self.assertEqual(result["orca_surface"], "terminal")
        self.assertEqual(result["orca_candidate"], "--agent codex --model gpt-6.3-astra --effort medium")
        config = deepcopy(CFG)
        del config["orca"]
        args = api["args_for"](["--ticket", "QC-1", "--skill", "write-test-cases"])
        missing = api["route"](args, self.folder, config, self.agents)
        self.assertEqual(missing["status"], "NEEDS_VERIFICATION")
        self.assertIsNone(missing["orca_candidate"])
        self.assertIsNone(missing["orca_surface"])

    def test_bad_usage_and_exhausted(self):
        now = datetime.now(timezone.utc).isoformat()
        row = dict(time=now, task_id="A", run_id="r1", step="3", skill="write-test-cases",
                   agent="antigravity", provider="google", result="accepted",
                   quota=[dict(window="5h", source="cli", measured_at=now, used_percent=100)])
        log = self.folder / "usage-log.jsonl"
        log.write_text(json.dumps(row) + "\n{invalid\n")
        d = self.go()
        self.assertEqual(d["recommended_agent"], "codex")
        self.assertEqual(d["quota"]["antigravity"]["action"], "exhausted")
        self.assertTrue(any("dòng 2" in w for w in d["warnings"]))

    def test_backend_runbook(self):
        args = ("--environment", "testing", "--verified-mcp", "codex=mysql_testing",
                "--verified-mcp", "codex=clickhouse_testing")
        parsed = api["args_for"](["--ticket", "QC-1", "--skill", "execute-testcases", *args])
        self.assertEqual(api["route"](parsed, self.folder, CFG, self.agents)["status"], "BLOCKED")
        sample = ROOT / CFG["backend_runbooks"]["YNMPECA-9432"]
        local = self.folder / "backend-runbook.md"
        local.write_text(sample.read_text().replace("ticket: YNMPECA-9432", "ticket: QC-1"))
        self.assertEqual(self.go(*args, skill="execute-testcases")["recommended_agent"], "codex")
        self.assertEqual(self.go("--environment", "testing", skill="execute-testcases")["status"], "BLOCKED")
        local.unlink()
        parsed.ticket = "YNMPECA-9432"
        self.assertEqual(api["route"](parsed, self.folder, CFG, self.agents)["recommended_agent"], "codex")

    def test_all_skills(self):
        for name in CFG["skills"]:
            self.assertIn("HANDOFF.md", self.go(skill=name)["context_files"])
