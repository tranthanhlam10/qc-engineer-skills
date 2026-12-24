#!/usr/bin/env python3
"""Ghi nhận metadata của một nguồn QC đã được đọc."""
import argparse
from datetime import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
FIELDS = {"kind", "role", "locator", "section", "version", "sha256", "mapping", "records"}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(value):
    return hashlib.sha256(value).hexdigest()


def label(value):
    return isinstance(value, str) and bool(value.strip()) and not any(ord(c) < 32 for c in value)


def valid_hash(value):
    return isinstance(value, str) and bool(re.fullmatch(r"[a-f0-9]{64}", value))


def source_metadata(raw, folder):
    check(isinstance(raw, dict) and raw.keys() <= FIELDS, "Trường metadata không hợp lệ")
    item = dict(section=None, version=None, sha256=None, mapping={}, records=[])
    item.update(raw)
    check(item.get("kind") in ("jira", "wiki", "sheets", "local"), "Thiếu loại nguồn hợp lệ")
    check(label(item.get("locator")) and label(item.get("role")), "Thiếu vị trí hoặc mục đích nguồn")
    for key in ("section", "version"):
        check(item[key] is None or label(item[key]), f"Trường {key} không hợp lệ")
    check(item["sha256"] is None or valid_hash(item["sha256"]), "SHA-256 không hợp lệ")
    if item["kind"] == "local":
        path = Path(item["locator"]).expanduser().resolve(strict=True)
        check(path.is_file(), "Cần một file nguồn")
        data = path.read_bytes()
        check(data.strip(), "File nguồn trống")
        for template in (ROOT / "templates/ticket").rglob(path.name):
            check(not template.is_file() or template.read_bytes() != data, "File nguồn còn nguyên mẫu")
        item["sha256"] = digest(data)
        item["path"] = str(path.relative_to(folder)) if path.is_relative_to(folder) else str(path)
        item["locator"] = item["path"]
    else:
        url = urlsplit(item["locator"])
        check(url.scheme == "https" and url.hostname and not url.username and not url.password,
              "Cần URL HTTPS của nguồn, không kèm thông tin đăng nhập")
        check(not any(re.search(r"(token|secret|password|credential|authorization|api[_-]?key|signature)", key, re.I)
                      for key in re.split(r"[&=]", url.query)[::2]), "Bỏ tham số xác thực khỏi URL")
        check(item["version"] or item["sha256"], "Nguồn ngoài cần phiên bản hoặc SHA-256 của nội dung đã đọc")
        if item["kind"] == "sheets":
            check(item["section"] and "!" in item["section"], "Cần tab và vùng Sheet")
    check(isinstance(item["mapping"], dict) and all(label(k) and label(v)
          for k, v in item["mapping"].items()), "Mapping phải gồm tên cột gốc và tên chuẩn")
    check(isinstance(item["records"], list), "records phải là danh sách")
    for row in item["records"]:
        check(isinstance(row, dict) and label(row.get("case_id")) and
              row.keys() <= {"case_id", "run_id", "role", "variant", "sha256", "priority", "status", "build"}, "Bản ghi case không hợp lệ")
        check(all(row.get(k) is None or label(row[k]) for k in ("run_id", "role", "variant", "priority", "status", "build")), "ID run hoặc biến thể không hợp lệ")
        check(row.get("sha256") is None or valid_hash(row["sha256"]), "Hash bản ghi không hợp lệ")
    return item


def record_key(row):
    return row["case_id"], row.get("run_id"), row.get("role"), row.get("variant")


def assess(item, sources):
    warnings = set()
    seen = {}
    for row in item["records"]:
        key = record_key(row)
        if key in seen:
            warnings.add(f"Trùng khóa case/run/biến thể trong nguồn: {key}")
            if row.get("sha256") and seen[key] and row["sha256"] != seen[key]:
                warnings.add(f"Mâu thuẫn nội dung cùng khóa: {key}")
        seen[key] = row.get("sha256")
        if item["role"] == "execution" and not row.get("run_id"):
            warnings.add(f"Thiếu run cho {row['case_id']}")
    for old in sources:
        scope = ("kind", "role", "locator", "section")
        if all(old.get(k) == item[k] for k in scope):
            warnings.add(f"Nguồn đã có phiên bản hoặc metadata khác: {old['id']}")
        if old.get("role") != item["role"]:
            continue
        other = {record_key(row): row.get("sha256") for row in old.get("records", [])}
        overlap = seen.keys() & other.keys()
        if overlap:
            warnings.add(f"{len(overlap)} khóa trùng với {old['id']}, cần đối soát nguồn")
        for key in overlap:
            if seen[key] and other[key] and seen[key] != other[key]:
                warnings.add(f"Mâu thuẫn nội dung với {old['id']}: {key}")
    return sorted(warnings)


def atomic_write(path, text):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(text)
            f.flush()
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def register(folder, item, agent):
    handoff = folder / "HANDOFF.md"
    context = folder / "context"
    index = context / "source-index.json"
    lock = context / ".source-index.lock"
    check(all(not p.is_symlink() for p in (folder, handoff, context, index, lock)), "Không dùng symlink cho hồ sơ ghi")
    check(handoff.is_file(), "Workspace thiếu HANDOFF.md")
    context.mkdir(exist_ok=True)
    source_id = "import-" + digest(json.dumps(item, ensure_ascii=False, sort_keys=True).encode())[:24]
    with lock.open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        doc = json.loads(index.read_text()) if index.exists() else {"sources": []}
        sources = doc["sources"]
        existing = next((s for s in sources if s["id"] == source_id), None)
        if existing is None:
            warnings = assess(item, sources)
            existing = dict(item, id=source_id, read_at=datetime.now().astimezone().isoformat(timespec="seconds"),
                            warnings=warnings, status="needs_review" if warnings else "registered")
            sources.append(existing)
            atomic_write(index, json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
            status = existing["status"]
        else:
            status = "unchanged"
        text = handoff.read_text()
        marker = f"<!-- source-index:{source_id} -->"
        if marker not in text:
            entry = (f"\n\n### {existing['read_at']} · {agent} · Tiếp nhận nguồn\n\n"
                     f"{marker}\n- [Chỉ mục](context/source-index.json) · `{source_id}` · {item['role']} · {existing['status']}\n"
                     + "".join(f"- {w}\n" for w in existing["warnings"]))
            atomic_write(handoff, text.rstrip() + entry)
    return dict(id=source_id, status=status, warnings=existing["warnings"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ticket", required=True)
    parser.add_argument("--agent", default="codex", choices=["codex", "claude_code", "antigravity"])
    args = parser.parse_args()
    ticket = args.ticket.upper()
    check(bool(re.fullmatch(r"[A-Z][A-Z0-9_]*-[1-9][0-9]*", ticket)), "Mã ticket không hợp lệ")
    folder = ROOT / "work" / ticket
    check(not folder.parent.is_symlink() and not folder.is_symlink(), "Workspace dùng symlink")
    item = source_metadata(json.load(sys.stdin), folder)
    if not folder.exists():
        subprocess.run(["bash", str(ROOT / "scripts/new-ticket.sh"), ticket], check=True, stdout=sys.stderr)
    print(json.dumps(register(folder, item, args.agent), ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Ghi nhận nguồn thất bại ({type(exc).__name__}): {exc}")
