#!/usr/bin/env bash
set -euo pipefail
repo="$(cd "$(dirname "$0")/.." && pwd -P)"
exec python3 - "$repo" "$@" <<'PYTHON'
import re
import shutil
import sys
import tempfile
from pathlib import Path

import argparse

parser = argparse.ArgumentParser(prog="scripts/new-ticket.sh")
parser.add_argument("ticket", type=str.upper)
parser.add_argument("--profile", choices=["lite","standard","full"], default="full")
parser.add_argument("--branch", choices=["5a","5b"])
args = parser.parse_args(sys.argv[2:])
if not re.fullmatch(r"[A-Z][A-Z0-9_]*-[1-9][0-9]*", args.ticket):
    parser.error("Mã ticket không hợp lệ")
if bool(args.branch) != (args.profile == "lite"):
    parser.error("Lite cần --branch 5a hoặc 5b. Chỉ dùng --branch cho Lite.")

repo = Path(sys.argv[1])
ticket = args.ticket
source = repo / "templates/ticket"
work = repo / "work"
dest = work / ticket
if work.is_symlink() or dest.is_symlink():
    sys.exit(f"Đường dẫn workspace chứa liên kết tượng trưng: {dest}")
if dest.exists():
    sys.exit(f"Đã tồn tại: {dest}. Tiếp tục từ HANDOFF.md trong thư mục này.")

try:
    if source.is_symlink() or any(p.is_symlink() for p in source.rglob("*")):
        sys.exit("Mẫu ticket chứa liên kết tượng trưng. Kiểm tra lại trước khi sao chép.")
    handoff = (source / "HANDOFF.md").read_text(encoding="utf-8")
    if "<TICKET>" not in handoff:
        sys.exit("Thiếu <TICKET> trong mẫu HANDOFF.md")
    work.mkdir(exist_ok=True)
    # Prepare the complete workspace before publishing it under the ticket name.
    with tempfile.TemporaryDirectory(dir=work, prefix=".new-ticket-") as tmp:
        draft = Path(tmp) / ticket
        if args.profile == "lite":
            draft.mkdir()
            result = "04-results-backend.md" if args.branch == "5a" else "04-results-ui.md"
            shutil.copy(source / result, draft)
            handoff = (source.parent/"lite.md").read_text().replace("<STEP>", args.branch).replace("<RESULT>", result)
            handoff = handoff.replace("<AGENT>", "Codex" if args.branch == "5a" else "Antigravity")
        else:
            shutil.copytree(source, draft, ignore=shutil.ignore_patterns(".DS_Store", "__pycache__"))
            handoff = handoff.replace("## Tiếp tục từ đây", f"Mức QC · {args.profile}\n\n## Tiếp tục từ đây")
            if args.profile == "standard":
                handoff = re.sub(r"(?m)^(\| (?:2|3b)\. [^\n]+?)⬜", r"\1➖ Standard · đã rõ chiến lược, rủi ro thấp", handoff)
        (draft / "HANDOFF.md").write_text(handoff.replace("<TICKET>", ticket), encoding="utf-8")
        if dest.exists() or dest.is_symlink():
            sys.exit(f"Đã tồn tại: {dest}")
        (draft / "usage-log.jsonl").touch(mode=0o600, exist_ok=False)
        draft.rename(dest)
except OSError as exc:
    sys.exit(f"Không thể tạo {ticket}: {exc}")

print(f"Đã tạo {dest}")
print(f"Bắt đầu từ {dest / 'HANDOFF.md'}")
PYTHON
