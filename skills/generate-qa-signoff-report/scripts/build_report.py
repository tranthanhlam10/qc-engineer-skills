#!/usr/bin/env python3
"""Lập bản nháp QA sign-off từ kết quả của một hoặc nhiều run; không gọi dịch vụ ngoài.

Mặc định đọc work/<TICKET>/runs/<RUN>/results.csv. Ghi kèm một file CSV để truy từng kết luận về nguồn.
"""
import argparse
from collections import Counter
import csv
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
from qc_results import (CAUSES, FIELDS, KEY, ROOT, evidence, evidence_links, find_case, follow_up, free_document,
                        identity, is_blank, label, latest, md, outcomes, read_cases, read_plan, read_rows, same_text, short, tally,
                        timestamp)

UNSURE, MISSING = "CHƯA KẾT LUẬN", "THIẾU KẾT QUẢ"
# Case có nhiều nhánh thì trạng thái đứng trước quyết định. PASS chỉ khi mọi nhánh đều PASS.
ORDER = ("FAIL", "BLOCKED", "NOT RUN", UNSURE, "PASS")
BUCKETS = ("PASS", "FAIL", "BLOCKED", "NOT RUN", UNSURE, MISSING)


def load_runs(args, folder):
    """Các dòng của từng run được chọn và tên các run khác có trong nguồn."""
    runs, seen = {}, set()
    for name in [args.run] if isinstance(args.run, str) else args.run:
        source = Path(args.results) if args.results else folder / "runs" / name / "results.csv"
        if not source.is_file():
            ready = ", ".join(sorted(p.parent.name for p in folder.glob("runs/*/results.csv"))) or "chưa có run nào"
            raise ValueError(f"Không thấy {source}. Run đang có: {ready}")
        rows = read_rows(source)
        if any(not r["run_id"] for r in rows):
            raise ValueError(f"{source}: có dòng thiếu run_id")
        seen |= {r["run_id"] for r in rows}
        runs[name] = [r for r in rows if r["run_id"] == name]
    return runs, sorted(seen - runs.keys())


def target_build(args, runs):
    builds = {r["build"] for rows in runs.values() for r in rows if r.get("build")}
    if not args.build and len(builds) > 1:
        raise ValueError(f"Các run có nhiều build ({', '.join(sorted(builds))}). Thêm --build để chọn build đích")
    if args.build and builds and (args.build not in builds or len(runs) == 1 and len(builds) > 1):
        raise ValueError(f"Build không khớp: nguồn có {', '.join(sorted(builds))}, yêu cầu {args.build}")
    return args.build or next(iter(builds), None)


def target_environment(args, runs):
    """Môi trường ghi ở tiêu đề. Dừng khi không có kết quả ở môi trường cần kết luận hoặc một nhánh có nhiều môi trường."""
    found = {}
    for row in (r for rows in runs.values() for r in rows if r.get("environment")):
        found.setdefault(row.get("branch") or "", set()).add(row["environment"])
    names = sorted(set().union(*found.values()))
    if args.environment:
        if names and args.environment not in names:
            raise ValueError(f"Môi trường không khớp: nguồn có {', '.join(names)}, yêu cầu {args.environment}")
        return args.environment
    for branch, several in found.items():
        if len(several) > 1:
            raise ValueError(f"{f'Nhánh {branch}' if branch else 'Nguồn'} có kết quả ở nhiều môi trường ({', '.join(sorted(several))}). "
                             "Thêm --environment để chọn môi trường cần kết luận")
    return names[0] if len(names) == 1 else ", ".join(f"{b} {min(e)}".strip() for b, e in sorted(found.items()))


def reused(values):
    """BUILD=lý do. Người dùng đã đánh giá phạm vi thay đổi và cho dùng lại kết quả của build đó."""
    found = {}
    for value in values or []:
        name, _, why = value.partition("=")
        if not name.strip() or not why.strip():
            raise ValueError("--reuse cần dạng BUILD=lý do dùng lại được")
        found[name.strip()] = why.strip()
    return found


