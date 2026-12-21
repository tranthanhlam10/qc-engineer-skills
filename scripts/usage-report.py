#!/usr/bin/env python3
"""Ghi một lượt từ JSON trên stdin hoặc xuất báo cáo JSON theo ticket."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import fcntl
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
# JSON là tập con của YAML 1.2. Giữ cấu hình đọc được với thư viện chuẩn.
POLICY = json.loads((ROOT / "config/quota-policy.yaml").read_text())
METRICS = ("input_tokens", "output_tokens", "cache_tokens", "duration_ms")
REQUIRED = {"time", "task_id", "run_id", "step", "skill", "agent", "provider", "result"}
OPTIONAL = {"recommended_model", "actual_model", "tier", "effort", "switch_reason",
            "usage_source", *METRICS}
SOURCES = {"cli", "dashboard", "usage_app", "api", "manual"}
WINDOW = {"window", "used_percent", "source", "measured_at", "reset_at"}


def check(condition):
    if not condition:
        raise ValueError("Metadata sai định dạng hoặc chứa trường ngoài danh sách cho phép")


def instant(value):
    check(isinstance(value, str))
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    check(dt.utcoffset() is not None)
    return dt


def normalize(raw):
    check(isinstance(raw, dict) and REQUIRED <= raw.keys() <= REQUIRED | OPTIONAL | {"quota"})
    row = dict.fromkeys(sorted(OPTIONAL))
    row.update(raw)
    instant(row["time"])
    for key in ("task_id", "run_id", "step", "skill", "recommended_model", "actual_model"):
        v = row[key]
        if v is None and key in OPTIONAL:
            continue
        check(isinstance(v, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}", v))
        check(not v.lower().startswith(("sk-", "ghp_", "eyj", "github_pat_")))
    check(row["agent"] in ("codex", "claude_code", "antigravity", "script"))
    check(row["provider"] in ("openai", "anthropic", "google", "local", "unknown"))
    check(row["result"] in ("accepted", "failed", "blocked", "rework", "pending"))
    check(row["tier"] in (None, "L0", "L1", "L2", "L3"))
    check(row["effort"] in (None, "low", "medium", "high", "xhigh", "max", "ultra", "persistent"))
    check(row["switch_reason"] in (None, "quota", "quality", "tools", "review", "risk", "retry", "other"))
    check(row["usage_source"] is None or row["usage_source"] in SOURCES)
    for key in METRICS:
        check(row[key] is None or (type(row[key]) is int and row[key] >= 0))
    if row["input_tokens"] is not None and row["cache_tokens"] is not None:
        check(row["cache_tokens"] <= row["input_tokens"])
    windows = row.setdefault("quota", None)
    if windows is not None:
        check(isinstance(windows, list))
        for q in windows:
            check(isinstance(q, dict) and q.keys() <= WINDOW)
            for key in WINDOW:
                q.setdefault(key, None)
            check(isinstance(q["window"], str) and re.fullmatch(r"[0-9]+[mhdw]|daily|weekly|monthly", q["window"]))
            check(q["source"] in SOURCES)
            measured = instant(q["measured_at"])
            check(q["reset_at"] is None or instant(q["reset_at"]) > measured)
            n = q["used_percent"]
            check(n is None or (type(n) in (int, float) and 0 <= n <= 100))
    return row


def unique(lines):
    rows = {}
    duplicates = 0
    for i, line in enumerate(lines, 1):
        try:
            row = normalize(json.loads(line))
            key = row["run_id"]
            if key in rows:
                check(rows[key] == row)
                duplicates += 1
            rows[key] = row
        except (ValueError, TypeError, KeyError):
            raise ValueError(f"Dòng {i} không hợp lệ hoặc run_id trùng khác nội dung") from None
    return rows, duplicates


def read_for_routing(lines, now):
    rows = {}
    samples = defaultdict(list)
    affected = set()
    warnings = []
    for number, line in enumerate(lines, 1):
        raw = None
        try:
            raw = json.loads(line)
            row = normalize(raw)
            previous = rows.get(row["run_id"])
            if previous is not None and previous != row:
                affected.add(previous["agent"])
                raise ValueError("run_id conflict")
            rows[row["run_id"]] = row
        except (ValueError, TypeError, KeyError):
            agent = raw.get("agent") if isinstance(raw, dict) else None
            affected.add(agent if isinstance(agent, str) else None)
            warnings.append(f"usage-log.jsonl dòng {number}: schema sai hoặc run_id xung đột.")
    latest = {}
    for row in rows.values():
        for window in row["quota"] or []:
            key = (row["agent"], row["provider"], window["window"])
            previous = latest.get(key)
            if previous is None or instant(window["measured_at"]) > instant(previous["measured_at"]):
                latest[key] = window
            elif instant(window["measured_at"]) == instant(previous["measured_at"]) and window != previous:
                affected.add(key[0])
                warnings.append(f"usage-log.jsonl có số đo quota xung đột cho {key[0]}.")
                samples[key[0]].extend([window, previous])
    for (agent, _, _), window in latest.items():
        samples[agent].append(window)
    return {a: quota(windows, now) for a, windows in samples.items()}, affected, warnings


def quota(windows, now):
    active = [q for q in windows if instant(q["measured_at"]) <= now and
              (not q["reset_at"] or instant(q["reset_at"]) > now)]
    used = max((q["used_percent"] for q in active if q["used_percent"] is not None), default=None)
    action = POLICY["unknown"] if used is None else next(
        t["action"] for t in reversed(POLICY["thresholds"]) if used >= t["min"])
    return dict(used_percent=used, action=action, windows=windows,
                incomplete=not active or len(active) != len(windows) or
                any(q["used_percent"] is None for q in active))


def report(lines, now):
    rows, duplicates = unique(lines)
    groups = defaultdict(list)
    latest = defaultdict(dict)
    for r in rows.values():
        scope = (r["agent"], r["provider"])
        groups[(r["task_id"], *scope)].append(r)
        windows = latest[scope]
        for q in r["quota"] or []:
            prev = windows.get(q["window"])
            if not prev or instant(q["measured_at"]) > instant(prev["measured_at"]):
                windows[q["window"]] = q
            elif instant(q["measured_at"]) == instant(prev["measured_at"]):
                check(prev == q)
    results = []
    for (task, agent, provider), batch in sorted(groups.items()):
        totals, missing = {}, {}
        for key in METRICS:
            values = [r[key] for r in batch if r[key] is not None]
            totals[key] = sum(values) if values else None
            missing[key] = len(batch) - len(values)
        # Chỉ cộng các lượt có đủ cả hai số đo. Cache đã nằm trong input.
        pairs = [r["input_tokens"] + r["output_tokens"] for r in batch
                 if r["input_tokens"] is not None and r["output_tokens"] is not None]
        totals["total_tokens"] = sum(pairs) if pairs else None
        missing["total_tokens"] = len(batch) - len(pairs)
        results.append(dict(task_id=task, agent=agent, provider=provider, runs=len(batch),
                            outcomes=Counter(r["result"] for r in batch),
                            measured_sums=totals, missing_runs=missing))
    return dict(runs=len(rows), duplicates=duplicates, groups=results,
                quota={f"{a}/{p}": quota(list(w.values()), now) for (a,p),w in latest.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ticket", required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--append", action="store_true", help="Đọc một JSON từ stdin")
    mode.add_argument("--append-min", action="store_true", help="Đọc metadata JSON tối giản từ stdin")
    args = parser.parse_args()
    ticket = args.ticket.upper()
    check(re.fullmatch(r"[A-Z][A-Z0-9_]*-[1-9][0-9]*", ticket))
    folder = ROOT / "work" / ticket
    path = folder / "usage-log.jsonl"
    check(path.resolve() == path and (folder / "HANDOFF.md").is_file())
    raw = json.load(sys.stdin) if args.append or args.append_min else None
    if args.append_min:
        check(isinstance(raw, dict))
        raw.setdefault("time", datetime.now().astimezone().isoformat())
        raw.setdefault("provider", "unknown")
    new = normalize(raw) if args.append or args.append_min else None
    with path.open("a+" if new else "r", encoding="utf-8") as log:
        fcntl.flock(log, fcntl.LOCK_EX if new else fcntl.LOCK_SH)
        log.seek(0)
        lines = log.readlines()
        if new and args.append_min:
            duplicate = False
            for line in lines:
                try:
                    old = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(old, dict) or old.get("run_id") != new["run_id"]:
                    continue
                previous = normalize(old)
                candidate = dict(new)
                candidate["time"] = previous["time"]
                check(previous == candidate)
                duplicate = True
            if not duplicate:
                if lines and not lines[-1].endswith("\n"):
                    log.write("\n")
                log.write(json.dumps(new, ensure_ascii=False) + "\n")
            data = {"appended": not duplicate}
        else:
            if new:
                lines.append(json.dumps(new, ensure_ascii=False))
            data = report(lines, datetime.now(timezone.utc))
            if new and data["runs"] > len(unique(lines[:-1])[0]):
                if len(lines) > 1 and not lines[-2].endswith("\n"):
                    log.write("\n")
                log.write(lines[-1] + "\n")
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, OverflowError):
        sys.exit("Kiểm tra ticket, file JSONL, metadata và run_id. Không in dữ liệu đầu vào.")
