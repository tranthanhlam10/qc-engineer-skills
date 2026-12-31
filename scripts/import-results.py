#!/usr/bin/env python3
"""Nhập kết quả test tự động vào mẫu chung work/<TICKET>/runs/<RUN>/results.csv và in phần cần xem.

Đọc thư mục allure-results hoặc file JUnit XML. Ảnh, log và file kết quả gốc được chép vào runs/<RUN>/evidence/ để còn
mở được khi lượt chạy sau ghi đè nguồn. Kết quả agent tự chạy thì dùng record-results.py.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime
import json
import mimetypes
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from qc_results import (CAUSES, ROOT, VIEWS, VN, append, clean, find_case, finish, identity, keep, label, one_line, points,
                        read_cases, read_plan, run_folder, settle, short, tally)

CASE_ID = r"TC[-_](?:[A-Z0-9]+[-_])*\d+"
# Bước kiểm tra trong Allure, ví dụ "(db:verify)" hoặc 'Expect "toBeVisible"'.
ASSERTION = re.compile(r"\((?:\w+:)?(?:verify|assert|expect)[\w-]*\)|^(?:\d+\.\s*)?(?:expect|verify|assert)", re.I)
KEEP_TYPES = ("image/", "text/", "application/json")  # trace và video nặng nên giữ ở nguồn


def walk(steps):
    for step in steps or []:
        yield step
        yield from walk(step.get("steps"))


def read_allure(path):
    latest = {}
    for file in sorted(path.glob("*-result.json")):
        data = json.loads(file.read_text(encoding="utf-8"))
        key = data.get("historyId") or data.get("uuid")
        if key not in latest or (data.get("stop") or 0) >= (latest[key].get("stop") or 0):
            latest[key] = dict(data, raw=file)  # case chạy lại, giữ lượt mới nhất
    # Tên file là ngẫu nhiên nên xếp theo tên test, để các test cùng mã case giữ số thứ tự giữa các lượt.
    for data in sorted(latest.values(), key=lambda d: (d.get("name") or "", str(d.get("historyId") or ""))):
        steps = list(walk(data.get("steps")))
        files = [a for part in (data, *steps) for a in part.get("attachments") or []]
        start, stop = data.get("start"), data.get("stop")
        yield dict(
            name=data.get("name") or "",
            status={"passed": "PASS", "failed": "FAIL", "broken": "FAIL", "skipped": "NOT RUN"}.get(data.get("status"), "REVIEW"),
            message=(data.get("statusDetails") or {}).get("message") or "",
            variant=[(p.get("name"), str(p.get("value"))) for p in data.get("parameters") or []
                     if not p.get("excluded")],  # Allure đánh dấu tham số động, ví dụ Retry
            assertions=sum(bool(ASSERTION.search(s.get("name") or "")) for s in steps),
            seconds=(stop - start) / 1000 if start and stop else None,
            executed_at=vn_time(datetime.fromtimestamp(stop / 1000, VN).isoformat() if stop else "", data["raw"]),
            raw=data["raw"], files=[(path / a["source"], a.get("type") or "") for a in files if a.get("source")])


def problem_text(problem):
    """Thuộc tính message thường chỉ có dòng đầu. Loại lỗi, Expected và nguyên nhân gốc nằm ở phần thân."""
    head, body = problem.get("message") or "", problem.text or ""
    at = body.find(head.split("\n")[0])
    if not body.strip() or at < 0:
        return f"{head}\n{body}".strip()
    return body[body.rfind("\n", 0, at) + 1:].strip()


def vn_time(value, path):
    """Giờ Việt Nam. Nguồn không ghi múi giờ thì lấy lúc công cụ ghi xong file kết quả."""
    try:
        moment = datetime.fromisoformat((value or "").replace("Z", "+00:00"))
    except ValueError:
        moment = None
    if moment is None or moment.tzinfo is None:
        moment = datetime.fromtimestamp(path.stat().st_mtime, VN)
    return moment.astimezone(VN).isoformat(timespec="seconds")


def read_junit(path):
    root = ET.parse(path).getroot()
    # Chỉ Playwright có id ở thẻ gốc và ghi tên project vào hostname. Công cụ khác ghi tên máy.
    playwright = root.tag == "testsuites" and "id" in root.attrib
    for suite in root.iter("testsuite"):
        variant = [("Project", suite.get("hostname"))] if playwright and suite.get("hostname") else []
        for case in suite.findall("testcase"):
            # Playwright ghi file đính kèm theo đường dẫn tính từ file XML.
            attached = re.findall(r"\[\[ATTACHMENT\|(.+?)\]\]", case.findtext("system-out") or "")
            problem = next((e for e in case if e.tag in ("failure", "error")), None)
            skipped = case.find("skipped") is not None
            seconds, assertions = case.get("time"), case.get("assertions") or ""
            yield dict(
                name=" ".join(v for v in (case.get("classname"), case.get("name")) if v),
                status="FAIL" if problem is not None else "NOT RUN" if skipped else "PASS",
                message="" if problem is None else problem_text(problem),
                variant=variant, assertions=int(assertions) if assertions.isdecimal() else None, seconds=float(seconds.replace(",", "")) if seconds else None,
                executed_at=vn_time(suite.get("timestamp"), path), raw=path,
                files=[(path.parent / name, mimetypes.guess_type(name)[0] or "") for name in attached])


# JUnit XML đã thử với đầu ra thật của Playwright 1.63 và Vitest 2. Công cụ khác xuất JUnit thì nhập thử một lượt trước.
# Định dạng khác: thêm một hàm đọc trả về các khóa như trên và một dòng ở đây.
READERS = {"allure": (lambda p: p.is_dir() and any(p.glob("*-result.json")), read_allure),
           "junit": (lambda p: p.is_file() and p.suffix == ".xml", read_junit)}


def classify(message, rules):
    """Trả về nguyên nhân và thông báo rút gọn, luôn giữ đoạn đã khớp luật."""
    for rule in rules:
        match = re.search(rule["pattern"], message, re.M)
        if match:
            if match.end() > 120:
                message = f"{message[:80]} … {message[max(80, match.start() - 20):match.end() + 60]}"
            return rule["cause"], message
    return "unknown", message


def convert(records, a, config, folder, cases, plan):
    """Biến thể lấy từ tham số của chính test, không phụ thuộc lượt này chạy bao nhiêu test, để retest so đúng cặp."""
    found = []
    for r in records:
        match = re.search(a.case_pattern, r["name"])
        params = [f"{k}={v}" for k, v in r["variant"] if match and v != match[0] and k not in config.get("ignore_parameters", ())]
        found.append((match, ", ".join(params) if a.variant is None else a.variant, r))
    repeated = Counter((m[0], variant) for m, variant, _ in found if m)
    planned = {identity(c) for c in plan["cases"]} if plan else set()
    design = {identity(c): c for c in cases or []}
    result, nameless, outside, seen = [], [], [], Counter()
    for match, variant, r in found:
        if not match:
            nameless.append(r["name"])
            continue
        case, status, message, cause = match[0], r["status"], clean(r["message"]), ""
        known = find_case(design, (case, a.role, variant)) or {}
        if status == "FAIL":
            cause, message = classify(message, config["rules"])
            status = "FAIL" if cause == "product" else "REVIEW"
        elif status == "PASS" and not a.reviewed:
            if r["assertions"] is None:
                status, cause = "REVIEW", "unknown_assertions"
            elif r["assertions"] < max(1, len(points(known.get("expected")))):
                status, cause = "REVIEW", "few_assertions" if r["assertions"] else "no_assertion"
        if repeated[case, variant] > 1:  # nhiều test cùng mã. Đánh số từ #1 để một test chạy lẻ không bị nhận nhầm
            seen[case, variant] += 1
            variant = f"{variant} #{seen[case, variant]}".strip()
        if plan and (case, a.role, variant) not in planned:
            base = [k for k in sorted(planned) if k[0] == case]
            why = "" if not base else (", run gốc là " + ", ".join(map(label, base)) if any(k[2] or k[1] for k in base)
                                       else ", run gốc không ghi biến thể")
            outside.append(label((case, a.role, variant)) + why)
            continue
        evidence = []
        if status != "NOT RUN":
            for source, kind in r["files"] if status != "PASS" else []:
                source = source.resolve()
                if source.is_file() and kind.startswith(KEEP_TYPES):
                    source = keep(source, folder, f"{case}-{source.name}")
                evidence.append(source)
            evidence = [short(p, folder.parents[1]) for p in evidence or [
                keep(r["raw"].resolve(), folder, f"raw/{r['raw'].name}")]]
        result.append(dict(case_id=case, role=a.role, variant=variant, priority=known.get("priority", ""), branch=a.branch,
                           run_id=a.run, environment=a.env, build=a.build, executed_at=r["executed_at"], status=status,
                           expected=known.get("expected", ""), actual=one_line(message)[:300], evidence="; ".join(evidence),
                           source=str(a.input), cause=cause,
                           assertions="" if r["assertions"] is None else r["assertions"],
                           duration_s="" if r["seconds"] is None else round(r["seconds"], 1)))
    return result, nameless, outside


def render(rows, nameless, outside, target, reviewed):
    print(f"Đã ghi {target.relative_to(ROOT)} · {tally(rows)}")
    groups = defaultdict(list)
    for r in rows:
        if r["cause"]:  # gộp thông báo chỉ khác nhau ở số hoặc mã
            groups[r["cause"], re.sub(r"\S*\d\S*", "#", r["actual"])[:120]].append(r)
    if groups:
        print("\n| Phân loại sơ bộ | Số case | Case | Thông báo mẫu |\n|---|---:|---|---|")
        for (cause, _), items in sorted(groups.items(), key=lambda g: -len(g[1])):
            names = ", ".join(r["case_id"] for r in items[:4]) + (f" và {len(items) - 4} case khác" if len(items) > 4 else "")
            print(f"| {CAUSES[cause]} | {len(items)} | {names} | {items[0]['actual'][:160].replace('|', '/') or '—'} |")
    passed = [r for r in rows if r["status"] == "PASS"] if not reviewed else []
    thin = sum(r["assertions"] == 1 and not r["expected"] for r in passed)
    if thin:
        print(f"\n{thin} case PASS chỉ có 1 assertion. Thêm --cases để so với số ý của expected.")
    if any(r["cause"] == "unknown_assertions" for r in rows):
        print("\nNguồn không ghi số assertion nên PASS chuyển thành REVIEW. Rà bộ test kiểm đủ expected rồi nhập vào một run khác kèm --reviewed.")
    timed = sorted((r for r in rows if r["duration_s"] != ""), key=lambda r: -r["duration_s"])
    if timed:
        total = sum(r["duration_s"] for r in timed)
        print(f"Tổng thời gian case {f'{total / 60:.0f} phút' if total >= 60 else f'{total:.0f} giây'}. Chậm nhất: "
              + ", ".join(f"{r['case_id']} {r['duration_s']:.0f}s" for r in timed[:3]))
    if nameless:
        print(f"{len(nameless)} kết quả không có mã case, không đưa vào CSV: " + "; ".join(n[:60] for n in nameless[:3]))
    if outside:
        print(f"{len(outside)} kết quả ngoài plan.json của lượt retest, không đưa vào CSV: {'; '.join(outside[:5])}"
              f"{' …' if len(outside) > 5 else ''}. Cần dùng thì nhập vào một run khác.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ticket", required=True, type=str.upper)
    p.add_argument("--run", required=True, help="Mã lượt chạy, dùng làm tên thư mục")
    p.add_argument("--input", required=True, type=Path, help="Thư mục allure-results hoặc file JUnit XML")
    p.add_argument("--branch", required=True, choices=VIEWS, help="5a là backend, 5b là UI")
    p.add_argument("--env", required=True, choices=["testing", "staging"])
    p.add_argument("--build", default="")
    p.add_argument("--role", default="")
    p.add_argument("--variant", help="Biến thể của cả lượt, thay cho tham số trong nguồn, ví dụ browser=firefox. "
                   "Để rỗng khi run gốc không ghi biến thể và đã xác nhận là cùng biến thể")
    p.add_argument("--cases", type=Path, help="File test case .csv hoặc .md, để ghi kèm expected và ưu tiên")
    p.add_argument("--reviewed", action="store_true", help="Assertion của bộ test đã được rà là kiểm đủ expected")
    p.add_argument("--case-pattern", default=CASE_ID, help="Regex tìm mã case trong tên test")
    a = p.parse_args()
    try:
        folder = run_folder(a.ticket, a.run)
    except ValueError as exc:
        p.error(str(exc))
    target = folder / "results.csv"
    if target.exists():
        p.error(f"{target.relative_to(ROOT)} đã có, chọn mã run khác")
    reader = next((read for match, read in READERS.values() if match(a.input)), None)
    if not reader:
        p.error(f"Không nhận ra định dạng. Hỗ trợ: {', '.join(READERS)}")
    try:
        config = json.loads((ROOT / "config/failure-rules.yaml").read_text(encoding="utf-8"))
        records = list(reader(a.input))
        if not records:
            raise ValueError("Không có kết quả nào trong nguồn")
        cases = read_cases(a.cases) if a.cases else None
        plan = read_plan(folder)
        settle(a, [], plan)
        rows, nameless, outside = convert(records, a, config, folder, cases, plan)
        if not rows and outside:
            raise ValueError(f"Không kết quả nào nằm trong plan.json, ví dụ: {outside[0]}. "
                             "Chỉ khi đúng là cùng biến thể với run gốc mới đặt lại bằng --role hoặc --variant")
        if not rows:
            raise ValueError(f"Không tên test nào có mã case, ví dụ: {nameless[0][:80]}")
        append(target, rows)
        render(rows, nameless, outside, target, a.reviewed)
        finish(folder.parents[1], a.run, cases)
    except (OSError, ValueError, KeyError, re.error, ET.ParseError) as exc:
        p.exit(2, f"Không nhập được kết quả: {exc}\n")


if __name__ == "__main__":
    main()