def group(runs, named):
    """Kết quả theo case, role, biến thể rồi theo nhánh.

    Biến thể thường chỉ có nghĩa ở một nhánh, ví dụ trình duyệt của UI. Hai nhánh không có biến thể nào chung thì gộp
    thành một case, để backend FAIL không bị tách khỏi UI PASS. named là các case mà scope đã ghi rõ biến thể.
    """
    found, slots = {}, {}
    for rows in runs.values():
        for key, row in latest(rows).items():
            found.setdefault(key[:2], {}).setdefault(row.get("branch") or "", {}).setdefault(key[2], []).append(row)
    for case, branches in found.items():
        merge = len(branches) > 1 and case not in named and not set.intersection(*map(set, branches.values())) - {""}
        for branch, variants in branches.items():
            for variant, rows in variants.items():
                part = f"{branch} {variant}".strip() if merge and len(variants) > 1 else branch
                slots.setdefault((*case, "" if merge else variant), {})[part] = rows
    return slots


def required_branches(rows, slots):
    """Các case trong phạm vi và nhánh bắt buộc của từng case, lấy từ cột branch nếu có."""
    twice = [label(key) for key, times in Counter(map(identity, rows)).items() if times > 1]
    if twice:
        raise ValueError(f"Scope trùng case/role/variant: {', '.join(twice)}")
    scope = {}
    # Dòng ghi rõ biến thể nhận trước. Dòng để trống biến thể thì lấy các biến thể đã chạy còn lại.
    for row in sorted(rows, key=lambda r: not r.get("variant")):
        case, role, variant = identity(row)
        exact = "role" in row or "variant" in row
        for key in [k for k in slots if k[0] == case and (not exact or k[1] == role) and variant in ("", k[2])
                    and k not in scope] or [(case, role, variant)]:
            scope[key] = re.findall(r"5[ab]", row.get("branch") or "")
    return scope


