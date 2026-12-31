import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Daily(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        for name in ("templates", "config", "scripts"):
            shutil.copytree(ROOT/name,self.root/name)

    def cli(self,*args):
        return subprocess.check_output(args,cwd=self.root,text=True)

    def create(self,ticket,*flags):
        self.cli("bash","scripts/new-ticket.sh",ticket,*flags)
        return self.root/"work"/ticket

    def route(self,ticket,*flags):
        return json.loads(self.cli("python3","scripts/route-task.py","--ticket",ticket,*flags))

    def test_daily(self):
        folder=self.create("QA-1")
        hand=folder/"HANDOFF.md"
        text=hand.read_text().replace("Bước 1 · Antigravity","Bước 5a · Codex")
        text=text.replace("5a. Chạy backend | Codex | ⬜","5a. Chạy backend | Codex | ⛔")
        hand.write_text(text.replace("Mỗi nhánh", "| 5b | READY | P0 | Antigravity | | 2020-01-01 | | Verify |\n\nMỗi nhánh"))
        (folder/"00-need-confirm.csv").write_text(
            "ID,Need Confirm,Status,Owner,Answer,Confirmed By,Decision Source\n"
            "Q1,Old,,,,,\nQ2,Done,Resolved,BA,yes,BA,AC1\nQ3,Why,Open,Dev,,,\nQ3,Why,Open,Dev,,,\n")
        (self.create("QA-2")/"00-need-confirm.csv").write_bytes(b"\xff")
        self.create("QA-3","--profile","lite","--branch","5b")
        def snapshot():
            return {p:p.read_bytes() for p in (self.root/"work").rglob("*") if p.is_file()}
        before=snapshot()
        data=json.loads(self.cli("python3","scripts/today.py","--json"))
        self.assertEqual(before,snapshot())
        self.assertEqual(data,json.loads(self.cli("python3","scripts/today.py","--json")))
        self.assertTrue(data["warnings"])
        self.assertTrue(data["items"][0]["overdue"])
        found=[(r["step"],r["state"]) for r in data["items"] if r["ticket"]=="QA-1"]
        self.assertCountEqual(found,[("5a","WAIT"),("5b","READY"),("Q1","CHECK"),("Q3","WAIT")])
        self.assertTrue(any(r["ticket"]=="QA-3" for r in data["items"]))

    def test_dash_means_no_due_date(self):
        hand=self.create("QA-1")/"HANDOFF.md"
        hand.write_text(hand.read_text().replace("Mỗi nhánh", "| 5b | READY | P1 | Antigravity | | — | | Verify |\n\nMỗi nhánh",1))
        data=json.loads(self.cli("python3","scripts/today.py","--json"))
        self.assertEqual((data["warnings"],data["items"][0]["due"]),([],""))

    def test_profiles(self):
        folder=self.create("QA-1","--profile","lite","--branch","5b")
        self.assertFalse((folder/"01-test-plan.md").exists())
        for path in (folder,self.create("QA-3","--profile","lite","--branch","5a")):  # link Kết quả trong HANDOFF mở được ngay
            links=re.findall(r"\[Kết quả\]\((.+?)\)",(path/"HANDOFF.md").read_text())
            self.assertEqual([(path/n).is_file() for n in links],[True])
        lite=self.route("QA-1","--mode","full")
        self.assertEqual((lite["step"],lite["status"]),("5b","BLOCKED"))
        self.assertEqual(self.route("QA-1","--mode","resume","--complexity","high")["status"],"NEED_CONFIRM")
        self.create("QA-2","--profile","standard")
        plan=self.route("QA-2","--mode","full")
        self.assertEqual([r["step"] for r in plan["steps"]],["1","3","4","5a","5b","6","7"])
        self.assertEqual(self.route("QA-2","--step","3b")["step"],"3b")
        report=self.route("QA-2","--step","7","--input","scope=all","--input","results=csv","--run","R1")
        self.assertEqual(report["step"],"7")
        self.assertNotIn("steps",report)
        self.assertEqual(report["orca_candidate"], "--agent antigravity --model gemini-4-neon --effort medium")
        self.assertIsNone(lite["orca_candidate"])
        ui = ("--mode", "full", "--environment", "testing", "--build", "B1", "--build-ready",
              "--browser", "codex", "--input", "cases=TC1", "--input", "expected=ok", "--input", "test_data=fixture")
        self.assertEqual(self.route("QA-1", *ui)["orca_candidate"], "--agent codex --model gpt-6.3-astra --effort medium")
        self.assertIsNone(self.route("QA-1", *ui, "--complexity", "high")["orca_candidate"])
        self.create("QA-4", "--profile", "full")
        full = self.route("QA-4", "--mode", "full", "--input", "scope=cart", "--input", "requirements=AC1",
                          "--input", "confirmed_rules=R1")
        plan = next(r for r in full["steps"] if r["step"] == "2")
        self.assertEqual(plan["orca_candidate"], "--agent claude --model claude-sonnet-5-5 --effort medium")
        self.assertEqual(plan["status"], "NEEDS_VERIFICATION")
        self.assertIsNone(plan["model_id"])
