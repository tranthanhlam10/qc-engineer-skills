#!/usr/bin/env python3
"""Đề xuất xử lý một bước QC. Chỉ đọc file cục bộ."""
import argparse
import hashlib
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
USAGE = runpy.run_path(str(ROOT / "scripts/usage-report.py"))
RESULTS = runpy.run_path(str(ROOT / "scripts/qc_results.py"))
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
    "generate-qa-signoff-report": ("7", []),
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
    p.add_argument("--profile", choices=["lite","standard","full"])
    p.add_argument("--skill", choices=STEPS)
    p.add_argument("--mode", choices=["standalone", "resume", "full", "retest"])
    p.add_argument("--step", "--start-step", dest="step")
    p.add_argument("--end-step")
    p.add_argument("--source", action="append", default=[], help="ID trong source-index.json")
    p.add_argument("--input", action="append", default=[], help="Đầu vào đã xác minh KEY=VALUE")
    p.add_argument("--run", "--run-id", dest="run_id")
    p.add_argument("--build")
    p.add_argument("--case-id", action="append", default=[])
    p.add_argument("--priority", action="append", default=[])
    p.add_argument("--status", action="append", default=[])
    p.add_argument("--need-confirm", help="Quyết định nghiệp vụ còn thiếu")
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
    if a.step and a.skill and STEPS[a.skill][0] != a.step:
        p.error("Bước và skill không khớp")
    if a.profile and not a.mode:
        a.mode = "standalone" if a.step or a.skill else "full"
    if not a.skill and not a.step and a.mode not in ("full", "resume"):
        p.error("Cần --step hoặc --skill")
    if a.skill == "generate-qa-signoff-report" and not a.mode:
        a.mode = "standalone"
    if a.step or a.end_step or a.source or a.input or a.run_id or a.build or a.case_id or a.priority or a.status or a.need_confirm:
        a.mode = a.mode or "standalone"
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


def quotas(folder, overrides, agents, warnings):
    samples, affected = {}, set()
    if local(folder, "usage-log.jsonl"):
        try:
            with (folder / "usage-log.jsonl").open(errors="surrogateescape") as log:
                samples, affected, errors = USAGE["read_for_routing"](log, datetime.now(timezone.utc))
            warnings.extend(errors)
        except OSError:
            warnings.append("Không đọc được usage-log.jsonl. Quota chưa rõ.")
    values = {}
    for agent in agents:
        used = samples.get(agent, {}).get("used_percent")
        if (None in affected or agent in affected or affected - agents.keys()) and used != 100:
            used = None
        values[agent] = [] if used is None else [used]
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


def backend_contract(a, folder, config, out):
    local_name = "backend-runbook.md"
    reference = config.get("backend_runbooks", {}).get(a.ticket)
    path = folder / local_name
    if local(folder, local_name):
        out["context_files"].append(local_name)
    elif reference and not path.exists() and not path.is_symlink():
        path = ROOT / reference
        if not local(ROOT, reference):
            out["missing"].append("Không đọc được runbook backend dùng chung.")
            return
        out["repo_context_files"] = [reference]
    else:
        out["missing"].append("Thiếu backend-runbook.md hợp lệ cho flow.")
        return
    fields = dict(re.findall(r"(?m)^([a-z_]+):[ \t]*(\S.*)$", path.read_text(encoding="utf-8")))
    required = {"ticket", "version", "environment", "flow", "cases", "expected", "owned_data",
                "mcp", "permissions", "dry_run", "writes", "verification", "cleanup"}
    if not required <= fields.keys() or any(fields.get(key, "").strip().lower() in
                                       {"", "todo", "tbd", "unknown", "n/a"} for key in required):
        out["missing"].append("Runbook backend thiếu thông tin bắt buộc. Xem skills/execute-testcases/references/runbook-format.md.")
        return
    if fields["ticket"] != a.ticket or not a.environment or fields["environment"] != a.environment:
        out["missing"].append("Ticket hoặc môi trường không khớp hợp đồng backend.")
    servers = [name.strip() for name in fields["mcp"].split(",")]
    if any(not re.fullmatch(r"[a-zA-Z0-9_-]+", name) for name in servers):
        out["missing"].append("Danh sách MCP trong runbook không hợp lệ.")
    else:
        a.require_mcp = list(dict.fromkeys(a.require_mcp + servers))


