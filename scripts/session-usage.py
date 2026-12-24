#!/usr/bin/env python3
"""Đo token và thời gian từng phiên agent từ file phiên trên máy.

Chỉ lấy số token, model, thời điểm và mã ticket. Không in, không lưu nội dung chat.
"""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
IDLE_SECONDS = 300       # nghỉ lâu hơn mức này không tính là thời gian làm việc
LARGE_CONTEXT = 100_000  # context trung bình mỗi lượt gọi, vượt thì nên mở phiên mới
RELOAD_TOKENS = 50_000   # input không có cache trong một lượt, coi như đọc lại cả phiên
TARGET_CONTEXT = 60_000  # mức giả định khi ước tính phần tiết kiệm
MAIN_TICKET_SHARE = 0.8  # tỷ lệ nhắc tới để coi phiên thuộc về một ticket


def rows(path):
    with path.open(encoding="utf-8", errors="ignore") as stream:
        for raw in stream:
            try:
                row = json.loads(raw)
            except ValueError:
                continue  # dòng cuối có thể đang được ghi dở
            if isinstance(row, dict):
                yield row, raw


def when(value):
    try:
        moment = datetime.fromisoformat(re.sub(r"\.\d+", "", str(value)).replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment if moment.tzinfo else None


def read_claude(path):
    for row, raw in rows(path):
        message = row.get("message") if isinstance(row.get("message"), dict) else {}
        use, call = message.get("usage"), None
        if isinstance(use, dict) and message.get("model") != "<synthetic>":
            # Input của Claude chưa gồm cache. Một lượt gọi nằm ở nhiều dòng cùng requestId.
            cache = use.get("cache_read_input_tokens") or 0
            fresh = (use.get("input_tokens") or 0) + (use.get("cache_creation_input_tokens") or 0)
            call = dict(key=row.get("requestId") or message.get("id"), model=message.get("model"),
                        input=fresh + cache, cache=cache, output=use.get("output_tokens") or 0)
        yield when(row.get("timestamp")), raw, call


def read_codex(path):
    model, total, count = None, None, 0
    for row, raw in rows(path):
        body = row.get("payload") if isinstance(row.get("payload"), dict) else {}
        call = None
        if row.get("type") == "turn_context":
            model = "/".join(v for v in (body.get("model"), body.get("effort")) if v)
        elif body.get("type") == "token_count" and isinstance(body.get("info"), dict):
            # Sự kiện ghi lặp giữ nguyên tổng tích lũy. Input của Codex đã gồm cache.
            if body["info"].get("total_token_usage") != total:
                total, count = body["info"].get("total_token_usage"), count + 1
                use = body["info"].get("last_token_usage") or {}
                call = dict(key=count, model=model, input=use.get("input_tokens") or 0,
                            cache=use.get("cached_input_tokens") or 0, output=use.get("output_tokens") or 0)
        yield when(row.get("timestamp")), raw, call


def read_antigravity(path):
    for row, raw in rows(path):
        call = None
        if row.get("input_tokens") is not None:
            # Cache thường lớn hơn input nên hai số được ghi tách rời.
            cache = row.get("cache_read_tokens") or 0
            call = dict(key=(row.get("step_index"), row.get("created_at")), model=row.get("model"),
                        input=row["input_tokens"] + cache, cache=cache, output=row.get("output_tokens") or 0)
        yield when(row.get("created_at")), raw, call


# Thêm agent mới bằng một dòng: thư mục gốc, mẫu file, vị trí mã phiên, hàm đọc.
SOURCES = {
    "claude_code": (".claude/projects", "*/**/*.jsonl", lambda p: p.parts[1], read_claude),
    "codex": (".codex/sessions", "**/rollout-*.jsonl", lambda p: p.stem[28:], read_codex),
    "antigravity": (".gemini", "antigravity*/brain/*/.system_generated/logs/transcript.jsonl",
                    lambda p: p.parts[2], read_antigravity),
}


def reloads(calls):
    """Đếm lượt phải đọc lại cả phiên vì mất cache, tách theo nguyên nhân."""
    reasons = Counter()
    for before, now in zip(calls, calls[1:]):
        if now["input"] - now["cache"] < RELOAD_TOKENS:
            continue
        idle = (now["time"] - before["time"]).total_seconds() > IDLE_SECONDS
        reasons["đổi model" if now["model"] != before["model"] else "nghỉ lâu" if idle else "khác"] += 1
    return reasons


def scan(home, since, tickets, agents, everything=False):
    find = re.compile(rf"(?<![A-Z0-9-])({'|'.join(map(re.escape, tickets))})(?!\d)") if tickets else None
    sessions = {}
    for agent in agents:
        base, pattern, name, read = SOURCES[agent]
        for path in sorted((home / base).glob(pattern)):
            if path.stat().st_mtime < since.timestamp():
                continue
            sid = name(path.relative_to(home / base)).removesuffix(".jsonl")
            item = sessions.setdefault((agent, sid), dict(times=[], calls=[], tickets=Counter(),
                                                          reloads=Counter(), related=False))
            calls = {}
            for moment, raw, call in read(path):
                if not moment or moment < since:
                    continue
                item["times"].append(moment)
                item["related"] |= "qc-engineer-skills" in raw
                if find:
                    item["tickets"].update(set(find.findall(raw)))
                if call:
                    calls[call.pop("key")] = dict(call, time=moment)
            stream = sorted(calls.values(), key=lambda c: c["time"])
            item["calls"] += stream
            item["reloads"] += reloads(stream)
    return [describe(agent, sid, s) for (agent, sid), s in sessions.items()
            if s["calls"] and (everything or s["related"] or s["tickets"])]


def describe(agent, sid, s):
    calls, times = s["calls"], sorted(s["times"])
    size = [c["input"] for c in calls]
    top = s["tickets"].most_common()
    sure = bool(top) and top[0][1] >= MAIN_TICKET_SHARE * sum(n for _, n in top)
    average = round(sum(size) / len(calls))
    warnings = []
    if average > LARGE_CONTEXT:
        warnings.append("context lớn, nên mở phiên mới")
    if len(top) > 1 and not sure:
        warnings.append(f"gộp {len(top)} ticket")
    if sum(s["reloads"].values()) > 2:
        detail = ", ".join(f"{k} {n}" for k, n in s["reloads"].most_common())
        warnings.append(f"đọc lại cả phiên {sum(s['reloads'].values())} lần ({detail})")
    models = Counter()
    for c in calls:
        models[c["model"] or "không rõ"] += c["input"] + c["output"]
    gaps = ((b - a).total_seconds() for a, b in zip(times, times[1:]))
    return dict(agent=agent, session=sid, start=times[0].isoformat(), end=times[-1].isoformat(),
                ticket=top[0][0] if sure else None, tickets=[t for t, _ in top], models=dict(models.most_common()),
                calls=len(calls), avg_context=average, max_context=max(size), input_tokens=sum(size),
                cache_tokens=sum(c["cache"] for c in calls), output_tokens=sum(c["output"] for c in calls),
                capped_input=sum(min(n, TARGET_CONTEXT) for n in size),
                active_minutes=round(sum(g for g in gaps if g <= IDLE_SECONDS) / 60), warnings=warnings)


def short(n):
    return f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n / 1e3:.0f}k" if n >= 1e3 else str(n)


