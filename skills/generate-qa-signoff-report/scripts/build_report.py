#!/usr/bin/env python3
"""Lập bản nháp QA sign-off từ snapshot CSV; không gọi dịch vụ ngoài."""
import argparse
import csv
from datetime import datetime
from pathlib import Path
import sys


KEY = ("case_id", "role", "variant")
STATUSES = {"PASS", "FAIL", "BLOCKED", "NOT RUN"}


def read_csv(path, required):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or not set(required) <= set(reader.fieldnames):
            raise ValueError(f"{path}: cần cột {', '.join(required)}")
        return [{k: (v or "").strip() for k, v in row.items() if k is not None}
                for row in reader]


def identity(row):
    key = tuple(row.get(k, "") for k in KEY)
    if not key[0]:
        raise ValueError("case_id trống")
    return key


def timestamp(row):
    value = row.get("executed_at", "")
    if not value:
        return None
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if result.tzinfo is None:
            raise ValueError
        return result
    except ValueError:
        raise ValueError(f"executed_at không phải ISO 8601 có múi giờ: {value}") from None


def choose_results(rows, run, bug_means_fail, build):
    chosen = {}
    conflicts = []
    other_runs = set()
    for row in rows:
        key = identity(row)
        row_run = row.get("run_id", "")
        if not row_run:
            raise ValueError(f"Thiếu run_id: {key}")
        if row_run != run:
            other_runs.add(row_run)
            continue
        if build and row.get("build") and row["build"] != build:
            raise ValueError(f"Build không khớp ở {key}: {row['build']} != {build}")
        raw = row.get("status", "").upper().replace("_", " ")
        status = "FAIL" if raw == "BUG" and bug_means_fail else raw
        status = status if status in STATUSES else "CHƯA KẾT LUẬN"
        row["normalized_status"] = status
        row["raw_status"] = raw
        when = timestamp(row)
        if key in chosen:
            old, old_when = chosen[key]
            if when is None or old_when is None or when == old_when:
                if (old["normalized_status"], old.get("evidence", "")) != (status, row.get("evidence", "")):
                    conflicts.append(key)
                continue
            if when <= old_when:
                continue
        chosen[key] = row, when
    if conflicts:
        raise ValueError(f"Retest trùng không phân giải được: {conflicts}")
    return {k: v[0] for k, v in chosen.items()}, sorted(other_runs)


def rate(numerator, denominator):
    return "N/A" if denominator is None or denominator == 0 else f"{numerator / denominator:.1%}"


def display(key):
    return " / ".join(x or "∅" for x in key)


def md_cell(value):
    return str(value or "—").replace("|", "\\|").replace("\n", " ")


