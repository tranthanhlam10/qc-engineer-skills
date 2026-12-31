"""Kiểm mẫu kết quả chung: ghi, bảng đọc nhanh, retest, báo cáo gộp và router trên dữ liệu giả."""
import csv
import json
import subprocess
import unittest

from test_token_tools import Sandbox

CASES = """# Test cases

| TEST CASE ID | MODULE/FEATURE | TEST NAME | PRE-CONDITION | TEST STEPS | TEST DATA | EXPECTED RESULT |
|---|---|---|---|---|---|---|
| TC_A_001 | A | [High] [Positive] mot | - | - | - | Hiện giá |
| TC_A_002 | A | [Low] [Edge] hai | - | - | - | Đủ 58 dòng; không trùng ID<br>khớp DB |
| TC_A_003 | A | [Low] [Edge] ba | - | - | - | Có nút \\| Save |

| AC | TC ID | Ghi chú |
|---|---|---|
| AC1 | TC_A_001 | bảng khác, không phải test case |
"""
# Mẫu trống trước 24/12/2026, còn nằm trong các ticket tạo từ trước.
OLD_BLANK = """# Kết quả UI

Trạng thái theo skill gồm PASS, BUG, BLOCKED, NOT RUN. Ghi màn hình, trình duyệt và vai trò. Khi có lỗi, liên kết ảnh tại thời điểm lỗi nếu phù hợp.

| TC ID | Biến thể và TD ID | Build, môi trường | Run ID và thời điểm | Expected | Actual | Trạng thái | Bằng chứng hoặc lý do |
|---|---|---|---|---|---|---|---|

Thêm dòng mới khi chạy lại. Lưu [bằng chứng](evidence/) theo TC và run ID.
"""


class Results(Sandbox):
    def setUp(self):
        super().setUp()
        self.folder = self.ticket("QA-1")
        self.cases = self.folder / "02-test-cases.md"
        self.cases.write_text(CASES + "\nGhi chú: a | b\n")

    def proof(self, run, name="a.yml", text="- giá: 350"):
        path = self.folder / "runs" / run / "evidence" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return f"runs/{run}/evidence/{name}"

    def record(self, run, *rows, flags=("--branch", "5b", "--env", "testing", "--build", "B1"), code=0, text=None):
        done = subprocess.run(["python3", "scripts/record-results.py", "--ticket", "QA-1", "--run", run, *flags], cwd=self.root,
                              input=text or "\n".join(json.dumps(r) for r in rows), text=True, capture_output=True)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        return done.stdout + done.stderr

    def quick(self, run, results, build="B1", branch="5b", env="testing", **extra):
        """Ghi nhanh nhiều case không cần file test case."""
        proof = self.proof(run)
        return self.record(run, *(dict(case_id=k, status=s, actual=f"thấy {k}", expected="x", evidence=proof, **extra)
                                  for k, s in results.items()), flags=("--branch", branch, "--env", env, "--build", build))

    def rows(self, run):
        with (self.folder / "runs" / run / "results.csv").open(encoding="utf-8") as f:
            return list(csv.DictReader(f))

    def report(self, *args, code=0):
        done = subprocess.run(["python3", "skills/generate-qa-signoff-report/scripts/build_report.py", "--ticket", "QA-1", *args],
                              cwd=self.root, text=True, capture_output=True)
        self.assertEqual(done.returncode, code, done.stderr)
        return (self.root / done.stdout.splitlines()[0]).read_text() if not code else done.stderr

    def scope(self, text):
        (self.folder / "scope.csv").write_text(text)
        return "work/QA-1/scope.csv"

    def retest(self, *args):
        return subprocess.check_output(["python3", self.root / "skills/retest-failed-cases/scripts/retest.py", *args],
                                       cwd=self.folder, text=True)


