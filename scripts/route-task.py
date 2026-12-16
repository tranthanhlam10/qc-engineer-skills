#!/usr/bin/env python3
"""Đề xuất xử lý một bước QC. Chỉ đọc file cục bộ."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
USAGE = runpy.run_path(str(ROOT / "scripts/usage-report.py"))
POLICY = USAGE["POLICY"]
# Bước yêu cầu và các hàng nguồn trong bảng tiến độ.
STEPS = {
    "review-requirements": ("1", ["1"]),
    "write-test-plan": ("2", ["1", "2"]),
    "write-test-cases": ("3", ["1", "2", "3"]),
    "review-test-artifacts": ("3b", ["1", "2", "3"]),
    "test-data-generator": ("4", ["1", "3", "4"]),
    "execute-testcases": ("5a", ["3", "4", "5a"]),
    "test-ui": ("5b", ["3", "4", "5b"]),
    "generate-jira-bugs": ("6", ["3", "5a", "5b", "6"]),
}


def yaml_file(name):
    raw = (ROOT / "config" / name).read_text()
    try:
        import yaml
    except ImportError:
        return json.loads(subprocess.check_output(
            ["ruby", "-ryaml", "-rjson", "-e", "puts JSON.generate(YAML.safe_load(STDIN.read))"],
            input=raw, text=True))
    return yaml.safe_load(raw)


def args_for(argv):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ticket", required=True, type=str.upper)
    p.add_argument("--skill", required=True, choices=STEPS)
    p.add_argument("--complexity", choices=["low", "medium", "high"])
    p.add_argument("--stage", help="Tên công đoạn trong config/skill-routing.yaml")
    p.add_argument("--risk", action="append", default=[], help="Mã rủi ro trong cấu hình")
    p.add_argument("--quota", action="append", default=[], metavar="AGENT=PERCENT")
    p.add_argument("--exclude", action="append", default=[], metavar="AGENT")
    p.add_argument("--require-mcp", action="append", default=[], metavar="SERVER")
    p.add_argument("--verified-mcp", action="append", default=[], metavar="AGENT=SERVER")
    p.add_argument("--browser", action="append", default=[], metavar="AGENT",
                   help="Đã xác minh browser và phiên đúng vai trò")
    p.add_argument("--environment", choices=["testing", "staging"])
    p.add_argument("--build-ready", action="store_true", help="Đã xác minh URL và build")
    a = p.parse_args(argv)
    if not re.fullmatch(r"[A-Z][A-Z0-9_]*-[1-9][0-9]*", a.ticket):
        p.error("Mã ticket không hợp lệ")
    return a


def local(folder, name):
    path = folder / name
    return path.resolve() == path and path.is_relative_to(folder) and path.is_file()


def context(folder, step, inputs, out):
    if not local(folder, "HANDOFF.md"):
        out["missing"].append("Thiếu HANDOFF.md trong ticket")
        return
    text = (folder / "HANDOFF.md").read_text()
    out["context_files"].append("HANDOFF.md")
    rows = {}
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) != 4:
            continue
        match = re.match(r"^(\d+[ab]?)\.", cells[0])
        if match:
            rows[match[1]] = cells
    todo = re.search(r"(?mi)^\|\s*Việc tiếp theo\s*\|([^|]+)", text)
    current = re.findall(r"bước\s+(\d+[ab]?)\b", todo[1].lower()) if todo else []
    out["current_steps"] = current
    if not current:
        out["warnings"].append("Chưa xác định được bước hiện tại. Kiểm tra HANDOFF.")
    elif step not in current:
        out["warnings"].append(f"Yêu cầu bước {step} khác bước hiện tại {', '.join(current)}. Xác nhận phạm vi rà lại.")
    if step not in rows:
        out["missing"].append(f"Thiếu hàng tiến độ {step}")
    elif "⛔" in rows[step][2]:
        out["missing"].append(f"HANDOFF đang chặn bước {step}. Kiểm tra điểm chờ trước khi mở lại.")
    for key in inputs:
        if key not in rows:
            out["missing"].append(f"Thiếu nguồn bước {key}")
            continue
        row = rows[key]
        if "➖" in row[2] or ("⬜" in row[2] and key == step):
            continue
        links = re.findall(r"\]\(([^)]+)\)", row[3])
        if not links:
            out["missing"].append(f"Xác minh nguồn bước {key}")
        for name in links:
            if name.startswith(("https://", "http://")):
                out["missing"].append(f"Xác minh liên kết ngoài bước {key} qua MCP")
            elif not local(folder, name):
                out["missing"].append(f"Thiếu file hoặc đường dẫn không an toàn ở bước {key}: {name}")
            elif name not in out["context_files"]:
                out["context_files"].append(name)
    if step in ("1", "2", "3", "3b") and local(folder, "acceptance/sources.md"):
        out["context_files"].append("acceptance/sources.md")


def quotas(folder, overrides, agents):
    samples = {}
    if local(folder, "usage-log.jsonl"):
        with (folder / "usage-log.jsonl").open() as f:
            samples = USAGE["report"](f, datetime.now(timezone.utc))["quota"]
    values = {a: [] for a in agents}
    for key, sample in samples.items():
        agent = key.split("/")[0]
        if agent in values and sample["used_percent"] is not None:
            values[agent].append(sample["used_percent"])
    manual = {}
    for entry in overrides:
        agent, value = entry.split("=")
        if agent not in agents or not 0 <= float(value) <= 100:
            raise ValueError("Quota không hợp lệ")
        manual.setdefault(agent, []).append(float(value))
    result = {}
    for agent in agents:
        used = max(manual.get(agent, values[agent]), default=None)
        action = POLICY["unknown"] if used is None else next(
            t["action"] for t in reversed(POLICY["thresholds"]) if used >= t["min"])
        result[agent] = dict(used_percent=used, action=action,
                             source="manual" if agent in manual else "usage-log" if used is not None else None)
    return result


def route(a, folder, config, agents):
    skill = config["skills"][a.skill]
    step, inputs = STEPS[a.skill]
    escalation = config["policy"]["escalation"]
    if set(a.risk) - set(skill["escalate_if_any"] + escalation["any_global"]):
        raise ValueError("Mã rủi ro không thuộc skill")
    tier = skill["stages"][a.stage] if a.stage else skill["default_tier"]
    if a.complexity == "medium" and tier == "L1":
        tier = "L2"
    if a.complexity == "high" or a.risk:
        tier = escalation["tier"]
    out = dict(status="BLOCKED", step=step, recommended_agent=None, fallback_agent=None,
               model_tier=tier, model_id=None, context_files=[], missing=[], warnings=[],
               reason="", excluded={}, checks=skill["checks"])
    context(folder, step, inputs, out)
    if tier == "L0":
        if a.require_mcp:
            out["missing"].append("L0 chỉ áp dụng cho script độc lập, tách thao tác MCP.")
        out["status"] = "BLOCKED" if out["missing"] else "SCRIPT_ONLY"
        out["reason"] = "Kiểm tra điều kiện còn thiếu." if out["missing"] else "Dùng script độc lập, không gọi model."
        return out
    ui = step == "5b" and a.stage != "compare_evidence"
    if ui and not (a.environment and a.build_ready):
        out["missing"].append("Thiếu xác nhận môi trường, URL hoặc build UI.")
    if step == "5a" and a.stage != "analyze_discrepancy":
        if a.ticket != "YNMPECA-9432" or a.environment != "testing":
            out["missing"].append("Hợp đồng chạy backend chỉ áp dụng YNMPECA-9432 trên testing.")
        if not a.require_mcp:
            out["missing"].append("Xác định MCP bắt buộc theo flow backend.")
    if "uncertain_write_impact" in a.risk:
        out["missing"].append("Xác minh kết quả lần ghi trước bằng thao tác chỉ đọc.")
    if (set(a.browser + a.exclude) - agents.keys()):
        raise ValueError("Agent không hợp lệ")
    pair = [skill["primary_agent"], skill["fallback_agent"]]
    quota = quotas(folder, a.quota, agents)
    out["quota"] = {name: quota[name] for name in pair}
    eligible = []
    for name in pair:
        reasons = []
        if name in a.exclude:
            reasons.append("Phiên không khả dụng")
        if ui and name not in a.browser:
            reasons.append("Thiếu browser hoặc phiên đăng nhập đúng vai trò")
        installed = {m.replace("-", "_") for group, servers in agents[name]["mcp"].items()
                     if group != "disabled" for m in servers}
        for m in a.require_mcp:
            if m.replace("-", "_") not in installed:
                reasons.append(f"Thiếu MCP {m}")
            elif f"{name}={m}" not in a.verified_mcp:
                reasons.append(f"Chưa xác minh quyền MCP {m}")
        if quota[name]["action"] == "exhausted":
            reasons.append("Đã hết quota")
        if reasons:
            out["excluded"][name] = reasons
        else:
            eligible.append(name)
    if not eligible:
        out["missing"].append("Không có agent đủ điều kiện. Xem excluded.")
    if out["missing"]:
        out["reason"] = "Chưa đủ điều kiện. Chỉ tiếp tục phần độc lập."
        return out
    verified = {n: next((m["id"] for m in agents[n]["models"]
                         if m["tier"] == tier and m["smoke_test"] == "passed"), None)
                for n in eligible}
    # Không chuyển chỉ vì chưa đo được quota của một bên.
    if len(eligible) == 2:
        p, f = (quota[n]["action"] for n in eligible)
        if verified[eligible[1]] and not verified[eligible[0]]:
            eligible.reverse()
        elif (bool(verified[eligible[1]]) == bool(verified[eligible[0]]) and
              p in ("reserve", "consider_fallback") and f in ("normal", "economize")):
            eligible.reverse()
    chosen = eligible[0]
    out.update(recommended_agent=chosen, fallback_agent=next(iter(eligible[1:]), None))
    reason = "Agent chính theo skill" if chosen == pair[0] else "Dự phòng do điều kiện hoặc quota của agent chính"
    if chosen != pair[0]:
        out["warnings"].append("Kiểm tra quota dùng chung và chi phí đọc lại trước khi chuyển.")
    if quota[chosen]["action"] == "unknown":
        out["warnings"].append(POLICY["unknown_guidance"])
    else:
        out["warnings"].append(next(t["guidance"] for t in POLICY["thresholds"]
                                    if t["action"] == quota[chosen]["action"]))
    detail = ", ".join(a.risk) or ("Độ phức tạp cao" if a.complexity == "high" else
                                   a.stage or "Cấp mặc định theo skill")
    out["reason"] = f"{reason}. {detail} → {tier}."
    if verified[chosen]:
        out.update(model_id=verified[chosen], status="RECOMMENDED")
    else:
        out.update(status="NEEDS_VERIFICATION")
        out["missing"].append(f"Xác minh model {tier} khả dụng và đạt benchmark trước khi chạy.")
    return out


if __name__ == "__main__":
    args = args_for(sys.argv[1:])
    try:
        result = route(args, ROOT / "work" / args.ticket, yaml_file("skill-routing.yaml"),
                       yaml_file("models.yaml")["agents"])
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        sys.exit(f"Không thể đề xuất. Kiểm tra cấu hình, tham số và nhật ký ({type(exc).__name__}).")
