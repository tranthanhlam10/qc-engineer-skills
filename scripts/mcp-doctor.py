"""Kiểm MCP stdio QC trên máy bằng lệnh đọc. Không in nội dung, tham số hoặc thông tin đăng nhập."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import signal
import tomllib

HOME = Path.home()
CONFIG = {
    "codex": [".codex/config.toml"],
    "claude_code": [".claude.json"],
    "antigravity": [".gemini/antigravity/mcp_config.json", ".gemini/config/plugins/qc-engineer-skills/mcp_config.json"],
}
CHECKS = {
    "mysql_testing": ("execute_sql", {"query": "SELECT 1 AS probe"}),
    "mongodb_testing": ("list_databases", {}),
    "clickhouse_testing": ("list_databases", {}),
    "airflow_testing": ("health", {}),
    **{f"{name}_staging": ("check_connection", {}) for name in
       ("clickhouse", "redis_identity", "redis_topicpost", "redis_ecishops", "solr_eci", "solr_topic", "solr_master")},
}


def configs(agent):
    result = {}
    for name in CONFIG[agent]:
        path = HOME / name
        if not path.is_file():
            continue
        data = path.read_text()
        items = tomllib.loads(data)["mcp_servers"] if name.endswith(".toml") else json.loads(data)["mcpServers"]
        result.update({k.replace("-", "_"): v for k, v in items.items()})
    return result


async def probe(config, tool, args):
    if not config:
        return "MISSING_CONFIG"
    if config.get("disabled") or not config.get("enabled", True):
        return "DISABLED"
    proc = await asyncio.create_subprocess_exec(
        config["command"], *config.get("args", []), cwd=config.get("cwd"),
        env={**os.environ, **config.get("env", {})}, start_new_session=True,
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL, limit=8000000)

    async def rpc(seq, method, params):
        request = dict(jsonrpc="2.0", method=method, params=params)
        if seq:
            request["id"] = seq
        proc.stdin.write(json.dumps(request).encode() + b"\n")
        await proc.stdin.drain()
        if seq:
            async for line in proc.stdout:
                try:
                    msg = json.loads(line)
                except ValueError:
                    continue
                if msg.get("id") == seq:
                    if "error" in msg:
                        raise RuntimeError("RPC_ERROR")
                    return msg["result"]
            raise RuntimeError("TRANSPORT_CLOSED")
    try:
        await rpc(1, "initialize", dict(protocolVersion="2024-11-05", capabilities={},
                                        clientInfo=dict(name="qc-doctor", version="1")))
        await rpc(None, "notifications/initialized", {})
        tools = await rpc(2, "tools/list", {})
        names = {t["name"] for t in tools["tools"]}
        if tool not in names:
            tool = tool.replace("_", "-")
        if tool not in names:
            return "NO_TOOL"
        if args is None:
            return "TOOL_ONLY"
        result = await rpc(3, "tools/call", dict(name=tool, arguments=args))
        text = " ".join(c.get("text", "") for c in result.get("content", [])).strip().lower()
        if not text and not result.get("structuredContent"):
            return "EMPTY"
        if result.get("isError") or text.startswith(("error", "failed", "exception")) or any(
                word in text[:500] for word in ('"success": false','"connected": false','"ok": false','"healthy": false','"error": "', 'unhealthy')):
            for hint, reason in [('401','AUTH'),('403','DENIED'),('timeout','TIMEOUT'),('refused','REFUSED'), ('pod lookup failed','KUBE_LOOKUP'), ('pod','POD_ERROR')]:
                if hint in text:
                    return reason
            return "CHECK_FAILED"
        return "READ_OK"
    finally:
        if proc.returncode is None:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
                await asyncio.wait_for(proc.wait(), 2)
            except asyncio.TimeoutError:
                os.killpg(proc.pid, signal.SIGKILL)
                await proc.wait()
            except ProcessLookupError:
                pass


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent", choices=CONFIG, action="append")
    parser.add_argument("--server", action="append", type=lambda x:x.replace("-", "_"),
                        choices=[*CHECKS, "jira", "google_sheets", "confluence"])
    parser.add_argument("--ticket")
    parser.add_argument("--sheet")
    parser.add_argument("--page")
    a = parser.parse_args()
    checks = dict(CHECKS, jira=("jira_get_issue", {"issueKey": a.ticket} if a.ticket else None),
                  google_sheets=("list_sheets", {"spreadsheet_id": a.sheet} if a.sheet else None),
                  confluence=("confluence_get_page", {"page_id": a.page} if a.page else None))
    limit = asyncio.Semaphore(5)

    async def run(agent, server, cfg):
        async with limit:
            try:
                state = await asyncio.wait_for(probe(cfg, *checks[server]), 35)
            except RuntimeError as exc:
                state = str(exc) if str(exc) in ("RPC_ERROR", "TRANSPORT_CLOSED") else "RUNTIME_ERROR"
            except Exception as exc:
                state = type(exc).__name__
            print(agent, server, state, flush=True)
            return state in ("READ_OK", "TOOL_ONLY")

    jobs = []
    for agent in a.agent or CONFIG:
        try:
            items = configs(agent)
        except (ValueError, KeyError, OSError):
            print(agent, "CONFIG_ERROR")
            items = {}
        jobs.extend(run(agent, s, items.get(s)) for s in a.server or checks)
    return int(not all(await asyncio.gather(*jobs)))


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