class Record(Results):
    def test_rejects_unproven_results_without_writing(self):
        (self.folder / "runs/R0/evidence").mkdir(parents=True)
        old, empty = self.proof("R0"), self.proof("R1", "empty.png", "")
        text = self.record(
            "R1", dict(case_id="TC_A_001", status="PASS", actual="OK", evidence="đã xem trên màn hình"),
            dict(case_id="TC_A_002", status="PASS", actual="Đủ 58 dòng", evidence=self.proof("R1")),
            dict(case_id="TC_A_003", status="FAIL", actual="Không có nút", evidence=[old, empty, "work/QA-1/HANDOFF.md"]),
            dict(case_id="TC_A_009", status="DONE", evidences="a"), dict(case_id="TC_A_003", status="BLOCKED", actual="lặp"),
            flags=("--branch", "5b", "--env", "testing", "--cases", self.cases), code=2)
        for part in ("TC_A_001: actual quá chung", "TC_A_001: không thấy file đã xem", "TC_A_002: expected có 3 ý, actual mới nêu 1",
                     "(3) khớp DB", f"TC_A_003: {old} thuộc run khác", f"file rỗng {empty}", "HANDOFF.md là tài liệu tự viết",
                     "TC_A_009: trạng thái DONE", "không nhận trường evidences", "TC_A_009: không có trong file --cases",
                     "TC_A_009: thiếu actual", "TC_A_003: lặp lại"):
            self.assertIn(part, text)
        self.assertFalse((self.folder / "runs/R1/results.csv").exists())
        self.assertIn("PASS cần ít nhất một file", self.record("R1", dict(
            case_id="X", status="PASS", expected="a", actual="thấy a", evidence="https://app.example/page"), code=2))
        self.assertIn("thiếu expected", self.record("R1", dict(case_id="X", status="PASS", actual="thấy a", evidence=self.proof("R1")), code=2))
        self.assertIn("dòng 1: JSON hỏng", self.record("R1", text='{"case_id": ', code=2))
        for names, status in ((["X", "Y"], "PASS"), ([], "BLOCKED")):  # PASS không được ghi gộp
            self.assertIn("dòng 1: case_id dạng danh sách chỉ dùng cho", self.record("R1", dict(
                case_id=names, status=status, expected="a", actual="thấy a", evidence=self.proof("R1")), code=2))
        self.assertIn("--branch và --env", self.record("R1", dict(case_id="X", status="BLOCKED", actual="chờ"), flags=(), code=2))
        blank = self.ticket("QA-2") / "02-test-cases.md"  # TC nằm trên Sheet nên file trong ticket còn là mẫu trống
        self.assertIn("còn là mẫu trống", self.record("R1", dict(case_id="X", status="BLOCKED", actual="chờ"), flags=(
            "--branch", "5b", "--env", "testing", "--cases", blank), code=2))

    def test_writes_shared_format_and_keeps_history(self):
        proof = self.proof("R1")
        text = self.record(
            "R1", dict(case_id="TC_A_001", status="bug", actual="Giá trống, báo a@b.com", evidence=f"work/QA-1/{proof}"),
            dict(case_id="TC_A_002", status="PASS", actual=["58 dòng, token=abc", "58 ID\na@b.com có 58"],
                 evidence=[proof, "https://ci.example/1"]),
            dict(case_id="TC_A_003", role="Head", status="BLOCKED", actual="Chưa có tài khoản"),
            flags=("--branch", "5b", "--env", "staging", "--build", "B1", "--cases", self.cases))
        first, second, third = self.rows("R1")
        self.assertEqual((first["status"], first["priority"], first["expected"], first["evidence"]), ("FAIL", "High", "Hiện giá", proof))
        self.assertNotIn("a@b.com", first["actual"])
        self.assertEqual((second["actual"], second["evidence"]),  # che thông tin nhưng không làm mất ý
                         ("58 dòng, token=<ẩn>; 58 ID<br><email> có 58", f"{proof}; https://ci.example/1"))
        self.assertEqual((third["role"], third["environment"], third["build"], third["expected"]), ("Head", "staging", "B1", "Có nút | Save"))
        self.assertIn("3 case · 1 PASS · 1 FAIL · 1 BLOCKED", text)

        # Lần sau không cần nhập lại nhánh, môi trường, build. Dòng cũ còn nguyên.
        text = self.record("R1", dict(case_id="TC_A_001", status="PASS", expected="Hiện giá", actual="Hiện 350", evidence=proof), flags=())
        self.assertIn("Đổi trạng thái: TC_A_001 FAIL → PASS", text)
        self.assertEqual([r["status"] for r in self.rows("R1") if r["case_id"] == "TC_A_001"], ["FAIL", "PASS"])
        self.assertEqual({r["branch"] + r["build"] for r in self.rows("R1")}, {"5bB1"})
        self.assertIn("Từng FAIL rồi PASS trên cùng build, kiểm lại trước khi chốt: TC_A_001.", self.report("--run", "R1"))
        again = dict(case_id="TC_A_003", role="Head", status="BLOCKED", actual="chờ")
        self.assertIn("build B1, khác B2", self.record("R1", again, flags=("--build", "B2"), code=2))
        self.assertIn("tương lai", self.record("R1", dict(again, executed_at="2099-01-01T00:00:00+07:00"), flags=(), code=2))
        self.assertIn("phải muộn hơn", self.record("R1", dict(again, executed_at="2020-01-01T00:00:00+07:00"), flags=(), code=2))
        self.assertIn("múi giờ", self.record("R1", dict(again, executed_at="2020-01-01T00:00:00"), flags=(), code=2))

    def test_keeps_outside_evidence_and_repairs_edited_file(self):
        shot = self.root.parent / "shot.png"
        for case in ("A", "B", "C"):
            shot.write_text("cũ" if case < "C" else "mới")
            self.record("R1", dict(case_id=case, status="FAIL", expected="x", actual="Nút không bấm được", evidence=str(shot)),
                        flags=("--branch", "5b", "--env", "testing", "--build", "B1") if case == "A" else ())
        shot.unlink()  # công cụ dọn thư mục tạm, bằng chứng đã nằm trong run
        self.assertEqual([r["evidence"] for r in self.rows("R1")],
                         [f"runs/R1/evidence/{n}" for n in ("shot.png", "shot.png", "2-shot.png")])
        file = self.folder / "runs/R1/results.csv"
        file.write_text(file.read_text().rstrip("\n"))  # sửa tay làm mất dấu xuống dòng cuối
        blocked = dict(case_id="D", status="BLOCKED", actual="chờ")
        self.assertIn("4 case · 3 FAIL · 1 BLOCKED", self.record("R1", blocked, flags=()))
        (self.folder / "runs/R9").mkdir()
        (self.folder / "runs/R9/results.csv").write_text(file.read_text())
        self.assertIn("run_id R1, khác R9", self.record("R9", blocked, flags=(), code=2))

    def test_view_is_generated_but_never_overwrites_people(self):
        view = self.folder / "04-results-ui.md"
        view.write_text(OLD_BLANK)  # ticket cũ chưa ai viết gì thì thay thẳng, không sinh bản -v2
        self.quick("R1", {"X": "FAIL", "Y": "PASS"})
        same = dict(actual="Trả 0 dòng, có chữ ## Ghi chú", expected="x", evidence=self.proof("R1"))
        self.record("R1", *(dict(same, case_id=k, status="FAIL") for k in "VW"),
                    dict(case_id=["Z1", "Z2"], status="BLOCKED", actual="Chờ tài khoản"), flags=())
        for part in ("| X | FAIL | x | thấy X | [1](runs/R1/evidence/a.yml) |", "| V | FAIL |", "| W | FAIL |",
                     "| 2 case: Z1, Z2 | BLOCKED | — | Chờ tài khoản |", "PASS: Y"):
            self.assertIn(part, view.read_text())
        view.write_text(view.read_text() + "\nMock chỉ trong trình duyệt.\n")
        self.quick("R2", {"X": "PASS"}, build="B2")
        text = view.read_text()
        self.assertTrue(text.endswith("\n\n## Ghi chú\n\nMock chỉ trong trình duyệt.\n"), text)
        self.assertEqual(text.count("| W | FAIL |"), 1)  # chữ "## Ghi chú" trong ô không bị hiểu là mục Ghi chú
        self.assertLess(text.index("## R2 · build B2"), text.index("## R1 · build B1"))
        self.quick("A1", {"X": "PASS"}, branch="5a")
        self.assertEqual(text, view.read_text())
        self.assertIn("## A1", (self.folder / "04-results-backend.md").read_text())
        view.write_text("Agent khác viết tay")
        self.assertIn("[04-results-ui-v2.md]", self.quick("R3", {"X": "PASS"}))
        self.assertEqual(view.read_text(), "Agent khác viết tay")

    def test_lite_ticket_uses_the_same_format(self):
        folder = self.ticket("QA-2", "--profile", "lite", "--branch", "5b")
        (folder / "shot.png").write_bytes(b"png")
        done = subprocess.run(["python3", "scripts/record-results.py", "--ticket", "qa-2", "--run", "R1", "--branch", "5b", "--env", "staging"],
                              input='{"case_id":"QA-2","status":"PASS","expected":"Hiện giá","actual":"Hiện 350","evidence":"shot.png"}',
                              cwd=self.root, text=True, capture_output=True)
        self.assertIn("5b · R1 · build chưa ghi · 1 case · 1 PASS · [04-results-ui.md](04-results-ui.md)", done.stdout)
        self.assertTrue((folder / "04-results-ui.md").is_file())


