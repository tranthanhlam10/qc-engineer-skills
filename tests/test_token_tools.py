"""Kiểm session-usage.py, brief.py và import-results.py trên dữ liệu giả."""
import csv
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SECRET = "noi-dung-chat-rieng-tu"


class Sandbox(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "repo"
        self.home = self.root.parent / "home"
        self.home.mkdir()
        for name in ("templates", "config", "scripts", "rules", "skills"):
            shutil.copytree(ROOT / name, self.root / name)

    def run_script(self, name, *args, code=0):
        done = subprocess.run(["python3", f"scripts/{name}", *map(str, args)], cwd=self.root, text=True,
                              capture_output=True, env={**os.environ, "HOME": str(self.home)})
        self.assertEqual(done.returncode, code, done.stderr)
        return done.stdout + done.stderr

    def ticket(self, name, *flags):
        subprocess.check_output(["bash", "scripts/new-ticket.sh", name, *flags], cwd=self.root)
        return self.root / "work" / name


class SessionUsage(Sandbox):
    def setUp(self):
        super().setUp()
        for name in ("QA-1", "QA-2"):
            (self.root / "work" / name).mkdir(parents=True)
        self.start = datetime.now(timezone.utc) - timedelta(hours=5)

    def at(self, minutes):
        return (self.start + timedelta(minutes=minutes)).isoformat().replace("+00:00", "Z")

    def log(self, path, *lines, tail=""):
        file = self.home / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("\n".join(json.dumps(x) for x in lines) + "\n" + tail)

    def sessions(self, *args):
        return {s["agent"]: s for s in json.loads(self.run_script("session-usage.py", "--json", *args))}

    def test_counts_each_call_once_per_agent_format(self):
        usage = dict(input_tokens=10, cache_creation_input_tokens=20, cache_read_input_tokens=30, output_tokens=5)
        line = dict(timestamp=self.at(0), requestId="r1", message=dict(model="claude-sonnet-5-5", usage=usage,
                                                                      content=f"work/QA-1 {SECRET}"))
        self.log(".claude/projects/p/s1.jsonl", line, line, tail='{"dang ghi do')

        def codex(minute, total):
            return dict(timestamp=self.at(minute), type="event_msg", payload=dict(type="token_count", info=dict(
                last_token_usage=dict(input_tokens=100, cached_input_tokens=90, output_tokens=7),
                total_token_usage=dict(total_tokens=total))))
        self.log(".codex/sessions/2026/12/rollout-2026-12-24T10-00-00-abc.jsonl",
                 dict(timestamp=self.at(0), type="turn_context", payload=dict(model="gpt-6.3-astra", effort="low")),
                 dict(timestamp=self.at(0), type="note", payload=dict(text="work/QA-1")),
                 codex(1, 107), codex(2, 107), codex(3, 214))

        step = dict(step_index=1, created_at=self.at(0), model="gemini-4-neon-low", input_tokens=40,
                    cache_read_tokens=60, output_tokens=0, content="work/QA-1")
        logs = ".gemini/antigravity/brain/c1/.system_generated/logs/"
        self.log(logs + "transcript.jsonl", step)
        self.log(logs + "transcript_full.jsonl", step)

        found = self.sessions()
        self.assertEqual({a: (s["calls"], s["input_tokens"], s["cache_tokens"], s["output_tokens"])
                          for a, s in found.items()},
                         dict(claude_code=(1, 60, 30, 5), codex=(2, 200, 180, 14), antigravity=(1, 100, 60, 0)))
        self.assertEqual(found["codex"]["models"], {"gpt-6.3-astra/low": 214})
        self.assertEqual({s["ticket"] for s in found.values()}, {"QA-1"})
        for text in (self.run_script("session-usage.py"), self.run_script("session-usage.py", "--json")):
            self.assertNotIn(SECRET, text)
        self.assertIn("Model ngoài bảng phân công chiếm 0% token.", self.run_script("session-usage.py"))

    def test_idle_time_reloads_mixed_tickets_and_window(self):
        def call(minute, model, ticket, fresh=150_000):
            return dict(timestamp=self.at(minute), requestId=str(minute),
                        message=dict(model=model, usage=dict(input_tokens=fresh, output_tokens=1), content=ticket))
        self.log(".claude/projects/p/s1.jsonl", call(-60 * 24 * 30, "a", "QA-2"), call(0, "a", "QA-1"),
                 call(2, "b", "QA-2"), call(60, "b", "QA-1"), call(61, "b", "QA-2"))
        s = self.sessions()["claude_code"]
        self.assertEqual((s["calls"], s["active_minutes"], s["ticket"]), (4, 3, None))
        self.assertIn("gộp 2 ticket", s["warnings"])
        self.assertIn("đọc lại cả phiên 3 lần (đổi model 1, nghỉ lâu 1, khác 1)", s["warnings"])
        self.assertEqual(self.sessions("--days", "60")["claude_code"]["calls"], 5)

    def test_unrelated_sessions_need_all_flag(self):
        self.log(".claude/projects/p/s1.jsonl", dict(timestamp=self.at(0), requestId="1", message=dict(
            model="a", usage=dict(input_tokens=1, output_tokens=1), content="viec khac, QA-10")))
        self.assertEqual(self.sessions(), {})
        self.assertIn("claude_code", self.sessions("--all"))


class Brief(Sandbox):
    def test_picks_latest_entry_of_step_and_skips_templates(self):
        folder = self.ticket("QA-1")
        (folder / "04-results-ui.md").write_text("Kết quả thật")
        hand = folder / "HANDOFF.md"
        hand.write_text(hand.read_text().replace("Bước 1 · Antigravity", "Bước 5b · Antigravity") + (
            "\n### 2026-12-22 09:00 · Codex · Bước 5b · Xong\n\nMới nhất, xem [UI](04-results-ui.md)\n"
            "\n### 2026-12-21 08:00 · Codex · Bước 5b · Xong\n\nCũ hơn\n"
            "\n### 2026-12-23 08:00 · Codex · Bước 7 · Xong\n\nBước khác\n"))
        before = hand.read_bytes()
        text = self.run_script("brief.py", "qa-1")
        self.assertIn("Làm tiếp bước 5b của QA-1", text)
        self.assertIn("Mới nhất, xem [UI](work/QA-1/04-results-ui.md)", text)
        self.assertNotIn("Cũ hơn", text)
        self.assertNotIn("Bước khác", text)
        ready, skipped = text.split("Bỏ qua:")
        self.assertIn("work/QA-1/04-results-ui.md (1 KB)", ready)
        self.assertIn("work/QA-1/02-test-cases.md (còn là mẫu trống)", skipped)
        self.assertIn("Bước khác", self.run_script("brief.py", "QA-1", "--step", "7"))
        self.assertIn("Nên dùng: Antigravity Neon Medium", text)
        pasted = subprocess.check_output(["python3", "scripts/brief.py", "QA-1"], cwd=self.root, text=True, stderr=subprocess.DEVNULL)
        self.assertTrue(pasted.startswith("Làm tiếp bước 5b"))
        self.assertIn("route-task.py --ticket QA-1 --step 5b", pasted)
        self.assertIn("orca agent models --json", pasted)
        self.assertEqual(before, hand.read_bytes())

    def test_asks_for_step_when_unclear(self):
        folder = self.ticket("QA-1")
        hand = folder / "HANDOFF.md"
        rows = "| 5a | WAIT | P1 | Codex | Dev | | | Chờ build |\n| 5b | READY | P1 | Antigravity | | | | Chạy UI |\n"
        hand.write_text(hand.read_text().replace("Bước 1 · Antigravity", "Antigravity").replace(
            "\nMỗi nhánh một dòng", rows + "\nMỗi nhánh một dòng"))
        self.assertIn("5a (WAIT), 5b (READY)", self.run_script("brief.py", "QA-1", code=2))
        self.assertIn("chờ Dev", self.run_script("brief.py", "QA-1", "--step", "5a"))
        self.run_script("brief.py", "QA-9", code=2)


class ImportResults(Sandbox):
    def setUp(self):
        super().setUp()
        self.folder = self.ticket("QA-1")
        self.source = self.root.parent / "allure-results"
        self.source.mkdir()

    def allure(self, name, status, message="", steps=("1. Check (db:verify)",), stop=2000, history=None, **extra):
        data = dict(name=name, status=status, historyId=history or name, start=1000, stop=stop,
                    statusDetails=dict(message=message), steps=[dict(name=s) for s in steps], **extra)
        (self.source / f"{len(list(self.source.iterdir()))}-result.json").write_text(json.dumps(data))

    def load(self, run="R1", *args, source=None):
        text = self.run_script("import-results.py", "--ticket", "QA-1", "--run", run, "--branch", "5a", "--env", "testing",
                               "--input", source or self.source, *args)
        with (self.folder / "runs" / run / "results.csv").open(encoding="utf-8") as f:
            return text, {(r["case_id"], r["variant"]): r for r in csv.DictReader(f)}

    def retest(self, *args):
        return subprocess.check_output(["python3", self.root / "skills/retest-failed-cases/scripts/retest.py", *args],
                                       cwd=self.folder, text=True)

    def test_allure_status_cause_and_report(self):
        self.allure("[TC-A-001] ok", "passed")
        self.allure("[TC-A-002] khong kiem gi", "passed", steps=("1. Open page",))
        self.allure("[TC-A-003] sai so", "failed", "expect(received).toBe(expected) HTTP 502")
        self.allure("[TC-A-004] ha tang", "broken", f"Boot {'x' * 400} WRONGPASS token=abc123 a@b.com")
        self.allure("[TC-A-005] cu", "failed", "AssertionError", history="h5")
        self.allure("[TC-A-005] chay lai", "passed", stop=3000, history="h5")
        self.allure("Khong co ma", "passed")
        text, found = self.load()
        status = {case: (r["status"], r["cause"]) for (case, _), r in found.items()}
        self.assertEqual(status, {"TC-A-001": ("PASS", ""), "TC-A-002": ("REVIEW", "no_assertion"),
                                  "TC-A-003": ("FAIL", "product"), "TC-A-004": ("REVIEW", "environment"),
                                  "TC-A-005": ("PASS", "")})
        message = found["TC-A-004", ""]["actual"]
        self.assertIn("WRONGPASS", message)
        self.assertNotIn("abc123", message + text)
        self.assertNotIn("a@b.com", message + text)
        self.assertIn("1 kết quả không có mã case", text)
        self.assertIn("đã có", self.run_script("import-results.py", "--ticket", "QA-1", "--run", "R1", "--branch", "5a",
                                               "--env", "testing", "--input", self.source, code=2))
        subprocess.check_output(["python3", "skills/generate-qa-signoff-report/scripts/build_report.py", "--ticket", "QA-1",
                                 "--results", "work/QA-1/runs/R1/results.csv", "--run", "R1", "--output", "out.md"], cwd=self.root)
        report = (self.root / "out.md").read_text()
        self.assertIn("| PASS | 2 |", report)
        self.assertIn("| CHƯA KẾT LUẬN | 2 |", report)

    def test_keeps_variants_and_copies_evidence(self):
        (self.source / "shot.png").write_bytes(b"png")
        (self.source / "trace.zip").write_bytes(b"zip")
        files = [dict(source="shot.png", type="image/png"), dict(source="trace.zip", type="application/zip")]
        for browser, status in (("chromium", "passed"), ("firefox", "failed")):
            self.allure("TC_B_001 login", status, "AssertionError", history=browser, attachments=files,
                        parameters=[dict(name="Project", value=browser)])
        self.allure("TC_B_002 mot trinh duyet", "passed", parameters=[dict(name="Project", value="chromium")])
        _, found = self.load("R1", "--build", "B2")
        self.assertEqual(set(found), {("TC_B_001", "Project=chromium"), ("TC_B_001", "Project=firefox"), ("TC_B_002", "Project=chromium")})
        evidence = found["TC_B_001", "Project=firefox"]["evidence"]
        self.assertIn("runs/R1/evidence/TC_B_001-shot.png", evidence)
        self.assertIn("trace.zip", evidence)  # file nặng thì chỉ ghi đường dẫn gốc
        self.assertEqual(sorted(p.name for p in (self.folder / "runs/R1/evidence").iterdir()), ["TC_B_001-shot.png", "raw"])
        shutil.rmtree(self.source)  # lượt chạy sau dọn nguồn, PASS vẫn còn bằng chứng
        self.assertRegex(found["TC_B_001", "Project=chromium"]["evidence"], r"^runs/R1/evidence/raw/\d-result\.json$")
        subprocess.check_output(["python3", "skills/generate-qa-signoff-report/scripts/build_report.py", "--ticket", "QA-1",
                                 "--run", "R1"], cwd=self.root)
        self.assertIn("| PASS | 2 |", (self.folder / "04-results.md").read_text())

    def test_feeds_retest_without_retyping(self):
        def retest(*args):
            return subprocess.check_output(["python3", self.root / "skills/retest-failed-cases/scripts/retest.py", *args],
                                           cwd=self.folder, text=True)
        def run_all(shop_b):
            for shop, status in (("A", "passed"), ("B", shop_b)):
                if shop == "B" or shop_b == "failed":  # lượt sau chỉ chạy lại biến thể lỗi
                    self.allure("TC_E_001 gia", status, "AssertionError" if status == "failed" else "",
                                history=shop, parameters=[dict(name="shop", value=shop)])
        run_all("failed")
        self.load("R1", "--build", "B1")
        retest("plan", "runs/R1/results.csv", "--base", "R1", "--run", "R2", "--branch", "5a", "--build", "B2")
        shutil.rmtree(self.source)
        self.source.mkdir()
        run_all("passed")
        self.assertIn("build B2, khác B9", self.run_script(
            "import-results.py", "--ticket", "QA-1", "--run", "R2", "--branch", "5a", "--env", "testing", "--build", "B9",
            "--input", self.source, code=2))
        self.allure("TC_E_002 ngoai ke hoach", "passed")
        text, found = self.load("R2")  # build lấy từ kế hoạch retest
        self.assertIn("1 kết quả ngoài plan.json của lượt retest, không đưa vào CSV: TC_E_002", text)
        self.assertEqual([r["build"] for r in found.values()], ["B2"])
        retest("compare", "runs/R2/results.csv", "--run", "R2")
        cases = json.loads((self.folder / "runs/R2/comparison.json").read_text())["cases"]
        self.assertEqual([(c["key"], c["before"], c["after"]) for c in cases], [(["TC_E_001", "", "shop=B"], "FAIL", "PASS")])

    def test_variant_key_does_not_depend_on_what_else_ran(self):
        def run(browser, status, *extra):
            shutil.rmtree(self.source)
            self.source.mkdir()
            self.allure("TC_G_001 gia", status, "AssertionError" if status == "failed" else "", history=browser, parameters=[
                dict(name="Project", value=browser), dict(name="Retry", value="1", excluded=True), *extra])
        cases = self.folder / "cases.csv"
        cases.write_text("case_id,expected\nTC_G_001,Hiện giá\n")
        run("firefox", "failed")
        _, found = self.load("R1", "--build", "B1", "--cases", cases)
        self.assertEqual(set(found), {("TC_G_001", "Project=firefox")})  # chạy một trình duyệt vẫn giữ tên, bỏ tham số Allure đánh dấu là động
        view = (self.folder / "04-results-backend.md").read_text()  # biến thể chung của cả run chỉ ghi một lần
        self.assertIn("## R1 · build B1 · testing · Project=firefox · ", view)
        self.assertIn("| TC_G_001 | FAIL |", view)
        self.retest("plan", "--base", "R1", "--run", "R2", "--branch", "5a", "--build", "B2")

        run("chromium", "passed")
        text = self.run_script("import-results.py", "--ticket", "QA-1", "--run", "R2", "--branch", "5a", "--env", "testing",
                               "--cases", cases, "--input", self.source, code=2)
        self.assertIn("TC_G_001 (Project=chromium), run gốc là TC_G_001 (Project=firefox)", text)
        self.assertFalse((self.folder / "runs/R2/results.csv").exists())

        run("firefox", "passed", dict(name="luc chay", value="1766567890"))
        rules = self.root / "config/failure-rules.yaml"
        rules.write_text(json.dumps(dict(json.loads(rules.read_text()), ignore_parameters=["luc chay"])))
        self.load("R2", "--cases", cases)
        self.assertIn("Retest của R1: 1 hết lỗi (TC_G_001 (Project=firefox))", self.retest("compare", "--run", "R2"))

    def test_variant_can_be_named_when_base_or_source_has_none(self):
        (self.folder / "goc.json").write_text(json.dumps([dict(
            case_id="TC_H_001", branch="5a", run_id="R1", status="FAIL", expected="Hiện giá")]))  # run gốc từ Sheet
        self.retest("plan", "goc.json", "--base", "R1", "--run", "R2", "--branch", "5a", "--build", "B2")
        self.allure("TC_H_001 gia", "passed", parameters=[dict(name="Project", value="chromium")])
        text = self.run_script("import-results.py", "--ticket", "QA-1", "--run", "R2", "--branch", "5a", "--env", "testing",
                               "--input", self.source, code=2)
        self.assertIn("run gốc không ghi biến thể", text)
        self.assertIn("--variant", text)
        _, found = self.load("R2", "--variant", "")
        self.assertEqual(set(found), {("TC_H_001", "")})
        xml = self.root.parent / "junit.xml"
        xml.write_text('<testsuite><testcase name="TC-H-002"><failure message="AssertionError"/></testcase></testsuite>')
        self.assertEqual(set(self.load("R3", "--variant", "browser=firefox", source=xml)[1]), {("TC-H-002", "browser=firefox")})

    def test_two_tests_sharing_a_case_id_are_never_swapped(self):
        def run(**results):
            shutil.rmtree(self.source)
            self.source.mkdir()
            for name, status in results.items():  # thứ tự file Allure là ngẫu nhiên, ở đây đảo lại giữa hai run
                self.allure(f"TC_I_001 {name}", status, "AssertionError" if status == "failed" else "")
        run(sua="failed", tao="passed")
        _, found = self.load("R1", "--build", "B1")
        self.assertEqual({v: r["status"] for (_, v), r in found.items()}, {"#1": "FAIL", "#2": "PASS"})
        self.retest("plan", "--base", "R1", "--run", "R2", "--branch", "5a", "--build", "B2")
        run(tao="passed")  # chỉ chạy lại test vốn đã đạt, không được tính là hết lỗi
        self.assertIn("nằm trong plan.json", self.run_script(
            "import-results.py", "--ticket", "QA-1", "--run", "R2", "--branch", "5a", "--env", "testing", "--input", self.source, code=2))
        run(tao="passed", sua="failed")
        _, found = self.load("R2")
        self.assertEqual({v: r["status"] for (_, v), r in found.items()}, {"#1": "FAIL"})

    def test_junit_assertion_count_and_playwright_project(self):
        cases = self.folder / "cases.csv"
        cases.write_text('case_id,expected\nTC-K-001,Hiện giá\nTC-K-002,"Hiện giá; đúng đơn vị"\nTC-K-003,"Hiện giá; đúng đơn vị"\nTC-K-004,Hiện giá\n')
        xml = self.root.parent / "junit.xml"
        xml.write_text('<testsuite><testcase name="TC-K-001" assertions="0"/><testcase name="TC-K-002" assertions="1"/>'
                       '<testcase name="TC-K-003" assertions="2"/><testcase name="TC-K-004"/></testsuite>')
        text, found = self.load("J1", "--cases", cases, "--build", "B1", source=xml)
        self.assertEqual([(r["status"], r["cause"], r["assertions"]) for r in found.values()],
                         [("REVIEW", "no_assertion", "0"), ("REVIEW", "few_assertions", "1"), ("PASS", "", "2"),
                          ("REVIEW", "unknown_assertions", "")])
        self.assertIn("nhập vào một run khác kèm --reviewed", text)
        _, found = self.load("J2", "--cases", cases, "--reviewed", source=xml)
        self.assertEqual({r["status"] for r in found.values()}, {"PASS"})
        # Playwright ghi tên project vào hostname và có id ở thẻ gốc. Công cụ khác ghi tên máy, không phải biến thể.
        for run, root in (("J3", '<testsuites id="" name="">'), ("J4", "<testsuites>")):
            xml.write_text(root + "".join(f'<testsuite hostname="{h}"><testcase name="TC-K-00{n}"/></testsuite>'
                                          for n, h in ((1, "chromium"), (1, "firefox"), (2, "firefox"))) + "</testsuites>")
            _, found = self.load(run, "--reviewed", source=xml)
            self.assertEqual(list(found), [("TC-K-001", "Project=chromium"), ("TC-K-001", "Project=firefox"), ("TC-K-002", "Project=firefox")]
                             if run == "J3" else [("TC-K-001", "#1"), ("TC-K-001", "#2"), ("TC-K-002", "")])

    def test_junit_and_unknown_format(self):
        xml = self.root.parent / "junit.xml"
        xml.write_text('<testsuites><testsuite><testcase classname="TC-C-001" name="GET /a" time="1,200.5"/>'
                       '<testcase name="TC-C-002"><failure message="AssertionError: 1 != 2"/></testcase>'
                       '<testcase name="TC-C-003"><error>Timeout 5000ms exceeded</error></testcase>'
                       '<testcase name="TC-C-004"><skipped/></testcase></testsuite></testsuites>')
        _, found = self.load("J1", source=xml)
        self.assertEqual([(r["status"], r["cause"]) for r in found.values()],
                         [("REVIEW", "unknown_assertions"), ("FAIL", "product"), ("REVIEW", "test"), ("NOT RUN", "")])
        self.assertEqual(found["TC-C-001", ""]["assertions"], "")
        self.assertIn("định dạng", self.run_script("import-results.py", "--ticket", "QA-1", "--run", "X", "--branch", "5a",
                                                    "--env", "testing", "--input", self.root / "rules", code=2))

    def test_pass_with_fewer_assertions_than_expected(self):
        cases = self.folder / "cases.csv"
        cases.write_text('TEST CASE ID,TEST NAME,EXPECTED RESULT\nTC-F-001,[High] mot y,Hiện giá\n'
                         'TC-F-002,[Low] ba y,"Đủ 58 dòng\nKhông trùng ID; khớp DB"\nTC-F-003,chua chay,Hiện giá\n')
        for number in (1, 2):
            self.allure(f"[TC-F-00{number}] a", "passed")
        text, found = self.load("R1", "--cases", cases)
        self.assertEqual([(r["status"], r["cause"], r["priority"]) for r in found.values()],
                         [("PASS", "", "High"), ("REVIEW", "few_assertions", "Low")])
        self.assertEqual(found["TC-F-002", ""]["expected"], "Đủ 58 dòng<br>Không trùng ID; khớp DB")
        self.assertIn("1/3 case trong file test case, gồm TC-F-003", text)
        _, found = self.load("R2", "--cases", cases, "--reviewed")
        self.assertEqual({r["status"] for r in found.values()}, {"PASS"})

    def test_junit_from_playwright_and_vitest(self):
        # Rút gọn từ file do Playwright 1.63 và Vitest 2 xuất ra, chi tiết lỗi nằm ở phần thân.
        for name in ("a", "b"):
            (self.root.parent / name).mkdir()
            (self.root.parent / name / "test-failed-1.png").write_bytes(name.encode())
        case = """<testcase name="TC-D-001 so tien"><system-out><![CDATA[
[[ATTACHMENT|{0}/test-failed-1.png]]
]]></system-out><failure message="expect(locator).toHaveText(expected) failed" type="expect.toHaveText"><![CDATA[  a.spec.ts:4:1 › TC-D-001
    Error: expect(locator).toHaveText(expected) failed
    Expected: "5"
    Received: "6"
]]></failure></testcase>"""
        xml = self.root.parent / "real.xml"
        xml.write_text(f"""<testsuites><testsuite timestamp="2026-12-24T04:00:30.630Z">{case.format("a")}{case.format("b")}</testsuite>
<testsuite timestamp="2026-12-24T04:00:30"><testcase name="TC-D-002"><failure message="expected 1 to be 2" type="AssertionError">
AssertionError: expected 1 to be 2
</failure></testcase><testcase name="TC-D-003"><failure message="fetch failed" type="TypeError">
TypeError: fetch failed
Caused by: Error: connect ECONNREFUSED 127.0.0.1:80
</failure></testcase></testsuite></testsuites>""")
        os.utime(xml, (1798000000, 1798000000))  # nguồn không ghi múi giờ thì lấy lúc ghi xong file
        _, found = self.load("J2", source=xml)
        self.assertEqual({k: (r["status"], r["cause"], r["executed_at"]) for k, r in found.items()}, {
            ("TC-D-001", "#1"): ("FAIL", "product", "2026-12-24T11:00:30+07:00"),
            ("TC-D-001", "#2"): ("FAIL", "product", "2026-12-24T11:00:30+07:00"),
            ("TC-D-002", ""): ("FAIL", "product", "2026-12-23T11:26:40+07:00"),
            ("TC-D-003", ""): ("REVIEW", "environment", "2026-12-23T11:26:40+07:00")})
        self.assertIn('Expected: "5" Received: "6"', found["TC-D-001", "#1"]["actual"])
        kept = [(self.folder / found["TC-D-001", v]["evidence"]).read_bytes() for v in ("#1", "#2")]
        self.assertEqual(kept, [b"a", b"b"])


if __name__ == "__main__":
    unittest.main()
