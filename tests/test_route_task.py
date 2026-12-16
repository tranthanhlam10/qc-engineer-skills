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

    def test_unknown_and_tier(self):
        d = self.go("--complexity", "high")
        self.assertEqual(d["quota"]["claude_code"]["action"], "unknown")
        self.assertEqual((d["recommended_agent"], d["model_tier"], d["model_id"]),
                         ("claude_code", "L3", None))
        self.assertEqual(self.go("--risk", "ws_ms_pricing")["model_tier"], "L3")

    def test_exhausted(self):
        args = ["--quota", "claude_code=100"]
        self.assertEqual(self.go(*args)["recommended_agent"], "codex")
        self.assertEqual(self.go(*args, "--quota", "codex=100")["status"], "BLOCKED")

    def test_no_agent(self):
        d = self.go("--exclude", "claude_code", "--exclude", "codex")
        self.assertIsNone(d["recommended_agent"])
        self.assertEqual(d["status"], "BLOCKED")

    def test_mcp(self):
        args = ["--require-mcp", "mysql_testing"]
        self.assertEqual(self.go(*args)["status"], "BLOCKED")
        d = self.go(*args, "--verified-mcp", "codex=mysql_testing")
        self.assertEqual(d["recommended_agent"], "codex")
        self.assertIsNone(d["fallback_agent"])

    def test_build_and_browser(self):
        args = ["--environment", "testing", "--browser", "codex"]
        self.assertEqual(self.go(*args, skill="test-ui")["status"], "BLOCKED")
        d = self.go(*args, "--build-ready", skill="test-ui")
        self.assertEqual(d["recommended_agent"], "codex")
        self.assertIsNone(d["fallback_agent"])

    def test_log(self):
        now = datetime.now(timezone.utc).isoformat()
        row = dict(time=now, task_id="A", run_id="r1", step="3", skill="write-test-cases",
                   agent="claude_code", provider="anthropic", result="accepted",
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

    def test_verified_model(self):
        m = self.agents["codex"]["models"][0]
        m.update(tier="L2", smoke_test="passed")
        self.assertEqual(self.go()["model_id"], m["id"])

    def test_all_skills(self):
        for name in CFG["skills"]:
            self.assertIn("HANDOFF.md", self.go(skill=name)["context_files"])
