"""Validate the reviewer's conclusions and render Markdown + spreadsheet-safe CSV."""
import argparse
import csv
import json
from pathlib import Path

F = "id severity location issue source impact fix owner".split()
C = "ac variant source status tc assertion".split()
STATES = ["COVERED","PARTIAL","MISSING","UNKNOWN","OUT"]
LEVELS = ["BLOCKER","MAJOR","MINOR","NEED_CONFIRM"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(data):
    for k in ("scope","sources","limits","next_step"):
        require(isinstance(data.get(k),str) and data[k].strip(), k)
    for k in ("findings","coverage"):
        require(isinstance(data.get(k),list), k)
    require(type(data.get("complete")) is bool, "complete cần boolean")
    for items, fields, keys in [(data["findings"],F,["id"]), (data["coverage"],C,["ac","variant"])]:
        seen = set()
        for i,row in enumerate(items,1):
            for field in fields:
                require(isinstance(row.get(field),str) and row[field].strip(), f"Dòng {i} thiếu {field}")
            key = tuple(row[k].strip() for k in keys)
            require(key not in seen, f"Trùng {key}")
            seen.add(key)
    for row in data["findings"]:
        require(row["severity"] in LEVELS, row["id"])
    for row in data["coverage"]:
        require(row["status"] in STATES, row["ac"])
        if row["status"] in ("COVERED","PARTIAL"):
            require(all(row[k].strip().lower() not in ("-","?","n/a","unknown","tbd") for k in ("tc","assertion")),row["ac"])
    levels = {r["severity"] for r in data["findings"]}
    states = {r["status"] for r in data["coverage"]}
    if "BLOCKER" in levels:
        return "Bị chặn"
    if "MAJOR" in levels or states & {"PARTIAL","MISSING"}:
        return "Cần sửa"
    if not data["complete"] or not states - {"OUT"} or "UNKNOWN" in states or "NEED_CONFIRM" in levels:
        return "Cần xác nhận"
    return "Đạt trong phạm vi review" if not levels else "Đạt kèm góp ý nhỏ"


def safe(value):
    return "'" + value if value.lstrip().startswith(("=","+","-","@")) else value


def render(data, dest):
    gate = validate(data)
    findings = sorted(data["findings"],key=lambda r:LEVELS.index(r["severity"]))
    coverage = data["coverage"]
    lines = ["# Review thiết kế kiểm thử", "", "## " + gate, "", data["scope"], "",
             "**Nguồn**  ", data["sources"], "", "**Giới hạn**  ", data["limits"], "",
             "**Bước tiếp theo**  ", data["next_step"], "", "## Phạm vi bao phủ", ""]
    lines += ["Đếm theo từng cặp AC và biến thể.", "",
              " · ".join(f"{s} {sum(r['status']==s for r in coverage)}" for s in STATES)
              if coverage else "Chưa đủ cơ sở lập ma trận.", "", "## Phát hiện", ""]
    if not findings:
        lines.append("Chưa phát hiện lỗi trong phần đã xem.")
    for r in findings:
        lines += ["### {id} · {severity} · {location}".format(**r),"",r["issue"],"",
                  "**Tác động**  ",r["impact"],"","**Đề xuất · "+r["owner"]+"**  ",r["fix"],"",
                  "**Căn cứ**  ",r["source"],""]
    dest.mkdir(parents=True,exist_ok=False)
    for filename,fields,rows in [("02-findings.csv",F,findings),("02-coverage.csv",C,coverage)]:
        with (dest/filename).open("w",encoding="utf-8-sig",newline="") as stream:
            w=csv.writer(stream)
            w.writerow(fields)
            w.writerows([safe(row[k]) for k in fields] for row in rows)
    (dest/"02-review.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    print(gate)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("review",type=Path)
    p.add_argument("new_directory",type=Path)
    args=p.parse_args()
    try:
        render(json.loads(args.review.read_text(encoding="utf-8-sig")),args.new_directory)
    except (OSError,ValueError,TypeError,AttributeError) as e:
        p.error(str(e))
