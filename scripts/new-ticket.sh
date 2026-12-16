#!/usr/bin/env bash
set -euo pipefail
repo="$(cd "$(dirname "$0")/.." && pwd -P)"
exec python3 - "$repo" "$@" <<'PYTHON'
import re
import shutil
import sys
import tempfile
from pathlib import Path

usage = "Dùng: ./scripts/new-ticket.sh YNMPECA-9513"
if len(sys.argv) == 3 and sys.argv[2] in ("-h", "--help"):
    print(usage)
    sys.exit(0)
if len(sys.argv) != 3 or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*-[1-9][0-9]*", sys.argv[2]):
    sys.exit(usage)

repo = Path(sys.argv[1])
ticket = sys.argv[2].upper()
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
        shutil.copytree(source, draft, ignore=shutil.ignore_patterns(".DS_Store", "__pycache__"))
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