def plan(a, folder, config, agents):
    steps = yaml_file("step-dependencies.yaml")["steps"]
    order = list(steps)
    start = a.step or (STEPS[a.skill][0] if a.skill else None)
    if not start and a.mode == "resume":
        if local(folder, "HANDOFF.md"):
            match = re.search(r"(?mi)^\| Việc tiếp theo \|[^\n]*?bước\s+(\d+[ab]?)\b",
                              (folder / "HANDOFF.md").read_text())
            if match:
                start = match[1].lower()
        if not start:
            return dict(status="BLOCKED", missing=["Cần xác định bước tiếp tục trong HANDOFF hoặc --step"])
    text = (folder/"HANDOFF.md").read_text() if local(folder, "HANDOFF.md") else ""
    marker = re.search(r"(?m)^Mức QC · (lite|standard|full)$", text)
    profile = a.profile or (marker[1] if marker else "full")
    if a.mode == "full" and profile == "lite" and not start:
        branch = re.search(r"(?m)^\| (5[ab])\. Verify ", text)
        if not branch:
            raise ValueError("Lite cần bước 5a hoặc 5b")
        start = branch[1]
    start = start or "1"
    end = a.end_step or ("7" if a.mode == "full" and profile != "lite" else start)
    if start not in steps or end not in steps or order.index(end) < order.index(start):
        raise ValueError("Khoảng bước không hợp lệ")
    if start != end and (a.stage or a.risk):
        raise ValueError("Chỉ chọn stage hoặc risk cho một bước")
    results = []
    codes = order[order.index(start):order.index(end)+1]
    omitted = []
    if profile == "standard" and len(codes) > 1 and a.complexity != "high":
        omitted = [c for c in ("2","3b") if c in codes and c not in (a.step, a.end_step)]
    if profile == "lite" and len(codes) > 1:
        raise ValueError("Lite chỉ chạy một bước")
    for code in codes:
        if code in omitted:
            continue
        args = deepcopy(a)
        args.step = code
        args.contract = steps[code]
        args.skill = args.contract["skill"]
        if code == "7":
            args.require_mcp = []
        result = route(args, folder, config, agents)
        result["profile"] = profile
        if profile != "full" and (a.risk or a.complexity == "high") and code in ("5a","5b"):
            result.update(status="NEED_CONFIRM", reason="Rủi ro cao, cần review phạm vi Full trước khi thực thi.",
                          recommended_agent=None, fallback_agent=None, model_id=None, orca_candidate=None, orca_surface=None)
        results.append(result)
    if len(results) == 1:
        return results[0]
    return dict(mode=a.mode, profile=profile, skipped_steps=omitted, start_step=start, end_step=end, steps=results,
                blocked_steps=[r["step"] for r in results if r["status"] in ("BLOCKED", "NEED_CONFIRM")])


