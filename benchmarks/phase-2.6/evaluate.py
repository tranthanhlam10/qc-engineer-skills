"""Tổng hợp từng cặp đo đã chấm độc lập. Không tự sửa routing."""
import hashlib
import json
import sys
from pathlib import Path
from collections import defaultdict

root = Path(__file__).resolve().parent


def evaluate(rows):
    manifest = json.loads((root / "manifest.json").read_text())
    for case, sha in manifest.items():
        if hashlib.sha256((root / (case + ".txt")).read_bytes()).hexdigest() != sha:
            raise ValueError("Mẫu đã đổi")
    groups = defaultdict(list)
    seen = set()
    for row in rows:
        case = row["case"]
        if row["sha256"] != manifest[case] or not row["session"] or row["session"] in seen:
            raise ValueError("Sai phiên bản hoặc lặp phiên")
        seen.add(row["session"])
        key = tuple(row[k] for k in ("case","conditions","repeat","arm"))
        if key[-1] not in ("baseline","candidate"):
            raise ValueError("Sai nhánh")
        groups[key].append(row)
    pairs = []
    for case, conditions, repeat in sorted({k[:3] for k in groups}):
        pair = dict(case=case, conditions=conditions, repeat=repeat)
        for arm in ("baseline","candidate"):
            attempts = groups[case,conditions,repeat,arm]
            if not attempts:
                raise ValueError("Thiếu nhánh đối chứng")
            config = {tuple(a[k] for k in ("agent","provider","model","effort")) for a in attempts}
            if len(config) != 1 or not all(next(iter(config))):
                raise ValueError("Thiếu hoặc đổi cấu hình trong lượt thử lại")
            if any(type(a["accepted"]) != bool or type(a["critical"]) != bool for a in attempts) or any(a["accepted"] for a in attempts[:-1]):
                raise ValueError("Kiểm tra thứ tự chấm")
            def total(field):
                values = [a[field] for a in attempts]
                if all(type(v) == int and v >= 0 for v in values):
                    return sum(values)
                return None
            pair[arm] = dict(config=next(iter(config)), attempts=len(attempts),
                             first_pass=attempts[0]["accepted"], accepted=attempts[-1]["accepted"],
                             critical=any(a["critical"] for a in attempts),
                             **{k:total(k) for k in ("input_tokens","output_tokens","duration_ms")})
        pairs.append(pair)
    return dict(pairs=pairs, missing_cases=sorted(set(manifest)-{p["case"] for p in pairs}),
                decision="REVIEW_REQUIRED" if pairs else "INSUFFICIENT_DATA")


if __name__ == "__main__":
    print(json.dumps(evaluate([json.loads(line) for line in sys.stdin if line.strip()]), indent=2))
