#!/usr/bin/env python3
"""Ghi kết quả agent tự chạy vào mẫu chung work/<TICKET>/runs/<RUN>/results.csv.

Đọc từ stdin, mỗi dòng một case:
{"case_id":"TC-01","status":"PASS","actual":["Điều đã thấy ở ý 1","ở ý 2"],"evidence":"runs/R1/evidence/tc-01.yml"}

Thêm role, variant, expected khi cần, evidence có thể là danh sách. PASS và FAIL phải có file bằng chứng thật,
file nằm ngoài ticket được chép vào runs/<RUN>/evidence/.
PASS phải trả lời đủ từng ý của expected, tính theo chỗ xuống dòng hoặc dấu chấm phẩy.
Nhiều case BLOCKED hoặc NOT RUN cùng lý do thì gửi chung một dòng, case_id là danh sách.
Một dòng sai thì không ghi dòng nào và in hết lỗi để sửa một lần. Chấm lại một case thì ghi thêm dòng mới.
"""
import argparse
from datetime import datetime, timedelta
import json
from pathlib import Path
import re
import sys

from qc_results import (KEY, ROOT, STATUSES, VIEWS, VN, append, cell, clean, evidence, finish, identity, keep, label,
                        latest, md, points, read_cases, read_plan, read_rows, run_folder, settle, short, timestamp)

FIELDS = {*KEY, "status", "expected", "actual", "evidence", "executed_at"}
ALIASES = {"BUG": "FAIL", "FAILED": "FAIL", "PASSED": "PASS"}
VAGUE = {"ok", "pass", "passed", "success", "đạt", "đúng", "thànhcông", "đúngyêucầu", "đúngexpected", "nhưexpected",
         "đúngnhưexpected", "giốngexpected", "hoạtđộngbìnhthường", "bìnhthường", "fail", "lỗi", "sai"}


def parse(text):
    """Các dòng JSON hoặc một mảng JSON. Dòng hỏng trả về lỗi thay cho dữ liệu."""
    if text.lstrip().startswith("["):
        return [(f"mục {n}", item) for n, item in enumerate(json.loads(text), 1)]
    found = []
    for n, line in enumerate(text.splitlines(), 1):
        if line.strip():
            try:
                found.append((f"dòng {n}", json.loads(line)))
            except ValueError as exc:
                found.append((f"dòng {n}", f"JSON hỏng, {exc}"))
    return found


def spread(items):
    """Tách dòng có case_id là danh sách thành từng case. PASS và FAIL phải ghi riêng nên không nhận dạng này."""
    for place, item in items:
        names = item.get("case_id") if isinstance(item, dict) else None
        if not isinstance(names, list):
            yield place, item
        elif not names or str(item.get("status")).upper().replace("_", " ") not in ("BLOCKED", "NOT RUN"):
            yield place, "case_id dạng danh sách chỉ dùng cho BLOCKED hoặc NOT RUN cùng lý do"
        else:
            yield from ((place, dict(item, case_id=name)) for name in names)