def analyze(args):
    folder = ROOT / "work" / args.ticket
    more = [Path(args.results).resolve().parent] if args.results else []
    runs, other_runs = load_runs(args, folder)
    build, reuse = target_build(args, runs), reused(getattr(args, "reuse", None))
    where = target_environment(args, runs)
    listed = read_cases(args.scope) if args.scope else None
    expected = {identity(r): r.get("expected") for r in listed or []}

    def judge(row):
        """Trạng thái của một dòng kết quả, kèm lý do."""
        raw = row["status"].upper().replace("_", " ")
        status, why = "FAIL" if raw == "BUG" and args.bug_means_fail else raw, row.get("actual") or ""
        if status not in ORDER:
            return UNSURE, CAUSES.get(row.get("cause")) or why or f"nguồn ghi {raw or 'trống'}"
        now = find_case(expected, identity(row))
        changed = bool(now and row.get("expected")) and not same_text(now, row["expected"])
        files, links, bad = evidence(row, folder, *more)
        if status == "PASS" and not files and not links:
            return UNSURE, "PASS thiếu bằng chứng" + (f", {bad[0]}" if bad else "")
        if status == "PASS" and changed:
            return UNSURE, "PASS theo expected cũ, expected đã đổi"
        return status, why + (" (expected đã đổi, cần đối soát)" if changed and status == "FAIL" else "")

    def off_target(row):
        """Vì sao kết quả này không nói lên môi trường, build cần kết luận. Rỗng là dùng được."""
        place, made = row.get("environment"), row.get("build")
        if args.environment and place != args.environment:
            return f" ở {place}, chưa chạy trên {args.environment}" if place else ", nguồn không ghi môi trường"
        if build and made != build and made not in reuse:
            return f" ở build {made}, chưa chạy lại trên {build}" if made else ", nguồn không ghi build"
        return ""

    slots = group(runs, {identity(r)[:2] for r in listed or [] if r.get("variant")})
    scope = None if listed is None else required_branches(listed, slots)
    if not slots and scope is None:
        raise ValueError("Không có kết quả thuộc run và chưa xác định scope")

    cases = []
    for key in sorted(slots if scope is None else scope):
        parts = {}
        for branch, rows in slots.get(key, {}).items():
            # Build đích luôn được ưu tiên, kế đến build được phép dùng lại.
            usable = [r for r in rows if not off_target(r)]
            [row] = latest([r for r in usable if r.get("build") == build] or usable or rows).values()
            status, why = judge(row)
            if not usable:
                status, why = UNSURE, f"{status}{off_target(row)}"
            parts[branch] = status, why, row
        if parts and scope:
            parts.update({b: (UNSURE, "chưa có kết quả", {}) for b in scope[key] if not any(p.startswith(b) for p in parts)})
        parts = dict(sorted(parts.items()))
        status = min((p[0] for p in parts.values()), key=ORDER.index, default=MISSING)
        why = [w if len(parts) == 1 else f"{b}: {w}" if s == UNSURE else f"{b} {s}" + (f": {w}" if w and s != "PASS" else "")
               for b, (s, w, _) in parts.items()]
        rows = [r for _, _, r in parts.values() if r]
        cases.append(dict(key=key, status=status, why=" · ".join(why), rows=rows, expected=next(filter(None, (
            r.get("expected") for r in rows)), None) or find_case(expected, key)))

    used = [r for c in cases for r in c["rows"]]
    proof = lambda rows, kind: any(evidence(r, folder, *more)[kind] for r in rows)
    notes = [f"{title}: {', '.join(names)}." for title, names in (
        ("Từng FAIL rồi PASS trên cùng build, kiểm lại trước khi chốt", flips(runs)),
        ("FAIL chưa có bằng chứng gốc", [label(c["key"]) for c in cases if c["status"] == "FAIL"
                                         and not proof(c["rows"], 0) and not proof(c["rows"], 1)]),
        ("PASS chỉ có link bằng chứng, mở kiểm trước khi chốt", [label(c["key"]) for c in cases if c["status"] == "PASS"
                                                                 and not proof(c["rows"], 0)]),
        ("Kết quả ngoài scope, đã loại", sorted(map(label, slots.keys() - scope.keys())) if scope is not None else []),
    ) if names]
    for name, why in reuse.items():
        notes.append(f"Dùng lại {sum(r.get('build') == name for r in used)} kết quả của build {name}. Lý do: {why}.")
    for field, name in (("environment", "môi trường"), ("build", "build")):
        blank = sum(not r.get(field) for r in used)
        if blank:
            notes.append(f"{blank} kết quả không ghi {name}. Xác minh rồi điền vào nguồn trước khi kết luận cho một {name} cụ thể.")
    if scope is None:
        notes.append("Coverage gap: chưa xác định tập case trong scope; không tính được execution rate.")
    elif not any(scope.values()) and len({b for s in slots.values() for b in s}) > 1:
        notes.append("Scope không ghi case nào bắt buộc cả backend và UI. Case mới chạy một nhánh được kết luận theo nhánh đó.")
    summary = [dict(run=name, plan=read_plan(folder / "runs" / name), rows=latest(rows), first=(rows or [{}])[0],
                    judged=[dict(status="REVIEW" if s == UNSURE else s) for s, _ in map(judge, latest(rows).values())])
               for name, rows in runs.items()]
    return dict(folder=folder, more=more, build=build, where=where, scope=scope, cases=cases, notes=notes, runs=summary, other_runs=other_runs,
                bugs=read_rows(args.bugs, ("issue", "severity", "is_open")) if args.bugs else None)


