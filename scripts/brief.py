#!/usr/bin/env python3
"""Soạn câu mở phiên mới cho một bước QC từ HANDOFF, thay cho việc kéo dài phiên cũ. Chỉ đọc."""
import argparse
from pathlib import Path
import re
import runpy
import sys

from qc_results import is_blank

ROOT = Path(__file__).resolve().parents[1]
STEPS = {step: (skill, inputs) for skill, (step, inputs)
         in runpy.run_path(str(ROOT / "scripts/route-task.py"))["STEPS"].items()}
LOG_LIMIT = 1500  # đủ cho một mục nhật ký, dài hơn thì mở HANDOFF
AGENTS = {"AG": "Antigravity", "CX": "Codex", "CC": "Claude Code"}


def cells(text, width):
    for line in text.splitlines():
        row = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(row) == width and not row[0].startswith("---"):
            yield row


def log_entries(text):
    """Các mục nhật ký có ngày, xếp theo thời điểm vì thứ tự trong file không luôn đúng."""
    found = []
    for order, part in enumerate(re.split(r"(?m)^(?=#{2,3} )", text)):
        title, _, body = part.partition("\n")
        match = re.search(r"(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}:\d{2}))?", title)
        if match:
            date = match.group(1, 2, 3)
        else:
            match = re.search(r"\b(\d{2})/(\d{2})/(\d{4})\b", title)
            if not match:
                continue
            date = match.group(3, 2, 1)
        clock = (match[4] if match.re.groups == 4 else None) or ""
        about = title[match.end():]
        found.append(((*date, clock, order), title.lstrip("# "), about, body.strip()))
    return sorted(found)


def suggestion(step):
    """Agent và model theo bảng phân công, để chọn đúng ngay lúc mở phiên."""
    matrix = ROOT / "rules/model-matrix.md"
    for row in cells(matrix.read_text(encoding="utf-8"), 4) if matrix.is_file() else []:
        if row[0].split()[0] == step:
            text = f"Nên dùng: {row[1]}. Dự phòng: {row[2]}. Khi khó hơn: {row[3]}."
            return re.sub(r"\b(AG|CX|CC)\b", lambda m: AGENTS[m[0]], text)
    return ""


def describe_file(folder, name, ticket):
    if re.match(r"https?://", name):
        return f"{name} (nguồn ngoài, đọc bằng MCP)", True
    path = folder / name
    if not path.is_file():
        return f"work/{ticket}/{name} (không tìm thấy)", False
    if is_blank(folder, name):
        return f"work/{ticket}/{name} (còn là mẫu trống)", False
    return f"work/{ticket}/{name} ({max(1, round(path.stat().st_size / 1024))} KB)", True


def brief(ticket, step):
    folder = ROOT / "work" / ticket
    handoff = folder / "HANDOFF.md"
    if not handoff.is_file():
        raise ValueError(f"Chưa có work/{ticket}/HANDOFF.md. Tạo bằng scripts/new-ticket.sh.")
    text = handoff.read_text(encoding="utf-8-sig")
    info = dict(cells(text, 2))
    today = [r for r in cells(text, 8) if r[0] != "Bước" and r[1] != "DONE"]
    progress = {r[0].split(".")[0]: r for r in cells(text, 4) if re.match(r"\d+[ab]?\.", r[0])}
    if not step:
        match = re.search(r"bước\s+(\d+[ab]?)\b", info.get("Việc tiếp theo", "").lower())
        step = match[1] if match else today[0][0] if len(today) == 1 else None
    if step not in STEPS:
        options = ", ".join(f"{r[0]} ({r[1]})" for r in today) or ", ".join(STEPS)
        raise ValueError(f"Chưa rõ bước cần làm. Thêm --step, có thể chọn: {options}")
    if suggestion(step):  # dành cho người mở phiên, in riêng để không lẫn vào câu cần dán
        print(suggestion(step) + "\n", file=sys.stderr)
    skill, inputs = STEPS[step]
    inputs = [s for s in (inputs or ["5a", "5b", "6"]) if s != step]  # bước 7 tổng hợp từ 5a, 5b, 6

    out = [f"Làm tiếp bước {step} của {ticket} trong phiên mới này. Đây là bản bàn giao rút gọn từ HANDOFF.", ""]
    out.append(f"Orca · Đối chiếu python3 scripts/route-task.py --ticket {ticket} --step {step} "
               "với cờ thực tế. Kiểm tra orca_candidate bằng orca agent models --json trước khi mở phiên. "
               "Thiếu --agent, --model hoặc --effort thì dừng, không dùng mặc định.")
    for key in ("Jira và tính năng", "Phạm vi, môi trường và build", "Việc tiếp theo", "Điểm đang chờ và người xử lý"):
        if info.get(key):
            out.append(f"- {key}: {info[key]}")
    if step in progress:
        out.append(f"- Trạng thái bước {step}: {progress[step][2]} · {progress[step][1]}")
    out += [f"- Việc trong ngày: {r[1]} · {r[7]}" + (f" · chờ {r[4]}" if r[4] else "") for r in today if r[0] == step]

    log = log_entries(text)
    related = [e for e in log if re.search(rf"(?<![\w/:.-]){step}(?![\w/:.-])", e[2])]
    if related or log:
        _, title, _, body = (related or log)[-1]
        body = body if len(body) <= LOG_LIMIT else body[:LOG_LIMIT].rsplit(" ", 1)[0] + " … (xem tiếp trong HANDOFF)"
        out += ["", f"Lượt gần nhất{'' if related else ', không ghi rõ bước'}: {title}", body]

    ready, skipped = [f"skills/{skill}/SKILL.md"], []
    for code in (step, *inputs):
        for name in re.findall(r"\]\(([^)]+)\)", progress.get(code, [""] * 4)[3]):
            label, usable = describe_file(folder, name, ticket)
            target = ready if usable else skipped
            if label not in target:
                target.append(label)
    out += ["", "Chỉ mở khi cần:", *(f"- {f}" for f in ready)]
    if skipped:
        out += ["", "Bỏ qua:", *(f"- {f}" for f in skipped)]
    out += ["", f"Chỉ làm bước {step} rồi dừng. Trước khi ghi ra hệ thống ngoài phải cho xem trước và chờ xác nhận. "
            f"Khi dừng, cập nhật work/{ticket}/HANDOFF.md."]
    # Link trong HANDOFF tính từ thư mục ticket, phiên mới chạy ở gốc repo.
    return re.sub(r"\]\((?!https?://|/|#)", f"](work/{ticket}/", "\n".join(out))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("ticket", type=str.upper)
    p.add_argument("--step", choices=STEPS)
    a = p.parse_args()
    if not re.fullmatch(r"[A-Z][A-Z0-9_]*-[1-9][0-9]*", a.ticket):
        p.error("Mã ticket không hợp lệ")
    try:
        print(brief(a.ticket, a.step))
    except (ValueError, OSError) as exc:
        p.exit(2, f"{exc}\n")


if __name__ == "__main__":
    main()