def planned_models():
    """Model có trong bảng phân công, để biết thực tế có dùng đúng kế hoạch không."""
    matrix = ROOT / "rules/model-matrix.md"
    return set(re.findall(r"`((?:claude|gemini|gpt)-[\w.-]+)`", matrix.read_text())) if matrix.is_file() else set()


def render(sessions, days, top):
    total = sum(s["input_tokens"] for s in sessions)
    print(f"Token {days} ngày gần đây · {len(sessions)} phiên · input {short(total)} (gồm cache) · "
          f"output {short(sum(s['output_tokens'] for s in sessions))}")
    if not sessions:
        return
    print("\n| Agent | Phiên | Ticket | Lượt gọi | Context TB | Input | Không cache | Output | Phút | Cảnh báo |")
    print("|---|---|---|---:|---:|---:|---:|---:|---:|---|")
    for s in sessions[:top]:
        ticket = s["ticket"] or ", ".join(s["tickets"][:3]) or "—"
        print(f"| {s['agent']} | {s['session'][:8]} | {ticket} | {s['calls']} | {short(s['avg_context'])} | "
              f"{short(s['input_tokens'])} | {short(s['input_tokens'] - s['cache_tokens'])} | "
              f"{short(s['output_tokens'])} | {s['active_minutes']} | {'; '.join(s['warnings']) or '—'} |")
    models = Counter()
    for s in sessions:
        for model, tokens in s["models"].items():
            models[s["agent"], model] += tokens
    planned, used = planned_models(), sum(models.values())
    print("\n| Agent | Model | Tỷ trọng token | Có trong bảng phân công |\n|---|---|---:|---|")
    for (agent, model), tokens in models.most_common(8):
        print(f"| {agent} | {model} | {tokens / used:.0%} | {'có' if model.split('/')[0] in planned else 'không'} |")
    outside = sum(n for (_, model), n in models.items() if model.split("/")[0] not in planned)
    print(f"\nModel ngoài bảng phân công chiếm {outside / used:.0%} token.")
    saved = 1 - sum(s["capped_input"] for s in sessions) / total if total else 0
    if saved >= 0.1:
        print(f"Ước tính: nếu mỗi lượt gọi giữ dưới {short(TARGET_CONTEXT)} context, input (gồm cache) giảm khoảng {saved:.0%}.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--days", type=int, default=7, help="Số ngày gần đây, mặc định 7")
    p.add_argument("--agent", choices=SOURCES, action="append")
    p.add_argument("--ticket", type=str.upper, help="Chỉ hiện phiên có nhắc tới ticket này")
    p.add_argument("--top", type=int, default=10, help="Số phiên tốn nhất cần hiện")
    p.add_argument("--all", action="store_true", help="Gồm cả phiên không liên quan bộ QC")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    if a.days < 1:
        p.error("--days phải từ 1")
    tickets = {d.name for d in (ROOT / "work").glob("*-*") if d.is_dir() and re.fullmatch(r"[A-Z][A-Z0-9_]*-\d+", d.name)}
    if a.ticket:
        tickets.add(a.ticket)
    since = datetime.now(timezone.utc) - timedelta(days=a.days)
    sessions = scan(Path.home(), since, sorted(tickets), a.agent or list(SOURCES), a.all)
    if a.ticket:
        sessions = [s for s in sessions if a.ticket in s["tickets"]]
    sessions.sort(key=lambda s: -s["input_tokens"])
    if a.json:
        print(json.dumps(sessions, ensure_ascii=False, indent=2))
    else:
        render(sessions, a.days, a.top)


if __name__ == "__main__":
    main()
