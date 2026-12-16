#!/usr/bin/env bash
set -euo pipefail
repo="$(cd "$(dirname "$0")/.." && pwd -P)"
exec python3 - "$repo" "$@" <<'PY'
import argparse
from datetime import datetime
from pathlib import Path
import sys
import tempfile

cli = argparse.ArgumentParser(prog="scripts/sync.sh", description="Liên kết các skill QC vào ba agent.")
mode = cli.add_mutually_exclusive_group()
mode.add_argument("--dry-run", action="store_true", help="Xem các thay đổi dự kiến")
mode.add_argument("--check", action="store_true", help="Chỉ kiểm tra, trả mã 1 nếu cần đồng bộ")
args = cli.parse_args(sys.argv[2:])
root = Path(sys.argv[1]) / "skills"
home = Path.home()
targets = {
    "claude": home / ".claude/skills",
    "codex": home / ".codex/skills",
    "antigravity": home / ".gemini/config/plugins/qc-engineer-skills/skills",
}
skills = sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith("."))
if not skills or root.is_symlink():
    cli.error(f"Nguồn không hợp lệ: {root}")
for src in skills:
    if src.is_symlink() or not (src / "SKILL.md").is_file():
        cli.error(f"Kiểm tra thư mục nguồn {src}")
    (src / "SKILL.md").read_text(encoding="utf-8")

changes = []
for agent, folder in targets.items():
    if folder.resolve() != folder or (folder.exists() and not folder.is_dir()):
        cli.error(f"Kiểm tra đường dẫn đích {folder}")
    for src in skills:
        dest = folder / src.name
        if dest.is_symlink() and dest.readlink() == src:
            continue
        if dest.exists() and not dest.is_dir() and not dest.is_symlink():
            cli.error(f"Đích là file, dừng để tránh ghi đè: {dest}")
        changes.append((agent, src, dest, dest.is_symlink() or dest.exists()))

total = len(skills) * len(targets)
print(f"Đã đúng {total-len(changes)}/{total} · cần đồng bộ {len(changes)} · cần sao lưu {sum(c[3] for c in changes)}")
if args.check or args.dry_run:
    for agent, src, dest, save in changes:
        print(agent, src.name, "backup + link" if save else "link")
    sys.exit(int(args.check and bool(changes)))

backup = None
if any(c[3] for c in changes):
    parent = home / ".qc-engineer-skills-backups"
    parent.mkdir(mode=0o700, exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix=datetime.now().strftime("%Y%m%d-%H%M%S-"), dir=parent))
    print(f"Backup: {backup}", flush=True)

undo = []
try:
    for agent, src, dest, save in changes:
        dest.parent.mkdir(parents=True, exist_ok=True)
        if save:
            old = backup / agent / src.name
            old.parent.mkdir(parents=True, exist_ok=True)
            dest.rename(old)
            undo.append((old.rename, dest))
        dest.symlink_to(src, target_is_directory=True)
        undo.append((dest.unlink,))
    for agent, folder in targets.items():
        for src in skills:
            link = folder / src.name
            if not link.is_symlink() or not (link/"SKILL.md").samefile(src/"SKILL.md"):
                raise RuntimeError(f"Liên kết không đúng: {link}")
        print(f"{agent}: {len(skills)}/{len(skills)} OK")
except BaseException:
    for action, *params in reversed(undo):
        try:
            action(*params)
        except OSError as exc:
            print(f"Không thể hoàn tác: {exc}", file=sys.stderr)
    raise
PY
