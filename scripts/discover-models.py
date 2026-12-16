#!/usr/bin/env python3
"""Kiểm kê model bằng metadata, không gửi prompt. Dùng --write để lưu."""
import argparse
import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

TARGET = Path(__file__).resolve().parents[1] / "config/models.yaml"


def run(*args, data=""):
    return subprocess.run(args, input=data, capture_output=True, text=True,
                          timeout=40, check=True).stdout


def local(path):
    return json.loads((Path.home() / path).read_text())


def model(mid, efforts, status="listed_cli", **extra):
    if not re.fullmatch(r"[A-Za-z0-9_.:/+-]+", mid):
        raise ValueError("ID model không hợp lệ")
    return dict(id=mid, status=status, efforts=efforts or "unknown",
                tier="unknown", smoke_test="not_run", **extra)


def codex():
    cache = local(".codex/models_cache.json")
    rows = [model(m["slug"], [v["effort"] for v in m["supported_reasoning_levels"]],
                  "listed_cache") for m in cache["models"] if m["visibility"] == "list"]
    return dict(models=rows, cache_at=cache["fetched_at"])


def claude():
    req = dict(type="control_request", request_id="inventory", request={"subtype": "initialize"})
    output = run("claude", "-p", "--input-format", "stream-json", "--output-format",
                 "stream-json", "--verbose", "--strict-mcp-config", "--mcp-config",
                 '{"mcpServers":{}}', data=json.dumps(req) + "\n")
    settings = local(".claude/settings.json")
    rows = {}
    for line in output.splitlines():
        msg = json.loads(line)
        if msg.get("type") != "control_response":
            continue
        reply = msg["response"]
        if reply.get("request_id") != "inventory" or reply["subtype"] != "success":
            continue
        for m in reply["response"]["models"]:
            mid, name = m["resolvedModel"], m["value"]
            row = rows.setdefault(mid, model(mid, m.get("supportedEffortLevels"), aliases=[]))
            if name != mid:
                row["aliases"].append(name)
            effort = settings.get("modelSettings", {}).get(mid, {}).get("effortLevel")
            if effort:
                row["configured_effort"] = effort
    return dict(models=list(rows.values()), default_alias=settings.get("model", "unknown"),
                source="Claude Code initialize → models[].resolvedModel + ~/.claude/settings.json + ~/.claude.json (MCP)",
                select="claude --model <id> [--effort <effort>]")


def antigravity():
    rows = []
    for line in run("agy", "models").splitlines():
        if not line.strip() or line.startswith("Fetching available models"):
            continue
        mid, label = line.strip().split("\t", 1)
        levels = re.findall(r"\((low|medium|high|xhigh|max)\)", label.lower())
        rows.append(model(mid, levels, label=label))
    return dict(models=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    doc = json.loads(run("ruby", "-ryaml", "-rjson", "-e",
                         "puts JSON.generate(YAML.safe_load(STDIN.read))", data=TARGET.read_text()))
    for name, discover in [("codex", codex), ("claude_code", claude), ("antigravity", antigravity)]:
        agent = doc["agents"][name]
        result = discover()
        old = {m["id"]: m for m in agent["models"]}
        ids = {m["id"] for m in result["models"]}
        if not ids or len(ids) != len(result["models"]):
            raise ValueError(f"{name} thiếu model hoặc trùng ID")
        for row in result["models"]:
            for key in ("tier", "smoke_test"):
                if row["id"] in old:
                    row[key] = old[row["id"]][key]
        print(name, len(ids), "thêm", sorted(ids - old.keys()), "bỏ", sorted(old.keys() - ids))
        agent.update(result, models_checked_on=datetime.date.today().isoformat())
    if args.write:
        content = run("ruby", "-ryaml", "-rjson", "-e",
                      "puts JSON.parse(STDIN.read).to_yaml", data=json.dumps(doc))
        with tempfile.NamedTemporaryFile(dir=TARGET.parent, delete=False, mode="w") as tmp:
            tmp.write(content)
        os.replace(tmp.name, TARGET)


if __name__ == "__main__":
    main()