def check(item, a, cases, planned, current, folder, now):
    """Trả về dòng đúng mẫu và danh sách lỗi của một case."""
    if not isinstance(item, dict):
        return None, [item if isinstance(item, str) else "cần một object JSON"]
    row = {k: cell(item.get(k)) for k in FIELDS}
    row.update(branch=a.branch, run_id=a.run, environment=a.env, build=a.build, source=a.source, actual=clean(row["actual"]))
    status = row["status"].upper().replace("_", " ")
    status = row["status"] = ALIASES.get(status, status)
    if not row["case_id"]:
        return row, ["thiếu case_id"]
    key, errors = identity(row), []
    if item.keys() - FIELDS:
        errors.append(f"không nhận trường {', '.join(sorted(item.keys() - FIELDS))}")
    if status not in STATUSES:
        errors.append(f"trạng thái {status or 'trống'} không hợp lệ, dùng {', '.join(STATUSES)}")
    if planned is not None and key not in planned:
        errors.append("không nằm trong plan.json của lượt retest này")
    if cases is not None:
        case = cases.get(key) or cases.get((key[0], "", ""))
        if case:
            row.update(expected=case.get("expected") or row["expected"], priority=case.get("priority", ""))
        else:
            errors.append("không có trong file --cases, kiểm tra lại mã")

    decided = status in ("PASS", "FAIL")
    need, given = points(row["expected"]), points(row["actual"])
    if not row["actual"]:
        errors.append("thiếu actual, PASS và FAIL ghi điều đã thấy, trạng thái khác ghi lý do")
    elif decided and re.sub(r"[\W_]+", "", row["actual"]).lower() in VAGUE:
        errors.append("actual quá chung, ghi điều đã thấy")
    elif status == "PASS" and len(given) < len(need):
        errors.append(f"expected có {len(need)} ý, actual mới nêu {len(given)}. Ghi actual dạng danh sách đủ từng ý, còn ý chưa "
                      "kiểm thì dùng REVIEW. Các ý: " + " ".join(f"({n}) {md(p, 90)}" for n, p in enumerate(need, 1)))
    if decided and not row["expected"]:
        errors.append("thiếu expected, thêm --cases hoặc trường expected")
    files, _, bad = evidence(row, folder)
    errors += bad
    if decided and not files and not bad:
        errors.append(f"{status} cần ít nhất một file bằng chứng trên máy")

    before = timestamp(current[key]) if key in current else None
    try:
        when = timestamp(row) or max(now, before + timedelta(seconds=1) if before else now)
        if when > now + timedelta(minutes=1) and row["executed_at"]:
            errors.append("executed_at ở tương lai, bỏ trường này để lấy giờ hiện tại")
        elif before and when <= before:
            errors.append(f"đã có kết quả lúc {current[key]['executed_at']}, lần chấm mới phải muộn hơn")
        row["executed_at"] = when.astimezone(VN).isoformat(timespec="seconds")
    except ValueError as exc:
        errors.append(str(exc))
    return row, errors


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ticket", required=True, type=str.upper)
    p.add_argument("--run", required=True, help="Mã lượt chạy, dùng làm tên thư mục")
    p.add_argument("--branch", choices=VIEWS, help="5a là backend, 5b là UI")
    p.add_argument("--env", choices=["testing", "staging"])
    p.add_argument("--build")
    p.add_argument("--cases", type=Path, help="File test case .csv hoặc .md, để tự lấy expected và ưu tiên")
    p.add_argument("--source", default="agent", help="Agent và công cụ đã chạy")
    p.add_argument("--input", default="-", help="File JSON, mặc định đọc stdin")
    a = p.parse_args()
    if a.input == "-" and sys.stdin.isatty():
        p.error("Truyền kết quả qua stdin hoặc --input. Xem ví dụ ở --help.")
    try:
        run = run_folder(a.ticket, a.run)
        folder, file, plan = run.parents[1], run / "results.csv", read_plan(run)
        old = read_rows(file) if file.is_file() else []
        settle(a, old, plan)
        if not a.branch or not a.env:
            raise ValueError("Lần ghi đầu của run cần --branch và --env")
        listed = read_cases(a.cases) if a.cases else None
        cases = {identity(c): c for c in listed} if listed else None
        items = list(spread(parse(sys.stdin.read() if a.input == "-" else Path(a.input).read_text(encoding="utf-8"))))
        if not items:
            raise ValueError("Không có kết quả nào trong đầu vào")
        current, now = latest(old), datetime.now(VN).replace(microsecond=0)
        planned = {identity(c) for c in plan["cases"]} if plan else None
        rows, problems, seen = [], [], set()
        for place, item in items:
            row, errors = check(item, a, cases, planned, current, folder, now)
            key = identity(row) if row and row["case_id"] else None
            if key in seen:
                errors.append("lặp lại trong cùng lần ghi")
            seen.add(key)
            problems += [f"- {label(key) if key else place}: {e}" for e in errors]
            rows.append(row)
        if problems:
            raise ValueError("Chưa ghi dòng nào. Cần sửa:\n" + "\n".join(problems))
        for row in rows:
            files, links, _ = evidence(row, folder)
            row["evidence"] = "; ".join([*(short(keep(p, run, p.name), folder) for p in files), *links])
        append(file, rows)
        print(f"Đã ghi {len(rows)} dòng vào {file.relative_to(ROOT)}")
        moved = [f"{label(identity(r))} {current[identity(r)]['status']} → {r['status']}" for r in rows
                 if identity(r) in current and current[identity(r)]["status"] != r["status"]]
        if moved:
            print("Đổi trạng thái: " + ", ".join(moved))
        if not a.build:
            print("Chưa ghi build. Thêm --build ở lần ghi sau, thiếu build thì không so được với bản cần release.")
        finish(folder, a.run, listed)
    except (OSError, ValueError, KeyError) as exc:
        p.exit(2, f"{exc}\n")


if __name__ == "__main__":
    main()