def resolve_inputs(a, folder, out):
    required = a.contract["required"]
    received = {}
    missing = out["missing"]
    if local(folder, "HANDOFF.md"):
        out["context_files"].append("HANDOFF.md")
        if re.search(rf"(?m)^\| {a.step}\. .*?\|[^|\n]*\|[^|\n]*⛔", (folder / "HANDOFF.md").read_text()):
            missing.append("HANDOFF đang chặn bước này. Kiểm tra điều kiện mở lại.")
    else:
        missing.append("Thiếu HANDOFF.md")
    for value in a.input:
        key, sep, detail = value.partition("=")
        if not sep or detail.strip().lower() in ("", "unknown", "todo", "null", "tbd"):
            raise ValueError("Đầu vào chưa xác định")
        if key in required and key not in ("environment", "target_build", "runbook"):
            received[key] = detail
    if a.environment and "environment" in required:
        received["environment"] = a.environment
    if a.environment and a.build and a.build_ready and "target_build" in required:
        received["target_build"] = a.build
    if a.run_id and "run" in required:
        received["run"] = a.run_id
    filters = dict(case_id=a.case_id, priority=a.priority, status=a.status)
    if a.mode == "retest" and not filters["status"]:
        filters["status"] = ["FAIL", "BLOCKED"]
    if a.run_id:
        filters["run_id"] = [a.run_id]
    scope = dict(mode=a.mode, build=a.build, run_id=a.run_id, filters=filters)
    out.update(scope=scope, received=received, sources=[], selected_records=[])
    index = "context/source-index.json"
    sources = []
    if local(folder, index):
        out["context_files"].append(index)
        sources = json.loads((folder / index).read_text())["sources"]
    own = f"runs/{a.run_id}/results.csv"
    if a.run_id and local(folder, own) and not any(r.get("run_id") == a.run_id for s in sources for r in s.get("records", [])):
        # Mẫu kết quả chung trong workspace dùng được ngay, không cần gõ lại từng case để đăng ký nguồn.
        try:
            rows = list(RESULTS["latest"](RESULTS["read_rows"](folder / own, RESULTS["FIELDS"])).values())
        except ValueError as exc:
            rows = []
            missing.append(str(exc))
        if a.mode == "retest" and any(r["branch"] != a.step for r in rows):
            missing.append(f"Run {a.run_id} thuộc nhánh {rows[0]['branch']}, không retest ở bước {a.step}")
        sources.append(dict(id=f"run:{a.run_id}", kind="local", role="execution", status="registered", path=own,
                            sha256=hashlib.sha256((folder / own).read_bytes()).hexdigest(),
                            records=[{k: r[k] for k in ("case_id", "role", "variant", "run_id", "status", "priority", "build")} for r in rows]))
    for key in set(a.source) - {s["id"] for s in sources}:
        missing.append(f"Không tìm thấy nguồn {key}")
    aliases = {"test_cases": "cases", "execution": "results", "backend_result": "results",
               "ui_result": "results", "fixture": "test_data", "test_plan": "artifact"}
    runs = set()
    selected = set()
    case_rows = []
    for source in sources:
        sid = source["id"]
        if a.source and sid not in a.source:
            continue
        role = source.get("role")
        key = aliases.get(role, role)
        if key == "cases" and a.step == "3b":
            key = "artifact"
        if key == "requirements" and a.step == "1":
            key = "requirement_source"
        if key == "runbook" or (key not in required and not (key == "results" and a.mode == "retest")):
            continue
        if source.get("status") != "registered":
            missing.append(f"Đối soát phiên bản hoặc xung đột nguồn {sid}")
            continue
        if source["kind"] == "local":
            path = folder / source["path"]
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != source["sha256"]:
                missing.append(f"Nguồn đã đổi hoặc bị thiếu {sid}")
                continue
            out["context_files"].append(source["path"])
        else:
            server = {"jira": "jira", "wiki": "confluence", "sheets": "google_sheets"}[source["kind"]]
            if server not in a.require_mcp:
                a.require_mcp.append(server)
        out["sources"].append(sid)
        records = source.get("records", [])
        out_filters = {k: v for k, v in filters.items() if v and (key == "results" or k != "run_id")}
        if a.mode == "retest" and key == "cases":
            out_filters.pop("status", None)
        if key == "results" and a.build and a.mode != "retest":
            out_filters["build"] = [a.build]
        if key in ("cases", "results") and (records or out_filters):
            matched = [r for r in records if all(str(r.get(k, "")).casefold() in
                       [v.casefold() for v in values] for k, values in out_filters.items())]
            if not matched:
                continue
            if key == "cases":
                case_rows.extend(matched)
                if a.mode == "retest":
                    received["cases"] = sid
                    if "expected" in source.get("mapping", {}).values():
                        received["expected"] = sid
                    continue
            for row in matched:
                identity = (row["case_id"], row.get("run_id"), row.get("role"), row.get("variant"))
                if identity in selected:
                    missing.append(f"Trùng case/run/biến thể {identity}")
                selected.add(identity)
                out["selected_records"].append(row)
                if row.get("run_id"):
                    runs.add(row["run_id"])
        if key in required:
            received[key] = sid
        columns = set(source.get("mapping", {}).values())
        if key == "cases" and "expected" in columns and "expected" in required:
            received["expected"] = sid
    if a.mode == "retest":
        def case_key(r):
            return tuple(r.get(k) or "" for k in ("case_id", "role", "variant"))
        targets = {case_key(r) for r in out["selected_records"] if r.get("run_id") == a.run_id}
        out["selected_records"] = [r for r in out["selected_records"]
                                   if case_key(r) in targets and r.get("run_id") == a.run_id]
        design_ids = {case_key(r) for r in case_rows}
        if targets - design_ids:
            missing.append("Thiếu TC thiết kế tương ứng với kết quả retest")
        if not targets:
            missing.append("Không có case retest thuộc run gốc")
    if a.step == "7" and selected:
        received.setdefault("scope", "Tập case đã lọc")
        if len(runs) == 1:
            received["run"] = next(iter(runs))
        elif len(runs) > 1:
            missing.append("Chọn --run để tránh gộp nhiều lượt")
    direct_report = (a.step == "7" and not out["sources"] and not a.source
                     and "results" in received and not (a.case_id or a.priority or a.status))
    if (any(filters.values()) and not selected and not direct_report) or (a.mode == "retest" and not runs):
        missing.append("Không có bản ghi phù hợp hoặc thiếu metadata lọc")
    if a.mode == "retest" and not a.run_id:
        missing.append("Chọn --run gốc để retest")
    for key, spec in required.items():
        if key not in received and key != "runbook":
            missing.append(f"{key} · {spec['check']}")
    if a.step == "3b" and "independent_review_session=verified" not in a.input:
        missing.append("Cần --input independent_review_session=verified")
    if a.step == "6" and "jira" not in a.require_mcp:
        a.require_mcp.append("jira")


