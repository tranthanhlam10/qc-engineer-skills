import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Pipeline(unittest.TestCase):
    def test_retest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def run(*args):
                return subprocess.run(["python3", ROOT/"skills/retest-failed-cases/scripts/retest.py",
                                       *args], cwd=root, capture_output=True, text=True)
            old = dict(case_id="A", branch="5b", run_id="R1", role="user", status="FAIL", expected="x")
            data = json.dumps([old, dict(old, role="admin", status="PASS"),
                               dict(old, case_id="B", status="BLOCKED")])
            (root/"old").write_text(data)
            args = ("plan","old","--base","R1","--branch","5b","--build","B2","--run","R2")
            self.assertEqual(run(*args,"--case-id","Z").stdout.strip(),"[]")
            self.assertFalse((root/"runs").exists())
            self.assertEqual(run(*args).returncode,0)
            self.assertNotEqual(run(*args).returncode,0)
            new = dict(old, run_id="R2", build="B2", status="PASS", expected="y", evidence="a")
            (root/"new").write_text(json.dumps([new,dict(new,case_id="B",status="BLOCKED")]))
            self.assertEqual(run("compare","new","--run","R2").returncode,0)
            cases=json.loads((root/"runs/R2/comparison.json").read_text())["cases"]
            self.assertEqual([r["after"] for r in cases],["PASS","BLOCKED"])
            self.assertFalse(cases[0]["comparable"])
            self.assertEqual((root/"old").read_text(),data)

    def test_benchmark(self):
        folder=ROOT/"benchmarks/phase-2.6"
        evaluate=runpy.run_path(str(folder/"evaluate.py"))["evaluate"]
        row=dict(case="9508",sha256=json.loads((folder/"manifest.json").read_text())["9508"],
                 conditions="cli",repeat=1,agent="codex",provider="openai",model="sample",effort="low",
                 accepted=True,critical=False,input_tokens=10,output_tokens=0,duration_ms=2)
        data=[dict(row,arm="baseline",session="a"),dict(row,arm="candidate",session="b",accepted=False),
              dict(row,arm="candidate",session="c",input_tokens=None)]
        result=evaluate(data)["pairs"][0]["candidate"]
        self.assertEqual(result["duration_ms"],4)
        self.assertIsNone(result["input_tokens"])
        self.assertEqual(result["output_tokens"],0)
        with self.assertRaises(ValueError):
            evaluate(data[:1])
