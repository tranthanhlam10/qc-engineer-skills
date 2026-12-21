"""Render a QC requirements review without touching source documents."""
import argparse
import csv
import json
from pathlib import Path
import re

RISKS = ("HIGH", "MEDIUM", "LOW")
BLOCK = ("ALL", "PART", "NONE")
FIELDS = "id risk block ac fact question owner impact blocked test refs".split()
HEADERS = ["ID", "Rủi ro", "Mức chặn", "AC / mục", "Căn cứ", "Need Confirm",
           "Owner", "Tác động", "Phần bị chặn", "Có thể làm tiếp", "Nguồn"]


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def required(obj, names, where):
    check(isinstance(obj, dict), where)
    for name in names.split():
        check(isinstance(obj.get(name), str) and obj[name].strip(), f"{where} thiếu {name}")


def clean(text):
    return re.sub(r"[\W_]+", "", text.casefold())


def review(data):
    required(data, "ticket scope limits", "Review")
    check(type(data.get("partial")) is bool, "partial phải là boolean")
    sources = data.get("sources")
    check(isinstance(sources, dict) and sources, "Thiếu nguồn")
    for k, v in sources.items():
        check(k.strip() and isinstance(v, str) and v.strip(), "Nguồn trống")
    items = data.get("items")
    check(isinstance(items, list) and items, "Thiếu quyết định")
    seen = {k: set() for k in ("key", "id", "question")}
    pending = []
    for i, item in enumerate(items, 1):
        required(item, "id key ac state fact test", f"Mục {i}")
        uid, state = item["id"], item["state"]
        refs = item.get("refs")
        check(isinstance(refs, list) and refs and all(isinstance(k,str) and k in sources for k in refs),
              f"{uid} sai nguồn")
        check(state in ("GAP", "MISSING", "CONFIRMED", "OUT"), f"{uid} sai trạng thái")
        keys = ["id", "key"]
        if state in ("GAP", "MISSING"):
            required(item, "risk block question owner impact blocked", uid)
            check(item["risk"] in RISKS and item["block"] in BLOCK, f"{uid} sai mức")
            if state == "GAP":
                check(len({sources[k].strip() for k in refs}) >= 2, f"{uid} cần hai căn cứ")
            pending.append(item)
            keys.append("question")
        else:
            check(not item.get("question"), f"{uid} đã đóng nhưng còn câu hỏi")
        for key in keys:
            token = clean(item[key]) if key == "question" else item[key].strip().casefold()
            check(token and token not in seen[key], f"{uid} trùng hoặc thiếu {key}")
            seen[key].add(token)
    pending.sort(key=lambda x: (RISKS.index(x["risk"]), BLOCK.index(x["block"]), x["id"]))
    if any(x["block"] == "ALL" for x in pending):
        status = "Chưa thể thiết kế phần cốt lõi"
    elif data["partial"]:
        status = "Đánh giá sơ bộ, cần bổ sung nguồn hoặc phạm vi"
    elif not any(x["state"] == "CONFIRMED" for x in items):
        status = "Chưa có quy tắc đã chốt trong phạm vi"
    elif any(x["block"] == "PART" for x in pending):
        status = "Có thể thiết kế một phần"
    elif pending:
        status = "Có thể thiết kế, còn câu hỏi không chặn"
    else:
        status = "Đủ căn cứ thiết kế trong phạm vi đã rà"
    return status, pending


def safe(value):
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


def render(data, dest):
    status, pending = review(data)
    lines = ["# Review yêu cầu · " + data["ticket"], "", "## " + status, "",
             data["scope"], "", "**Giới hạn**  ", data["limits"], "",
             "Nguồn và phạm vi còn thiếu" if data["partial"] else "Đã rà phạm vi khai báo",
             "", f"**{len(pending)} câu hỏi** · " + " · ".join(
                 f"{risk} {sum(q['risk']==risk for q in pending)}" for risk in RISKS), ""]
    for label, group in [
        ("Có thể đưa vào test plan", [r for r in data["items"] if r["state"] == "CONFIRMED"]),
        ("Need Confirm theo rủi ro", pending),
        ("Ngoài phạm vi", [r for r in data["items"] if r["state"] == "OUT"])]:
        lines.extend(["## " + label, ""])
        if not group:
            lines.extend(["Không có mục nào được ghi nhận.", ""])
        for r in group:
            lines.extend([f"### {r['id']} · {r['ac']} · {r['state']}", "",
                          r["fact"], "", "Nguồn " + ", ".join(r["refs"]), ""])
            if r["state"] in ("MISSING","GAP"):
                lines.extend([f"**{r['risk']} · {r['owner']}**  ", r["question"], "",
                              "**Tác động**  ", r["impact"], "",
                              f"**Phần bị chặn · {r['block']}**  ", r["blocked"], ""])
            lines.extend(["**Hướng xử lý**  ",r["test"],""])
    lines.extend(["## Nguồn đã đọc",""])
    lines.extend(f"- {k} · {v}" for k,v in data["sources"].items())
    dest.mkdir(parents=True, exist_ok=False)
    (dest/"00-context.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    with (dest/"00-need-confirm.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEADERS + ['Status', 'Asked Date', 'Due Date', 'Answer', 'Confirmed By', 'Decision Source', 'Impacted TC'])
        for r in pending:
            refs = " | ".join(k+" · "+data["sources"][k] for k in r["refs"])
            w.writerow([safe(refs if k == "refs" else r[k]) for k in FIELDS] + ["Open"] + [""] * 6)
    return status


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("dest", type=Path)
    args = p.parse_args()
    try:
        print(render(json.loads(args.input.read_text(encoding="utf-8-sig")), args.dest))
    except (OSError, ValueError) as e:
        p.error(str(e))