def orca_flags(config, agents, agent, step, tier, verified=None):
    """Đối chiếu ứng viên với inventory CLI. Orca tách effort khỏi ID của agy."""
    mapping = config.get("orca", {})
    entry = mapping.get("agents", {}).get(agent, {})
    effort = mapping.get("efforts", {}).get(tier)
    model = entry.get(tier)
    if tier == "L3":
        model = entry.get("high_by_step", {}).get(step, model)
    if not (entry.get("id") and model and effort):
        return None
    inventory_id = f"{model}-{effort}" if agent == "antigravity" else model
    if verified and verified != inventory_id:
        return None
    for item in agents[agent]["models"]:
        levels = item.get("efforts")
        if item["id"] == inventory_id and isinstance(levels, list) and effort in levels:
            return f"--agent {entry['id']} --model {model} --effort {effort}"
    return None


def route(a, folder, config, agents):
    if a.mode and not hasattr(a, "contract"):
        return plan(a, folder, config, agents)
    skill = config["skills"][a.skill or "generate-qa-signoff-report"]
    step, inputs = STEPS[a.skill or "generate-qa-signoff-report"]
    escalation = config["policy"]["escalation"]
    if set(a.risk) - set(skill["escalate_if_any"] + escalation["any_global"]):
        raise ValueError("Mã rủi ro không thuộc skill")
    tier = skill["stages"][a.stage] if a.stage else skill["default_tier"]
    if a.complexity == "medium" and tier == "L1":
        tier = "L2"
    if a.complexity == "high" or a.risk:
        tier = escalation["tier"]
    out = dict(status="BLOCKED", step=step, recommended_agent=None, fallback_agent=None,
               model_tier=tier, model_id=None, orca_candidate=None, orca_surface=None, context_files=[], missing=[], warnings=[],
               reason="", excluded={}, checks=list(skill["checks"]))
    if a.mode:
        resolve_inputs(a, folder, out)
        if a.need_confirm:
            out.update(status="NEED_CONFIRM", reason=a.need_confirm)
            return out
    else:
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
        backend_contract(a, folder, config, out)
    if "uncertain_write_impact" in a.risk:
        out["missing"].append("Xác minh kết quả lần ghi trước bằng thao tác chỉ đọc.")
    if (set(a.browser + a.exclude) - agents.keys()):
        raise ValueError("Agent không hợp lệ")
    pair = [skill["primary_agent"], skill["fallback_agent"]]
    if tier == "L3":
        pair = skill.get("high_agents", pair)
    allow_claude_code = a.skill in config["policy"]["claude_code_allowed_skills"]
    if not allow_claude_code:
        pair = [name for name in pair if name != "claude_code"]
    quota = quotas(folder, a.quota, agents, out["warnings"])
    out["quota"] = {name: quota[name] for name in pair}
    eligible = []
    verified_servers = {(agent, server.replace("-", "_")) for value in a.verified_mcp
                        for agent, sep, server in [value.partition("=")] if sep}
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
            elif (name, m.replace("-", "_")) not in verified_servers:
                reasons.append(f"Chưa xác minh quyền MCP {m}. Thử đọc đúng nguồn trong phiên {name}. "
                               f"Nếu thành công, chạy lại với --verified-mcp {name}={m}. Quyền ghi kiểm riêng.")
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
    def verified_model(agent):
        models = [m["id"] for m in agents[agent]["models"]
                  if m["tier"] == tier and m["smoke_test"] == "passed"]
        if agent == "antigravity":
            models.sort(key=lambda model: not model.lower().startswith("gemini"))
        return models[0] if models else None

    verified = {n: verified_model(n) for n in eligible}
    # Không chuyển chỉ vì chưa đo được quota của một bên.
    if len(eligible) == 2:
        p, f = (quota[n]["action"] for n in eligible)
        if verified[eligible[1]] and not verified[eligible[0]]:
            eligible.reverse()
        elif (bool(verified[eligible[1]]) == bool(verified[eligible[0]]) and
              p in ("reserve", "consider_fallback") and f in ("normal", "economize")):
            eligible.reverse()
    chosen = eligible[0]
    if chosen == "antigravity":
        out["checks"].append("Ưu tiên Gemini, có thể dùng Claude trong Antigravity nếu đủ điều kiện.")
    if step == "3b":
        out["checks"].append("Review trong phiên độc lập với người viết TC.")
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
    flags = orca_flags(config, agents, chosen, step, tier, verified[chosen])
    out["orca_candidate"] = flags
    if flags:
        out["orca_surface"] = config["orca"]["agents"][chosen].get("surface")
    if verified[chosen]:
        out["model_id"] = verified[chosen]
    if not flags:
        out["status"] = "NEEDS_VERIFICATION"
        out["missing"].append("Thiếu mapping Orca khớp agent, model và effort. Dừng, kiểm tra orca agent models --json.")
    elif verified[chosen]:
        out["status"] = "RECOMMENDED"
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