def flips(runs):
    """Case có lần FAIL rồi mới PASS trên cùng nhánh và build. Code không đổi nên cần biết vì sao."""
    history = {}
    for row in sorted((r for rows in runs.values() for r in rows if timestamp(r)), key=timestamp):
        history.setdefault((identity(row), row.get("branch"), row.get("build")), []).append(row["status"].upper())
    return sorted({label(key) for (key, _, build), seen in history.items() if build and seen[-1] == "PASS" and "FAIL" in seen})


def rate(numerator, denominator):
    return "N/A" if not denominator else f"{numerator / denominator:.1%}"


def bug_lines(bugs):
    if bugs is None:
        return ["- Bug mở theo severity: chưa xác minh (chưa có nguồn Jira đối soát)."]
    issues = [b["issue"] for b in bugs]
    if "" in issues or len(set(issues)) < len(issues):
        raise ValueError("Bug thiếu hoặc trùng issue")
    opened = {}
    for bug in bugs:
        if bug["is_open"].lower() == "true":
            opened.setdefault(bug["severity"] or "Chưa rõ severity", []).append(bug["issue"])
    unknown = [b["issue"] for b in bugs if b["is_open"].lower() not in ("true", "false")]
    return ([f"- Bug mở {md(level)}: {len(names)} ({', '.join(names)})." for level, names in sorted(opened.items())]
            or ["- Bug mở: 0 theo snapshot đã cung cấp; cần xác minh phạm vi JQL."]) + (
            [f"- Bug chưa rõ trạng thái: {', '.join(unknown)}."] if unknown else [])


def render(args, data, start):
    cases, scope = data["cases"], data["scope"]
    count = {name: sum(c["status"] == name for c in cases) for name in BUCKETS}
    passed, failed = count["PASS"], count["FAIL"]
    total = len(scope) if scope is not None else None
    sources = [str(args.results)] if args.results else [f"work/{args.ticket}/runs/{r['run']}/results.csv" for r in data["runs"]]
    lines = [f"# QA sign-off · {md(args.ticket)} · bản nháp", "",
             f"- Run: {', '.join('`' + md(r['run']) + '`' for r in data['runs'])} · Môi trường: {md(data['where'])} · Build đích: {md(data['build'])}",
             f"- Nguồn execution: {', '.join('`' + md(s) + '`' for s in sources)} · Scope: `{md(args.scope) if args.scope else 'chưa xác định'}`",
             f"- Nguồn bug: `{md(args.bugs)}`" if args.bugs else "- Nguồn bug: chưa có",
             f"- Mapping BUG → FAIL: {'đã xác nhận' if args.bug_means_fail else 'không áp dụng'}",
             f"- Các run khác đã loại: {', '.join(data['other_runs']) or 'không có'}", "",
             "## Kết quả", "", "| Chỉ số | Giá trị |", "|---|---:|",
             f"| Tổng case trong scope | {total if total is not None else 'N/A'} |",
             *[f"| {name} | {count[name]} |" for name in BUCKETS],
             f"| Pass rate = PASS / (PASS + FAIL) | {rate(passed, passed + failed)} |",
             f"| Execution rate = (PASS + FAIL) / tổng scope | {rate(passed + failed, total)} |", "",
             f"**Có kết luận PASS hoặc FAIL cho {passed + failed}/{len(cases)} case"
             + (f" trên build {md(data['build'])}" if data["build"] else "") + ".**"
             + (f" {len(cases) - passed - failed} case còn lại chưa đủ căn cứ, không tính là đạt." if len(cases) > passed + failed else "")]
    if len(data["runs"]) > 1 or any(r["plan"] for r in data["runs"]):
        lines += ["", "## Kết quả riêng từng run", "", "| Run | Nhánh | Build | Kết quả |", "|---|---|---|---|"]
        for r in data["runs"]:
            name = r["run"] + (f", retest của {r['plan']['base']}" if r["plan"] else "")
            after = " · ".join(f"{len(v)} {k}" for k, v in outcomes(r["plan"], r["rows"]).items()) if r["plan"] else ""
            lines.append(f"| {md(name)} | {md(r['first'].get('branch'))} | {md(r['first'].get('build'))} | "
                         f"{tally(r['judged'])}{f'. So với run gốc: {after}' if after else ''} |")
    # Case có lý do giống nhau thì gộp. FAIL và case thiếu lý do luôn đứng riêng.
    items = [dict(case=label(c["key"]), status=c["status"], detail=c["why"], expected=c["expected"],
                  group=c["key"] if c["status"] == "FAIL" or c["rows"] and not c["why"] else c["why"],
                  links=evidence_links(c["rows"], data["folder"], start, *data["more"]))
             for name in BUCKETS[1:] for c in cases if c["status"] == name]
    lines += ["", "## Case cần theo dõi", "", *(follow_up(items) if items else ["Không có."]),
              "", "## Bug và coverage", "", *bug_lines(data["bugs"]), *(f"- {n}" for n in data["notes"])]
    if count[MISSING]:
        lines.append(f"- {count[MISSING]} case trong scope thiếu kết quả.")
    lines += ["", "## Đề xuất release", "",
              "**Chưa đủ căn cứ để sign-off tự động.** Review release criteria, bug mở, coverage gap và bằng chứng từng case trước khi đề xuất Go/No-Go.", ""]
    return "\n".join(lines)


