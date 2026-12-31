"""Chốt danh sách case cần chạy lại và so kết quả mới với run gốc, mỗi nhánh một run. Chạy từ work/<TICKET>."""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
from qc_results import STATUSES, latest, outcomes, read_plan, read_rows, retest_line, same_expected


def load(path):
    """Mẫu chung results.csv, hoặc JSON dạng mảng cho nguồn cũ."""
    return read_rows(path) if path.suffix == ".csv" else json.loads(path.read_text())


def index(rows):
    rows = list(rows)
    if any(not row.get("status") for row in rows):
        raise ValueError("Có dòng thiếu trạng thái")
    return latest(rows)


def save(path, data, mode="x"):
    with path.open(mode, encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["plan", "compare"])
    p.add_argument("input", type=Path, nargs="?", help="Mặc định là results.csv của run gốc khi plan, của run mới khi compare")
    p.add_argument("--run", required=True)
    p.add_argument("--base")
    p.add_argument("--build")
    p.add_argument("--branch", choices=["5a", "5b"])
    for field in ("status", "case-id", "priority", "role", "variant"):
        p.add_argument("--" + field, action="append")
    a = p.parse_args()
    if any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", name) for name in (a.run, a.base or a.run)) or Path("runs").is_symlink():
        p.error("Đường dẫn run không hợp lệ")
    folder = Path("runs") / a.run
    if folder.is_symlink():
        p.error("Run là symlink")
    if a.action == "plan" and not a.base:
        p.error("Cần --base là run gốc")
    rows = load(a.input or Path("runs") / (a.base if a.action == "plan" else a.run) / "results.csv")
    plan = folder / "plan.json"
    if a.action == "plan":
        if not all([a.build, a.branch]) or a.base.casefold() == a.run.casefold():
            p.error("Cần run mới khác run gốc, build và nhánh")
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
        print(f"{plan} · {len(chosen)} case: " + ", ".join(r["case_id"] for r in chosen))
        blank = sum(not r.get("expected") for r in chosen)
        if blank:
            print(f"{blank} case chưa có expected nên retest xong chỉ xếp vào cần đối soát. Nhập lại run gốc kèm --cases rồi lập plan mới.")
        return
    meta = read_plan(folder)
    if not meta:
        p.error(f"Chưa có {plan}, chạy plan trước")
    old, new = index(meta["cases"]), index(rows)
    if meta["run"] != a.run or new.keys() - old.keys():
        p.error("Sai run hoặc ngoài phạm vi")
    diff = []
    for key, before in old.items():
        after = new.get(key, {})
        if after and (after["run_id"], after["build"], after["branch"]) != (a.run, meta["build"], meta["branch"]):
            p.error("Sai run, build hoặc nhánh")
        state = after.get("status", "NOT RUN")
        if state not in STATUSES:
            p.error("Trạng thái chưa chuẩn hóa")
        if state in ("PASS","FAIL") and not after.get("evidence"):
            p.error("Thiếu evidence")
        same = same_expected(before, after)
        diff.append(dict(key=key, before=before["status"], after=state, result=after,
                         comparable=same and state in ("PASS","FAIL"),
                         expected_changed_or_unknown=not same))
    # Sinh lại được từ plan.json và results.csv, nên chạy so sánh lần nữa sau khi ghi thêm kết quả thì thay bản cũ.
    save(folder / "comparison.json", dict(base=meta["base"], run=a.run, outcomes=outcomes(meta, new), cases=diff), "w")
    print(retest_line(meta, new))
    unknown = sum(d["after"] in ("PASS", "FAIL") and not (old[d["key"]].get("expected") and d["result"].get("expected")) for d in diff)
    if unknown:
        print(f"{unknown} case thiếu expected ở run gốc hoặc run mới nên xếp vào cần đối soát. Thêm --cases khi nhập cả hai run để so được.")
    print(folder / "comparison.json")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError) as exc:
        raise SystemExit(str(exc))
