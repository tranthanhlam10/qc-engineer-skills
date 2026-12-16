import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import audit
import report


class ReviewTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT/"assets/example.json").read_text(encoding="utf-8"))

    def test_sheet_offsets_and_execution(self):
        row = ["","TC_X_001","X","[High] [Edge] Lưu","A","B","C","OK","PASS"]
        a = audit.audit([(5,[""]+audit.FIELDS+["STATUS"]),(6,row),(8,row[:-1]+["FAIL"])],["X "])
        self.assertEqual(a["duplicate_ids"],[[6,8]])
        self.assertEqual(a["identical_candidates"],[[6,8]])
        self.assertEqual(a["module_mismatch"],{"X":[6,8]})
        self.assertIn([6,"VAGUE_EXPECTED"],a["flags"])

    def test_gate(self):
        d = self.data
        self.assertEqual(report.validate(d),"Cần sửa")
        d["findings"][0]["severity"]="BLOCKER"
        self.assertEqual(report.validate(d),"Bị chặn")
        d.update(findings=[],coverage=d["coverage"][:1])
        self.assertEqual(report.validate(d),"Cần xác nhận")
        d["complete"]=True
        self.assertEqual(report.validate(d),"Đạt trong phạm vi review")
        d["coverage"][0]["assertion"]="-"
        with self.assertRaises(ValueError):
            report.validate(d)

    def test_duplicate_variant(self):
        self.data["coverage"] *= 2
        with self.assertRaises(ValueError):
            report.validate(self.data)

    def test_export(self):
        with tempfile.TemporaryDirectory() as folder:
            dest=Path(folder)/"review"
            self.data["findings"][0]["issue"]="=1+1"
            report.render(self.data,dest)
            with (dest/"02-findings.csv").open(encoding="utf-8-sig") as f:
                self.assertEqual(list(csv.DictReader(f))[0]["issue"],"'=1+1")
            with self.assertRaises(FileExistsError):
                report.render(self.data,dest)


if __name__=="__main__":
    unittest.main()
