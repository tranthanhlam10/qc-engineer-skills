"""Chốt kế hoạch từ JSON và đối chiếu kết quả mới, mỗi nhánh một run."""
import argparse
import json
import re
from pathlib import Path


def index(rows):
    result = {}
    for row in rows:
        key = tuple(row.get(k) or "" for k in ("case_id", "role", "variant"))
        if not key[0] or key in result or not row.get("status"):
            raise ValueError("Thiếu ID, trạng thái hoặc trùng case/role/variant")
        result[key] = row
    return result


def save(path, data):
    with path.open("x") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["plan", "compare"])
    p.add_argument("input", type=Path)
    p.add_argument("--run", required=True)
    p.add_argument("--base")
    p.add_argument("--build")
    p.add_argument("--branch", choices=["5a", "5b"])
    for field in ("status", "case-id", "priority", "role", "variant"):
        p.add_argument("--" + field, action="append")
    a = p.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", a.run) or Path("runs").is_symlink():
        p.error("Đường dẫn run không hợp lệ")
    folder = Path("runs") / a.run
    if folder.is_symlink():
        p.error("Run là symlink")
    rows = json.loads(a.input.read_text())
    plan = folder / "plan.json"
    if a.action == "plan":
        if not all([a.base, a.build, a.branch]) or a.base.casefold() == a.run.casefold():
            p.error("Cần run gốc, run mới khác gốc, build và nhánh")
        source = index(r for r in rows if r["run_id"] == a.base and r["branch"] == a.branch)
        if not source:
            p.error("Không tìm thấy run gốc và nhánh")
        a.status = a.status or ["FAIL", "BLOCKED"]
        chosen = [r for r in source.values() if all(not values or r.get(k) in values
                  for k, values in vars(a).items() if k in ("status","case_id","priority","role","variant"))]
        if not chosen:
            print("[]")
            return
        folder.mkdir(parents=True)
        (folder / "evidence").mkdir()
        save(plan, dict(base=a.base, run=a.run, build=a.build, branch=a.branch, cases=chosen))
        print(plan)
        return
    meta = json.loads(plan.read_text())
    old, new = index(meta["cases"]), index(rows)
    if meta["run"] != a.run or new.keys() - old.keys():
        p.error("Sai run hoặc ngoài phạm vi")
    diff = []
    for key, before in old.items():
        after = new.get(key, {})
        if after and (after["run_id"], after["build"], after["branch"]) != (a.run, meta["build"], meta["branch"]):
            p.error("Sai run, build hoặc nhánh")
        state = after.get("status", "NOT RUN")
        if state not in ("PASS","FAIL","BLOCKED","NOT RUN"):
            p.error("Trạng thái chưa chuẩn hóa")
        if state in ("PASS","FAIL") and not after.get("evidence"):
            p.error("Thiếu evidence")
        same = bool(before.get("expected")) and before["expected"] == after.get("expected")
        diff.append(dict(key=key, before=before["status"], after=state, result=after,
                         comparable=same and state in ("PASS","FAIL"),
                         expected_changed_or_unknown=not same))
    save(folder / "comparison.json", dict(base=meta["base"], run=a.run, cases=diff))
    print(folder / "comparison.json")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError) as exc:
        raise SystemExit(str(exc))
