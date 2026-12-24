"""Tổng hợp HANDOFF và Need Confirm cục bộ, chỉ đọc."""
import argparse
import csv
from datetime import date, datetime
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo

VN = ZoneInfo("Asia/Ho_Chi_Minh")
GROUPS = {"READY":"Làm ngay", "WAIT":"Đang chờ", "RETEST":"Retest", "CHECK":"Cần rà soát"}
ERRORS = (OSError, UnicodeError, csv.Error, ValueError)


def collect(work):
    items, warnings = [], []
    today = datetime.now(VN).date().isoformat()
    for folder in sorted(work.glob("*")):
        if not folder.is_dir() or folder.is_symlink() or folder.name.startswith("."):
            continue
        hand = folder / "HANDOFF.md"

        def add(state, task, step="", agent="", owner="", priority="", due="", updated="", source=hand):
            if due in ("—", "–", "-"):  # ô hạn để trống
                due = ""
            if due:
                try:
                    due = date.fromisoformat(due).isoformat()
                except ValueError:
                    warnings.append(f"{folder.name} · hạn sai {due}")
                    due = ""
            if not updated:
                updated = datetime.fromtimestamp(source.stat().st_mtime, VN).isoformat(timespec="minutes")
            items.append(dict(ticket=folder.name, step=step, state=state, task=task, agent=agent,
                              owner=owner, priority=priority.upper(), due=due, overdue=bool(due and due < today),
                              updated=updated, source=str(source.absolute())))

        if not hand.exists() and not any(folder.rglob("00-need-confirm.csv")):
            continue
        rows = []
        try:
            if hand.is_symlink():
                raise ValueError("HANDOFF là symlink")
            for line in hand.read_text(encoding="utf-8-sig").splitlines():
                if line.startswith("|"):
                    rows.append([v.strip() for v in line.strip().strip("|").split("|")])
        except ERRORS as exc:
            warnings.append(f"{folder.name} · {exc}")
        info = {r[0]:r[1] for r in rows if len(r)==2}
        steps = {r[0].split(".")[0]:r for r in rows if len(r)==4 and re.match(r"^\d+[ab]?\.",r[0])}
        active = set()
        for row in rows:
            if len(row) != 8 or row[0] == "Bước" or row[0].startswith("---"):
                continue
            step, state, priority, agent, owner, due, updated, task = row
            if state == "DONE" and not (step in steps and "⛔" in steps[step][2]):
                active.add(step)
                continue
            if state not in GROUPS or not task:
                warnings.append(f"{folder.name} · kiểm tra dòng công việc {step}")
                state = "CHECK"
            if step in steps and "⛔" in steps[step][2]:
                state = "WAIT"
            add(state,task,step,agent,owner,priority,due,updated)
            active.add(step)
        todo = info.get("Việc tiếp theo","")
        wait = info.get("Điểm đang chờ và người xử lý","")
        if wait.startswith("Chưa ghi"):
            wait = ""
        owner = wait.partition(":")[0] if ":" in wait else ""
        match = re.search(r"bước\s+(\d+[ab]?)\b",todo.lower())
        current = match[1] if match else ""
        for step, row in steps.items():
            if "⛔" in row[2] and step not in active:
                add("WAIT", (todo if current == step else row[0]) + " · " + (wait or row[3]), step,row[1],owner)
                active.add(step)
        if todo and current not in active and (current or not active):
            row = steps.get(current)
            state = "CHECK" if not row or "✅" in row[2] or wait else "READY"
            add(state,todo + (" · "+wait if wait else ""),current,row[1] if row and "✅" not in row[2] else "",owner)
        elif rows and not todo and not active:
            add("CHECK","Thiếu việc tiếp theo")
        links = re.findall(r"\]\(([^)]*00-need-confirm\.csv)\)",steps.get("1",[""])[-1])
        paths = [folder/link for link in links] if links else sorted(folder.rglob("00-need-confirm.csv"))
        seen = {}
        for path in paths:
            try:
                if path.resolve() != path.absolute() or not path.resolve().is_relative_to(folder.resolve()):
                    raise ValueError("Nguồn ngoài workspace")
                with path.open(encoding="utf-8-sig",newline="") as f:
                    reader = csv.DictReader(f, strict=True)
                    if not {"ID","Need Confirm"} <= set(reader.fieldnames or []):
                        raise ValueError("Thiếu ID hoặc Need Confirm")
                    for raw in reader:
                        r = {k:(v or "").strip() for k,v in raw.items() if k}
                        key = r["ID"]
                        if not key or not r["Need Confirm"] or None in raw:
                            warnings.append(f"{path}:{reader.line_num} · dòng lỗi")
                            continue
                        if key in seen and seen[key][0] != r:
                            warnings.append(f"{folder.name} · trùng ID {key}, cần đối soát")
                            r["Status"] = "CHECK"
                        seen[key] = r,path
            except ERRORS as exc:
                warnings.append(f"{path} · {exc}")
        for key,(r,path) in seen.items():
            state = r.get("Status","").upper()
            if state in ("RESOLVED","CANCELLED") and all(r.get(k) for k in ("Answer","Confirmed By","Decision Source")):
                continue
            group = "WAIT" if state=="OPEN" else "CHECK"
            priority = "P0" if r.get("Mức chặn")=="ALL" else r.get("Rủi ro","")
            add(group, r["Need Confirm"],key,owner=r.get("Owner",""),priority=priority,
                due=r.get("Due Date",""),source=path)
    items.sort(key=lambda t:(t["priority"] not in ("P0","RELEASE"), t["due"] or "9999", t["ticket"]))
    return dict(date=today, items=items, warnings=warnings)


def render(data):
    print("QC ·",data["date"],"· giờ Việt Nam · nguồn local")
    for warning in data["warnings"]:
        print("⚠",warning)
    if not data["items"]:
        print("Không có việc hiển thị.")
    for state,label in GROUPS.items():
        rows = [r for r in data["items"] if r["state"]==state]
        if not rows:
            continue
        print(f"\n## {label} ({len(rows)})\n")
        print("| Ticket | Bước/ID | Ưu tiên | Việc | Agent | Chờ ai | Hạn | Cập nhật |")
        print("|---|---|---|---|---|---|---|---|")
        for r in rows:
            task = " ".join(r["task"].split()).replace("|", " / ")
            due = ("Quá hạn " if r["overdue"] else "") + r["due"]
            print("| " + " | ".join(v or "—" for v in [
                f'[{r["ticket"]}]({r["source"]})',r["step"],r["priority"],task,r["agent"],
                r["owner"],due,r["updated"]]) + " |")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    data = collect(Path(__file__).resolve().parents[1]/"work")
    if args.json:
        print(json.dumps(data,ensure_ascii=False,indent=2))
    else:
        render(data)
