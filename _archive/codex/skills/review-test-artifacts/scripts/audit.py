"""Read local TC exports. Emit positions and candidates, never execution data."""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
import re

FIELDS = ["TEST CASE ID", "MODULE/FEATURE", "TEST NAME", "PRE-CONDITION",
          "TEST STEPS", "TEST DATA", "EXPECTED RESULT"]


def norm(value):
    return re.sub(r"[\W_]+", "", str(value)).lower()


def grid(path):
    raw = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".json":
        data = json.loads(raw)
        if isinstance(data, dict):
            data = data.get("result", data)
        if isinstance(data, dict) and "valueRanges" in data:
            if len(data["valueRanges"]) != 1:
                raise ValueError("Chỉ nhận một vùng liên tục mỗi lần.")
            data = data["valueRanges"][0]
        start = 1
        if isinstance(data, dict):
            m = re.search(r"[A-Za-z]+(\d+)", data.get("range", "").split("!")[-1])
            start = int(m[1]) if m else 1
            data = data["values"]
        if not all(isinstance(row, list) for row in data):
            raise ValueError("Cần mảng 2 chiều.")
        return list(enumerate(data, start))
    if path.suffix.lower() == ".md":
        lines = raw.splitlines()
        if any(re.match(r"^##\s+TC_", line) for line in lines):
            heads = list(re.finditer(r"^##\s+(TC_[\w-]+)\s*[-–—:]*\s*([^\n]*)", raw, re.M))
            rows = [(0, FIELDS)]
            for i, h in enumerate(heads):
                part = raw[h.end():heads[i+1].start() if i+1 < len(heads) else None]
                chunks = re.split(r"^\*\*([^*\n]+?):?\*\*\s*", part, flags=re.M)
                meta = {norm(k): v.strip() for k, v in zip(chunks[1::2], chunks[2::2])}
                rows.append((raw.count("\n", 0, h.start())+1,
                             [h[1], meta.get("module",""), h[2], meta.get("điềukiện",""),
                              meta.get("cácbước",""), meta.get("testdata",""), meta.get("expectedresult","")]))
            return rows
        return [(i, [v.strip().replace(r"\|", "|") for v in re.split(r"(?<!\\)\|", s.strip().strip("|"))])
                for i, s in enumerate(lines, 1) if "|" in s and not re.fullmatch(r"[\s|:-]+", s)]
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(enumerate(csv.reader(f, delimiter="\t" if path.suffix == ".tsv" else ","), 1))


def features(rows):
    active = False
    col = None
    items = []
    for _, row in rows:
        labels = [norm(x) for x in row]
        if "featuredetails" in labels:
            active = True
        elif active and "feature" in labels:
            col = labels.index("feature")
        elif col is not None and len(row) > col:
            name = str(row[col])
            if norm(name) in {"docs","docname","documents","summary"}:
                break
            if name.strip():
                items.append(name)
    if not items:
        raise ValueError("Không tìm thấy FEATURE DETAILS / FEATURE. Đối chiếu OverView thủ công.")
    return items


def audit(rows, overview=None):
    keys = list(map(norm, FIELDS))
    ids, modules, signatures = defaultdict(list), defaultdict(list), defaultdict(list)
    alerts, seen, columns = [], [], None
    for loc, values in rows:
        row = [str(v) if v is not None else "" for v in values]
        labels = list(map(norm, row))
        if len(set(keys).intersection(labels)) >= 5:
            missing = [f for f,k in zip(FIELDS,keys) if labels.count(k) != 1]
            if missing:
                raise ValueError(f"Dòng {loc} thiếu hoặc trùng cột {missing}")
            columns = [labels.index(k) for k in keys]
            if columns != list(range(columns[0], columns[0]+7)):
                alerts.append([loc, "COLUMN_ORDER"])
            continue
        if columns is None:
            continue
        vals = [row[c] if c < len(row) else "" for c in columns]
        if not any(x.strip() for x in vals):
            continue
        tc, module, name, pre, steps, data, expected = vals
        seen.append([loc,tc])
        if tc.strip():
            ids[tc.strip().casefold()].append(loc)
        if module.strip():
            modules[module].append(loc)
        for f, value in zip(FIELDS, vals):
            if not value.strip() or value.strip() == "#REF!":
                alerts.append([loc,"CHECK_FIELD",f])
        if tc and not re.fullmatch(r"TC_[\w-]+_\d{3,}",tc):
            alerts.append([loc,"CHECK_ID"])
        if not re.match(r"^\[(High|Medium|Low)\]\s*\[(Positive|Negative|Edge)\]",name,re.I):
            alerts.append([loc,"CHECK_NAME"])
        if norm(expected) in {"ok","thànhcông","đúng","đúngyêucầu","hoạtđộngbìnhthường","success","pass"}:
            alerts.append([loc,"VAGUE_EXPECTED"])
        if re.search(r"need\s*confirm", " ".join(vals), re.I):
            alerts.append([loc,"NEED_CONFIRM"])
        if all(x.strip() for x in [module,steps,expected]):
            signatures[tuple(x.strip() for x in [module,pre,steps,data,expected])].append(loc)
    if not seen:
        raise ValueError("Không tìm thấy TC dưới tiêu đề 7 cột. Kiểm tra phạm vi hoặc định dạng.")
    out = dict(rows=len(seen), unique_ids=len(ids), locations=seen, modules=len(modules),
               duplicate_ids=[v for v in ids.values() if len(v)>1],
               identical_candidates=[v for v in signatures.values() if len(v)>1], flags=alerts)
    if overview is not None:
        out.update(module_mismatch={k:v for k,v in modules.items() if k not in overview},
                   overview_only=sorted(set(overview)-set(modules)))
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tc",type=Path)
    parser.add_argument("--overview",type=Path)
    args = parser.parse_args()
    try:
        result = audit(grid(args.tc), features(grid(args.overview)) if args.overview else None)
    except (KeyError, ValueError, OSError, csv.Error) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))