def build(args):
    scope_rows = read_csv(args.scope, KEY) if args.scope else None
    scope = None
    if scope_rows is not None:
        scope = set()
        for row in scope_rows:
            key = identity(row)
            if key in scope:
                raise ValueError(f"Scope trùng case/role/variant: {key}")
            scope.add(key)
    rows = read_csv(args.results, ("case_id", "run_id", "status"))
    selected, other_runs = choose_results(rows, args.run, args.bug_means_fail, args.build)
    if not selected and scope is None:
        raise ValueError("Không có kết quả thuộc run và chưa xác định scope")
    outside = sorted(set(selected) - scope) if scope is not None else []
    if scope is not None:
        selected = {k: row for k, row in selected.items() if k in scope}
    keys = scope if scope is not None else set(selected)
    buckets = {s: [] for s in (*STATUSES, "CHƯA KẾT LUẬN", "THIẾU KẾT QUẢ")}
    for key in sorted(keys):
        status = selected[key]["normalized_status"] if key in selected else "THIẾU KẾT QUẢ"
        buckets[status].append(key)
    passed, failed = len(buckets["PASS"]), len(buckets["FAIL"])
    total = len(scope) if scope is not None else None
    bugs = read_csv(args.bugs, ("issue", "severity", "is_open")) if args.bugs else None
    open_bugs = {}
    unresolved_bugs = []
    if bugs is not None:
        seen_issues = set()
        for bug in bugs:
            issue = bug["issue"]
            if not issue or issue in seen_issues:
                raise ValueError(f"Bug thiếu hoặc trùng issue: {issue}")
            seen_issues.add(issue)
            state = bug["is_open"].lower()
            if state == "true":
                severity = bug["severity"] or "Chưa rõ severity"
                open_bugs.setdefault(severity, []).append(issue)
            elif state != "false":
                unresolved_bugs.append(issue)
    lines = [f"# QA sign-off · {md_cell(args.ticket)} · bản nháp", "",
             f"- Run: `{md_cell(args.run)}` · Môi trường: {md_cell(args.environment)} · Build yêu cầu: {md_cell(args.build)}",
             f"- Nguồn execution: `{md_cell(args.results)}` · Scope: `{md_cell(args.scope) if args.scope else 'chưa xác định'}`",
             f"- Nguồn bug: `{md_cell(args.bugs)}`" if args.bugs else "- Nguồn bug: chưa có",
             f"- Mapping BUG → FAIL: {'đã xác nhận' if args.bug_means_fail else 'không áp dụng'}",
             f"- Các run khác đã loại: {', '.join(other_runs) if other_runs else 'không có'}", "",
             "## Kết quả", "",
             "| Chỉ số | Giá trị |", "|---|---:|",
             f"| Tổng case trong scope | {total if total is not None else 'N/A'} |",
             *[f"| {name} | {len(buckets[name])} |" for name in ("PASS", "FAIL", "BLOCKED", "NOT RUN", "CHƯA KẾT LUẬN", "THIẾU KẾT QUẢ")],
             f"| Pass rate = PASS / (PASS + FAIL) | {rate(passed, passed + failed)} |",
             f"| Execution rate = (PASS + FAIL) / tổng scope | {rate(passed + failed, total)} |", "",
             "## Case cần theo dõi", "",
             "| Case / role / biến thể | Trạng thái | Nguồn / bằng chứng |", "|---|---|---|"]
    for name in ("FAIL", "BLOCKED", "NOT RUN", "CHƯA KẾT LUẬN", "THIẾU KẾT QUẢ"):
        for key in buckets[name]:
            row = selected.get(key, {})
            detail = row.get("source") or row.get("evidence") or "—"
            raw = row.get("raw_status")
            label = f"{name} ({raw})" if name == "CHƯA KẾT LUẬN" and raw else name
            lines.append(f"| {md_cell(display(key))} | {md_cell(label)} | {md_cell(detail)} |")
    if not any(buckets[n] for n in ("FAIL", "BLOCKED", "NOT RUN", "CHƯA KẾT LUẬN", "THIẾU KẾT QUẢ")):
        lines.append("| — | — | — |")
    lines.extend(["", "## Bug và coverage", ""])
    if bugs is None:
        lines.append("- Bug mở theo severity: chưa xác minh (chưa có nguồn Jira đối soát).")
    else:
        lines.extend([f"- Bug mở {md_cell(severity)}: {len(issues)} ({', '.join(issues)})."
                      for severity, issues in sorted(open_bugs.items())] or ["- Bug mở: 0 theo snapshot đã cung cấp; cần xác minh phạm vi JQL."])
        if unresolved_bugs:
            lines.append(f"- Bug chưa rõ trạng thái: {', '.join(unresolved_bugs)}.")
    if scope is None:
        lines.append("- Coverage gap: chưa xác định tập case trong scope; không tính được execution rate.")
    if args.build and selected and any(not row.get("build") for row in selected.values()):
        lines.append("- Build chưa xác minh ở một số dòng execution vì nguồn thiếu cột/giá trị build.")
    if outside:
        lines.append(f"- Có {len(outside)} kết quả ngoài scope, đã loại: {', '.join(map(display, outside))}.")
    if buckets["THIẾU KẾT QUẢ"]:
        lines.append(f"- {len(buckets['THIẾU KẾT QUẢ'])} case trong scope thiếu kết quả.")
    lines.extend(["", "## Đề xuất release", "",
                  "**Chưa đủ căn cứ để sign-off tự động.** Review release criteria, bug mở, coverage gap và bằng chứng từng case trước khi đề xuất Go/No-Go.", ""])
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ticket", required=True)
    p.add_argument("--scope", help="CSV tập case trong phạm vi")
    p.add_argument("--results", required=True, help="CSV execution từng case")
    p.add_argument("--run", required=True, help="Chỉ chọn kết quả từ run này")
    p.add_argument("--environment")
    p.add_argument("--build")
    p.add_argument("--bugs", help="CSV snapshot bug đã đối soát")
    p.add_argument("--bug-means-fail", action="store_true")
    p.add_argument("--output", required=True)
    args = p.parse_args()
    try:
        report = build(args)
        path = Path(args.output)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8") as f:
            f.write(report)
    except (ValueError, OSError) as exc:
        p.exit(2, f"Không thể lập báo cáo: {exc}\n")
    print(path)


if __name__ == "__main__":
    main()