def build(args):
    return render(args, analyze(args), Path.cwd())


def trace(cases):
    """Mỗi dòng là một kết quả đã dùng để kết luận. Case thiếu kết quả vẫn có một dòng."""
    for c in cases:
        for row in c["rows"] or [dict(zip(KEY, c["key"]))]:
            yield dict(conclusion=c["status"], reason=c["why"], **{k: row.get(k, "") for k in FIELDS})


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ticket", required=True)
    p.add_argument("--run", required=True, action="append", help="Run cần báo cáo, lặp lại để gộp backend, UI và retest")
    p.add_argument("--scope", help="File test case .csv hoặc .md, hoặc CSV gồm case_id, role, variant, branch")
    p.add_argument("--results", help="CSV từ nguồn khác, ví dụ bản xuất từ Sheet. Bỏ trống thì đọc run trong workspace")
    p.add_argument("--environment", help="Môi trường cần kết luận. Kết quả ở môi trường khác hoặc không ghi môi trường thì không tính")
    p.add_argument("--build", help="Build cần kết luận. Kết quả ở build khác hoặc không ghi build thì không tính")
    p.add_argument("--reuse", action="append", metavar="BUILD=LÝ DO", help="Cho dùng lại kết quả của build cũ")
    p.add_argument("--bugs", help="CSV snapshot bug đã đối soát")
    p.add_argument("--bug-means-fail", action="store_true")
    p.add_argument("--output", type=Path, help="Mặc định work/<TICKET>/04-results.md hoặc bản -v2, -v3 kế tiếp")
    args = p.parse_args()
    try:
        folder = ROOT / "work" / args.ticket
        path = (args.output or free_document(folder, "04-results")).resolve()
        table = path.with_suffix(".csv")
        data = analyze(args)
        report = render(args, data, path.parent)
        if path.exists() and not (path.parent == folder and is_blank(folder, path.name)) or table.exists():
            raise ValueError(f"{path.name} hoặc {table.name} đã có, chọn tên khác")
        path.parent.mkdir(parents=True, exist_ok=True)
        with table.open("x", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, ("conclusion", "reason", *FIELDS), lineterminator="\n")
            writer.writeheader()
            writer.writerows(trace(data["cases"]))
        path.write_text(report, encoding="utf-8")
    except (ValueError, KeyError, OSError) as exc:
        p.exit(2, f"Không thể lập báo cáo: {exc}\n")
    print(f"{short(path, ROOT)}\nTruy nguồn từng case: {short(table, ROOT)}")


if __name__ == "__main__":
    main()