class Report(Results):
    def test_retest_five_of_hundred_is_not_a_full_pass(self):
        names = [f"TC_B_{n:03}" for n in range(1, 101)]
        self.quick("R1", {n: "FAIL" if i < 5 else "PASS" for i, n in enumerate(names)})
        self.assertIn("5 case: TC_B_001", self.retest("plan", "--base", "R1", "--run", "R2", "--branch", "5b", "--build", "B2"))
        self.assertIn("không nằm trong plan.json", self.record("R2", dict(
            case_id=names[50], status="PASS", expected="x", actual="thấy", evidence=self.proof("R2")), flags=("--env", "testing"), code=2))
        self.assertIn("Retest của R1: 5 hết lỗi", self.quick("R2", dict.fromkeys(names[:5], "PASS"), build="B2"))
        self.assertIn("Retest của R1: 5 hết lỗi", self.retest("compare", "--run", "R2"))
        (self.folder / "scope.csv").write_text("case_id\n" + "\n".join(names))
        scope = ("--run", "R1", "--run", "R2", "--scope", "work/QA-1/scope.csv", "--build")

        text = self.report(*scope, "B2")
        for part in ("| Tổng case trong scope | 100 |", "| PASS | 5 |", "| CHƯA KẾT LUẬN | 95 |", "cho 5/100 case trên build B2",
                     "| R2, retest của R1 | 5b | B2 | 5 case · 5 PASS. So với run gốc: 5 hết lỗi |",
                     "PASS ở build B1, chưa chạy lại trên B2"):
            self.assertIn(part, text)
        self.quick("R1", {names[0]: "FAIL"})  # chấm lại trên build cũ sau đó, build đích vẫn được ưu tiên
        text = self.report(*scope, "B2", "--reuse", "B1=chỉ sửa màn hình khác")
        self.assertIn("| PASS | 100 |", text)
        self.assertIn("Dùng lại 95 kết quả của build B1. Lý do: chỉ sửa màn hình khác.", text)
        self.assertIn("--reuse cần dạng", self.report(*scope, "B2", "--reuse", "B1", code=2))
        self.assertIn("Build không khớp", self.report(*scope, "B3", code=2))
        self.assertIn("nhiều build (B1, B2)", self.report("--run", "R1", "--run", "R2", code=2))

        with (self.folder / "04-results.csv").open() as f:  # truy từng kết luận về nguồn
            rows = {r["case_id"]: r for r in csv.DictReader(f)}
        self.assertEqual([(rows[n]["conclusion"], rows[n]["run_id"], rows[n]["build"], rows[n]["evidence"]) for n in (names[0], names[9])],
                         [("PASS", "R2", "B2", "runs/R2/evidence/a.yml"), ("CHƯA KẾT LUẬN", "R1", "B1", "runs/R1/evidence/a.yml")])

    def test_case_passes_only_when_every_branch_passes(self):
        self.quick("U1", dict.fromkeys("ABCD", "PASS"))
        self.quick("S1", {"A": "FAIL", "B": "PASS", "D": "BLOCKED"}, branch="5a")
        (self.folder / "scope.csv").write_text("case_id,branch\nA,5a 5b\nB,5a;5b\nC,5a 5b\nD,5a 5b\nE,5b\n")
        text = self.report("--run", "U1", "--run", "S1", "--scope", "work/QA-1/scope.csv")
        for part in ("| A | FAIL | x | 5a FAIL: thấy A · 5b PASS |", "| C | CHƯA KẾT LUẬN | x | 5a: chưa có kết quả · 5b PASS |",
                     "| D | BLOCKED |", "| E | THIẾU KẾT QUẢ |", "| PASS | 1 |", "| Tổng case trong scope | 5 |"):
            self.assertIn(part, text)

    def test_changed_expected_and_lost_evidence_reopen_a_pass(self):
        proof = self.proof("R1")
        flags = ("--branch", "5b", "--env", "testing", "--build", "B1", "--cases", self.cases)
        self.record("R1", dict(case_id="TC_A_001", status="PASS", actual="Hiện 350", evidence=proof),
                    dict(case_id="TC_A_003", status="PASS", actual="Có nút", evidence=self.proof("R1", "b.yml")), flags=flags)
        scope = ("--run", "R1", "--scope", "work/QA-1/02-test-cases.md")
        self.assertIn("| PASS | 2 |", self.report(*scope))  # bảng thứ hai và dòng ghi chú trong file không bị tính là case
        self.cases.write_text(self.cases.read_text().replace("Hiện giá", "Ẩn giá"))
        (self.folder / proof).with_name("b.yml").unlink()
        text = self.report(*scope)
        self.assertIn("| Tổng case trong scope | 3 |", text)
        self.assertIn("| TC_A_001 | CHƯA KẾT LUẬN | Hiện giá | PASS theo expected cũ, expected đã đổi |", text)
        self.assertIn("PASS thiếu bằng chứng, không thấy file runs/R1/evidence/b.yml", text)
        self.assertEqual(sorted(p.name for p in self.folder.glob("04-results*.md")),
                         ["04-results-backend.md", "04-results-ui.md", "04-results-v2.md", "04-results.md"])

    def test_other_environment_never_counts_for_the_target(self):
        self.quick("T1", {"A": "PASS", "B": "PASS"})
        self.assertIn("Môi trường không khớp: nguồn có testing, yêu cầu staging", self.report("--run", "T1", "--environment", "staging", code=2))
        self.quick("S1", {"A": "FAIL"}, env="staging")
        self.quick("T2", {"A": "PASS"})  # chạy sau cùng, trước đây được chọn làm kết quả của staging
        runs = ("--run", "T1", "--run", "S1", "--run", "T2")
        self.assertIn("Nhánh 5b có kết quả ở nhiều môi trường (staging, testing)", self.report(*runs, code=2))
        text = self.report(*runs, "--environment", "staging")
        for part in ("Môi trường: staging", "| A | FAIL | x | thấy A |", "| PASS | 0 |", "| FAIL | 1 |",
                     "| B | CHƯA KẾT LUẬN | x | PASS ở testing, chưa chạy trên staging |"):
            self.assertIn(part, text)
        self.quick("API", {"A": "PASS"}, branch="5a")  # mỗi nhánh một môi trường thì không mâu thuẫn, tiêu đề ghi rõ từng nhánh
        self.assertIn("Môi trường: 5a testing, 5b staging", self.report("--run", "API", "--run", "S1"))

    def test_missing_build_never_counts_for_the_target(self):
        self.quick("R1", {"A": "PASS", "B": "FAIL"}, build="")
        text = self.report("--run", "R1", "--build", "B2")
        for part in ("| PASS | 0 |", "| FAIL | 0 |", "| A | CHƯA KẾT LUẬN | x | PASS, nguồn không ghi build |",
                     "| B | CHƯA KẾT LUẬN | x | FAIL, nguồn không ghi build |", "cho 0/2 case trên build B2"):
            self.assertIn(part, text)
        text = self.report("--run", "R1")  # không hỏi về build nào thì vẫn đếm, kèm cảnh báo
        self.assertIn("| PASS | 1 |", text)
        self.assertIn("2 kết quả không ghi build", text)

    def test_retest_without_expected_is_not_a_fix(self):
        for number, (before, after, group) in enumerate((("", "", "cần đối soát"), ("x", "", "cần đối soát"),
                                                         ("", "x", "cần đối soát"), ("x", "x", "hết lỗi")), 1):
            base, again = f"B{number}", f"A{number}"
            row = dict(case_id="A", branch="5b", run_id=base, status="FAIL", expected=before)
            (self.folder / "goc.json").write_text(json.dumps([row]))
            planned = self.retest("plan", "goc.json", "--base", base, "--run", again, "--branch", "5b", "--build", "B2")
            self.assertEqual("1 case chưa có expected" in planned, not before)
            self.quick(again, {"A": "PASS"}, build="B2")
            file = self.folder / f"runs/{again}/results.csv"
            if not after:  # bộ test tự động nhập không kèm --cases thì cột expected trống
                file.write_text(file.read_text().replace(",PASS,x,", ",PASS,,"))
            text = self.retest("compare", "--run", again)
            self.assertIn(f"Retest của {base}: 1 {group} (A)", text)
            data = json.loads((self.folder / f"runs/{again}/comparison.json").read_text())
            self.assertEqual((list(data["outcomes"]), data["cases"][0]["comparable"]), ([group], group == "hết lỗi"))
            self.assertEqual("thiếu expected" in text, group != "hết lỗi")
            self.assertIn(f"So với run gốc: 1 {group}", self.report("--run", again))

    def test_branch_only_variants_still_make_one_case(self):
        self.quick("API", {"A": "FAIL", "B": "PASS", "C": "PASS"}, branch="5a")
        for browser, results in (("chromium", dict.fromkeys("ABC", "PASS")), ("firefox", {"A": "PASS", "B": "PASS", "C": "FAIL"})):
            self.record("UI", *(dict(case_id=k, variant=f"Project={browser}", status=s, actual="thấy", expected="x", evidence=self.proof("UI"))
                                for k, s in results.items()), flags=("--branch", "5b", "--env", "testing", "--build", "B1"))
        for scope in ("case_id,role,variant\nA,,\nB,,\nC,,\n", "case_id,branch\nA,5a 5b\nB,5a 5b\nC,5a 5b\n"):
            (self.folder / "scope.csv").write_text(scope)
            text = self.report("--run", "API", "--run", "UI", "--scope", "work/QA-1/scope.csv")
            for part in ("| Tổng case trong scope | 3 |", "| PASS | 1 |", "| FAIL | 2 |", "| A | FAIL | x | 5a FAIL: thấy A · 5b Project=chromium PASS",
                         "5b Project=firefox FAIL: thấy"):
                self.assertIn(part, text)
        self.record("UI2", dict(case_id="A", status="PASS", actual="thấy", expected="x", evidence=self.proof("UI2")),
                    flags=("--branch", "5b", "--env", "testing", "--build", "B1"))  # chạy tay, không ghi biến thể
        text = self.report("--run", "API", "--run", "UI", "--run", "UI2", "--scope", self.scope("case_id\nA\n"))
        self.assertIn("| PASS | 0 |", text)
        self.assertIn("| A | FAIL | x | 5a FAIL: thấy A · 5b PASS · 5b Project=chromium PASS", text)
        # Chỉ một nhánh thì mỗi biến thể vẫn đứng riêng, scope để trống biến thể được hiểu là mọi biến thể đã chạy.
        (self.folder / "scope.csv").write_text("case_id,role,variant\nA,,Project=chromium\nA,,\nC,,\nD,,\n")
        text = self.report("--run", "UI", "--scope", "work/QA-1/scope.csv")
        for part in ("| Tổng case trong scope | 5 |", "| PASS | 3 |", "| C (Project=firefox) | FAIL |", "| D | THIẾU KẾT QUẢ |"):
            self.assertIn(part, text)
        self.assertIn("Scope trùng", self.report("--run", "UI", "--scope", self.scope("case_id\nA\nA\n"), code=2))

    def test_retest_groups_and_router_read_the_shared_file(self):
        self.quick("R1", {"A": "FAIL", "B": "FAIL", "C": "FAIL", "D": "BLOCKED", "E": "PASS"})
        self.retest("plan", "--base", "R1", "--run", "R2", "--branch", "5b", "--build", "B2")
        proof = self.proof("R2")
        row = dict(actual="thấy", evidence=proof)
        self.record("R2", dict(row, case_id="A", status="FAIL", expected="x"), dict(row, case_id="B", status="PASS", expected="đã đổi"),
                    dict(row, case_id="D", status="PASS", expected="x"), flags=("--env", "testing"))
        self.assertIn("1 còn lỗi (A) · 1 đạt (D) · 1 chưa chạy (C) · 1 cần đối soát (B)", self.retest("compare", "--run", "R2"))
        self.record("R2", dict(row, case_id="C", status="PASS", expected="x"), flags=())
        self.assertIn("1 hết lỗi (C)", self.retest("compare", "--run", "R2"))  # ghi thêm rồi so lại được

        def route(*flags):
            return json.loads(self.run_script("route-task.py", "--ticket", "QA-1", *flags))
        report = route("--mode", "standalone", "--step", "7", "--run", "R1")
        self.assertEqual((len(report["selected_records"]), report["status"]), (5, "NEEDS_VERIFICATION"))
        self.assertEqual(set(report["selected_records"][0]), {"case_id", "role", "variant", "run_id", "status", "priority", "build"})
        again = route("--mode", "retest", "--step", "5a", "--run", "R1", "--build", "B2", "--environment", "testing")
        self.assertEqual([r["case_id"] for r in again["selected_records"]], ["A", "B", "C", "D"])
        self.assertIn("Run R1 thuộc nhánh 5b, không retest ở bước 5a", again["missing"])
        (self.folder / "runs/R3").mkdir()
        (self.folder / "runs/R3/results.csv").write_text("case_id,run_id\nA,R3\n")
        broken = route("--mode", "standalone", "--step", "7", "--run", "R3")
        self.assertRegex(" ".join(broken["missing"]), r"^work/QA-1/runs/R3/results\.csv: cần cột role, .*status")


if __name__ == "__main__":
    unittest.main()
