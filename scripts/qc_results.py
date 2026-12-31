"""Mẫu kết quả chung của backend, UI, Lite, retest và báo cáo: work/<TICKET>/runs/<RUN>/results.csv.

Mỗi dòng là một lần chấm một case. File chỉ thêm dòng nên giữ được lịch sử, dòng mới nhất của mỗi
case, role, biến thể là kết quả hiện hành. Script ghi, retest, báo cáo và router đều dùng luật ở đây.
"""
from collections import Counter
import csv
from datetime import datetime
from functools import cache
from hashlib import sha256
from itertools import count
import json
import os
from pathlib import Path
import re
import runpy
import shutil
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
VN = ZoneInfo("Asia/Ho_Chi_Minh")
KEY = ("case_id", "role", "variant")
FIELDS = (*KEY, "priority", "branch", "run_id", "environment", "build", "executed_at", "status", "expected", "actual",
          "evidence", "source", "cause", "assertions", "duration_s")
STATUSES = ("PASS", "FAIL", "BLOCKED", "NOT RUN", "REVIEW")  # REVIEW là chưa kết luận được
CAUSES = {"product": "nghi lỗi sản phẩm", "test": "nghi lỗi test", "environment": "nghi lỗi môi trường",
          "no_assertion": "PASS nhưng không có assertion", "few_assertions": "PASS nhưng ít assertion hơn số ý của expected",
          "unknown_assertions": "PASS nhưng nguồn không ghi số assertion", "unknown": "chưa rõ nguyên nhân"}
VIEWS = {"5a": ("04-results-backend", "Kết quả BACKEND"), "5b": ("04-results-ui", "Kết quả UI")}
MARK = "<!-- Script sinh từ runs/*/results.csv. Chỉ viết thêm dưới mục Ghi chú, phần còn lại sẽ bị thay. -->"
NOTE = "## Ghi chú"
# File agent tự viết. Dẫn các file này làm bằng chứng là tự xác nhận lời mình.
OWN_FILES = {"report.md", "results.csv", "results.json", "plan.json", "comparison.json"}
# Mẫu trống 04-results*.md trước 24/12/2026, còn nằm trong các ticket tạo từ trước.
OLD_BLANKS = {"1505970030397ed69eb0ebe54f572a2cd3f5f2652fe1234ab5b10c40f8f6fb66",
              "30e93cdb1ebf0dbf7febc1ca42484877fb271af3a61164225cec97d7f8ce94f3",
              "1a6af1098ed90e303a00072305c0f746866fd138e3f6bd47eaf0fb568ee1d346"}
SPLIT = r"\n|<br\s*/?>|;(?=\s|$)"  # chỗ ngăn các ý trong expected và actual
KEEP_BYTES = 20_000_000
CASE_COLUMNS = {"testcaseid": "case_id", "caseid": "case_id", "tcid": "case_id", "expectedresult": "expected",
                "expected": "expected", "testname": "name", "priority": "priority", "role": "role",
                "variant": "variant", "branch": "branch"}


# Đọc

def run_folder(ticket, run):
    folder = ROOT / "work" / ticket / "runs" / run
    if not re.fullmatch(r"[A-Z][A-Z0-9_]*-[1-9][0-9]*", ticket) or not re.fullmatch(r"[A-Za-z0-9][\w.-]*", run):
        raise ValueError("Mã ticket hoặc run không hợp lệ")
    if not (ROOT / "work" / ticket).is_dir() or folder.resolve() != folder:
        raise ValueError(f"Chưa có workspace work/{ticket} hoặc đường dẫn là symlink")
    return folder


def one_line(value):
    return " ".join(str(value or "").split())


def cell(value):
    """Nội dung một ô trên một dòng. Danh sách nối bằng dấu chấm phẩy, chỗ xuống dòng giữ dạng <br>."""
    text = "; ".join(map(str, value)) if isinstance(value, list) else str(value or "")
    return one_line(re.sub(r"\s*\n\s*", "<br>", text.strip()))


def points(text):
    """Các ý riêng của expected hoặc actual, ngăn bằng xuống dòng hoặc dấu chấm phẩy."""
    return [part.strip() for part in re.split(SPLIT, text or "") if re.search(r"\w", part)]


def read_rows(path, required=("case_id", "run_id", "status")):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not set(required) <= set(reader.fieldnames or ()):
            raise ValueError(f"{short(Path(path), ROOT)}: cần cột {', '.join(k for k in required if k not in (reader.fieldnames or ()))}")
        return [{k: (v or "").strip() for k, v in row.items() if k} for row in reader]


def read_cases(path):
    """Bộ test case từ file .csv, .tsv hoặc .md. Chỉ giữ mã, expected, ưu tiên, role, biến thể và nhánh."""
    path = Path(path)
    grid = runpy.run_path(str(ROOT / "skills/review-test-artifacts/scripts/audit.py"))["grid"]
    needed = {"case_id", "expected"} if path.suffix == ".md" else {"case_id"}
    found, columns, header, last = [], None, 0, 0
    for at, cells in grid(path):
        names = [CASE_COLUMNS.get(re.sub(r"[\W_]+", "", str(c)).lower()) for c in cells]
        if needed <= set(names):
            columns, header, last = names, at, at
            continue
        if path.suffix == ".md" and header and at - last > (2 if last == header else 1):  # hết bảng test case
            columns = None
        last = at
        if not columns:
            continue
        row = {name: cell(value) for name, value in zip(columns, cells) if name}
        row["case_id"] = row.get("case_id", "").strip("`* ")
        if not row["case_id"] or ("expected" in columns and not any(v for k, v in row.items() if k != "case_id")):
            continue  # dòng trống hoặc dòng tiêu đề nhóm trong Sheet
        level = re.match(r"\[(\w+)\]", row.pop("name", ""))
        if level and not row.get("priority"):
            row["priority"] = level[1]
        found.append(row)
    if not header:
        raise ValueError(f"{path}: không thấy bảng có cột {' và '.join(sorted(needed))}")
    if not found and path.suffix == ".md":
        raise ValueError(f"{path} còn là mẫu trống. TC nằm trên Sheet thì lưu thành CSV gồm case_id, priority, expected rồi dùng file đó")
    return found


def read_plan(folder):
    """Kế hoạch retest do retest.py chốt. Run thường thì không có."""
    path = folder / "plan.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


# Chọn kết quả hiện hành

def identity(row):
    key = tuple(row.get(k) or "" for k in KEY)
    if not key[0]:
        raise ValueError("case_id trống")
    return key


def label(key):
    extra = ", ".join(v for v in key[1:] if v)
    return f"{key[0]} ({extra})" if extra else key[0]


def find_case(cases, key):
    """Test case ứng với một kết quả. File test case thường không ghi biến thể hoặc role."""
    return cases.get(key) or cases.get((*key[:2], "")) or cases.get((key[0], "", ""))


def timestamp(row):
    value = row.get("executed_at") or ""
    if not value:
        return None
    try:
        moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        moment = None
    if moment is None or moment.tzinfo is None:
        raise ValueError(f"executed_at không phải ISO 8601 có múi giờ: {value}")
    return moment


def latest(rows):
    """Dòng mới nhất của từng case, role, biến thể. Dừng nếu trùng mà không biết dòng nào mới hơn."""
    chosen, conflicts = {}, set()
    for row in rows:
        key, when = identity(row), timestamp(row)
        if key in chosen:
            old, old_when = chosen[key]
            if when is None or old_when is None or when == old_when:
                if (old.get("status"), old.get("evidence")) != (row.get("status"), row.get("evidence")):
                    conflicts.add(label(key))
                continue
            if when < old_when:
                continue
        chosen[key] = row, when
    if conflicts:
        raise ValueError(f"Retest trùng không phân giải được: {', '.join(sorted(conflicts))}")
    return {key: row for key, (row, _) in chosen.items()}


def same_text(a, b):
    """So nội dung, bỏ qua khác biệt trình bày giữa bản Markdown và bản xuất từ Sheet."""
    a, b = (one_line(re.sub(r"<br\s*/?>|[`*]", " ", text or "")) for text in (a, b))
    return a == b


def same_expected(before, after):
    """Hai lần chấm chỉ so được khi cả hai cùng ghi expected và nội dung như nhau."""
    return bool(before.get("expected") and after.get("expected")) and same_text(before["expected"], after["expected"])


def outcomes(plan, current):
    """Kết quả retest theo nhóm, so từng case trong kế hoạch với dòng hiện hành của run mới."""
    groups = {name: [] for name in ("hết lỗi", "còn lỗi", "đạt", "lỗi mới", "bị chặn", "chưa chạy", "cần đối soát")}
    for before in plan["cases"]:
        after = current.get(identity(before), {})
        status, failed = after.get("status", "NOT RUN"), before["status"] == "FAIL"
        name = {"PASS": "hết lỗi" if failed else "đạt", "FAIL": "còn lỗi" if failed else "lỗi mới",
                "BLOCKED": "bị chặn", "NOT RUN": "chưa chạy"}.get(status, "cần đối soát")
        if status in ("PASS", "FAIL") and not same_expected(before, after):
            name = "cần đối soát"
        groups[name].append(label(identity(before)))
    return {name: cases for name, cases in groups.items() if cases}


def retest_line(plan, current):
    return f"Retest của {plan['base']}: " + " · ".join(
        f"{len(cases)} {name} ({', '.join(cases)})" for name, cases in outcomes(plan, current).items())


# Bằng chứng

def evidence(row, folder, *more):
    """Tách bằng chứng của một dòng thành file có thật, link và phần không dùng được kèm lý do."""
    files, links, bad = [], [], []
    for name in filter(None, (part.strip() for part in (row.get("evidence") or "").split(";"))):
        if re.match(r"https?://", name):
            links.append(name)
            continue
        options = [base / os.path.expanduser(name) for base in (folder, ROOT, *more)]
        path = next((p.resolve() for p in options if os.path.isfile(p)), None)
        inside = path and path.is_relative_to(folder)
        parts = path.relative_to(folder).parts if inside else ()
        if path is None:
            bad.append(f"không thấy file {name}")
        elif not path.stat().st_size:
            bad.append(f"file rỗng {name}")
        elif inside and (path.name in OWN_FILES or len(parts) == 1 and path.suffix in (".md", ".csv")):
            bad.append(f"{name} là tài liệu tự viết, không phải bằng chứng")
        elif parts[:1] == ("runs",) and parts[1] != row.get("run_id"):
            bad.append(f"{name} thuộc run khác")
        else:
            files.append(path)
    return files, links, bad


def short(path, folder):
    """Đường dẫn gọn để lưu, tính từ ticket hoặc gốc repo."""
    return next((str(path.relative_to(base)) for base in (folder, ROOT) if path.is_relative_to(base)), str(path))


@cache
def keep(path, run, name):
    """Chép bằng chứng nằm ngoài ticket vào evidence/ của run, để còn mở được khi nguồn bị dọn hoặc ghi đè."""
    if path.is_relative_to(run.parents[1]) or path.stat().st_size > KEEP_BYTES:
        return path
    target, number = run / "evidence" / name, 1
    while target.exists() and target.read_bytes() != path.read_bytes():  # trùng tên nhưng khác nội dung
        number += 1
        target = target.with_name(f"{number}-{Path(name).name}")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(path, target)
    return target


def clean(text):
    """Bỏ mã màu và che email, mật khẩu, token. Giữ nguyên chỗ ngăn giữa các ý."""
    text = re.sub(r"\x1b\[[0-9;]*m", "", text)
    text = re.sub(r"[\w.%+'-]+@[\w-]+(?:\.[\w-]+)+", "<email>", text)
    return re.sub(rf"(?i)(bearer\s+|(?:password|mật khẩu|token|secret)[\"']?\s*[=:]\s*)(?:(?!{SPLIT})\S)+", r"\1<ẩn>", text)


# Ghi

def settle(a, old, plan):
    """Mã run, nhánh, môi trường và build giữ nguyên trong cả lượt chạy, nên lần ghi sau không cần nhập lại."""
    known = old[-1] if old else dict(plan, run_id=plan["run"]) if plan else {}
    for name, field in (("run", "run_id"), ("branch", "branch"), ("env", "environment"), ("build", "build")):
        given, before = getattr(a, name), known.get(field) or ""
        if given and before and given != before:
            raise ValueError(f"Run {a.run} đang dùng {field} {before}, khác {given}. Dùng lại giá trị cũ hoặc chọn mã run khác.")
        setattr(a, name, given or before)


def append(file, rows):
    before = file.read_text(encoding="utf-8-sig") if file.exists() else ""
    if file.exists() and next(csv.reader(before.splitlines()), None) != list(FIELDS):
        raise ValueError(f"{file.relative_to(ROOT)} không đúng mẫu chung, chọn mã run khác")
    file.parent.mkdir(parents=True, exist_ok=True)
    with file.open("a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, FIELDS, lineterminator="\n")
        if not before:
            writer.writeheader()
        elif not before.endswith("\n"):  # file từng bị sửa tay, ghi nối vào dòng cuối sẽ mất case
            f.write("\n")
        writer.writerows(rows)


def is_blank(folder, name):
    """File trong ticket còn nguyên mẫu, chưa ai viết."""
    path, template = folder / name, ROOT / "templates/ticket" / name
    if not path.is_file() or not template.is_file():
        return False
    text = path.read_bytes()
    return text.replace(folder.name.encode(), b"<TICKET>") == template.read_bytes() or sha256(text).hexdigest() in OLD_BLANKS


def free_document(folder, stem, ours=lambda path: False):
    """File Markdown được phép ghi. File người khác đã viết thì giữ nguyên và lấy bản -v2, -v3."""
    for number in count(1):
        path = folder / (f"{stem}.md" if number == 1 else f"{stem}-v{number}.md")
        if not path.exists() or is_blank(folder, path.name) or ours(path):
            return path


# Trình bày

def tally(rows):
    found = Counter(r["status"] for r in rows)
    return f"{sum(found.values())} case · " + " · ".join(f"{found[s]} {s}" for s in STATUSES if found[s])


def md(value, limit=300):
    text = one_line(value).replace("|", "\\|") or "—"
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + " …"


def evidence_links(rows, folder, start, *more):
    targets = []
    for files, links, _ in (evidence(row, folder, *more) for row in rows):
        targets += [os.path.relpath(p, start) if p.is_relative_to(ROOT) else str(p) for p in files] + links
    return " ".join(f"[{n}](<{t}>)" if " " in t else f"[{n}]({t})" for n, t in enumerate(targets, 1)) or "—"


def follow_up(items):
    """Bảng case cần xem. Các case cùng trạng thái và cùng nhóm lý do nằm chung một dòng."""
    groups = {}
    for item in items:
        groups.setdefault((item["status"], item["group"]), []).append(item)
    lines = ["| Case | Trạng thái | Expected | Actual hoặc lý do | Bằng chứng |", "|---|---|---|---|---|"]
    for (status, _), group in groups.items():
        first, alone = group[0], len(group) == 1
        names = ("" if alone else f"{len(group)} case: ") + ", ".join(i["case"] for i in group)
        lines.append(f"| {md(names, 5000)} | {status} | {md(first['expected'] if alone else '')} | "
                     f"{md(first['detail'])} | {first['links']} |")
    return lines


def run_section(folder, file):
    rows = read_rows(file)
    current, head, plan = latest(rows), rows[-1], read_plan(file.parent)
    when = max(filter(None, map(timestamp, rows)), default=None)
    variants = {key[2] for key in current}
    same = variants.pop() if len(variants) == 1 else ""  # cả run cùng một biến thể thì ghi một lần ở tiêu đề
    name = lambda key: label((*key[:2], "" if same else key[2]))
    title = [head["run_id"], f"build {head['build'] or 'chưa ghi'}", head["environment"], same,
             f"{when.astimezone(VN):%d/%m/%Y %H:%M}" if when else ""]
    lines = ["## " + " · ".join(filter(None, title)), "",
             f"{tally(current.values())} · [results.csv]({file.relative_to(folder)})"]
    if plan:
        lines += ["", retest_line(plan, current)]
    items, passed = [], []
    for key, row in current.items():
        if row["status"] == "PASS":
            passed.append(name(key))
            continue
        cause = CAUSES.get(row["cause"]) if row["status"] == "REVIEW" else None
        # Lỗi tự động thường chỉ khác nhau ở số hoặc mã. Mỗi FAIL giữ một dòng riêng vì có thể là một bug.
        group = key if row["status"] == "FAIL" else (cause, re.sub(r"\S*\d\S*", "#", row["actual"])[:120]) if cause else row["actual"]
        items.append(dict(case=name(key), status=row["status"], group=group, expected=row["expected"],
                          detail=": ".join(filter(None, (cause, row["actual"]))), links=evidence_links([row], folder, folder)))
    if items:
        lines += ["", *follow_up(items)]
    if passed:
        lines += ["", "PASS: " + ", ".join(passed)]
    return lines


def refresh_view(folder, branch):
    """Sinh lại 04-results-backend.md hoặc 04-results-ui.md, run mới nhất ở trên."""
    stem, title = VIEWS[branch]
    path = free_document(folder, stem, lambda p: MARK in p.read_text(encoding="utf-8"))
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    lines = [f"# {title}", "", MARK]
    for file in sorted(folder.glob("runs/*/results.csv"), key=lambda f: -f.stat().st_mtime):
        try:
            if read_rows(file)[0].get("branch") == branch:
                lines += ["", *run_section(folder, file)]
        except (ValueError, KeyError, IndexError) as exc:  # một run hỏng không làm mất bảng của run khác
            lines += ["", f"Không đọc được {file.relative_to(folder)}: {exc}"]
    at = old.find(f"\n{NOTE}")
    note = old[at:].strip() if at >= 0 else NOTE
    path.write_text("\n".join([*lines, "", note]) + "\n", encoding="utf-8")
    return path


def finish(folder, run, cases=None):
    """Phần kết của một lần ghi: sinh bảng đọc nhanh, in dòng cho HANDOFF và các case còn thiếu."""
    rows = read_rows(folder / "runs" / run / "results.csv")
    current, head, plan = latest(rows), rows[-1], read_plan(folder / "runs" / run)
    view = refresh_view(folder, head["branch"])
    print(f"\nDòng cho HANDOFF: {head['branch']} · {run} · build {head['build'] or 'chưa ghi'} · "
          f"{tally(current.values())} · [{view.name}]({view.name})")
    if plan:
        print(retest_line(plan, current))
    elif cases:
        done = {key[0] for key in current}
        left = list(dict.fromkeys(c["case_id"] for c in cases if c["case_id"] not in done))
        if left:
            print(f"Chưa có kết quả ở run này: {len(left)}/{len({c['case_id'] for c in cases})} case trong file test case, gồm "
                  + ", ".join(left[:10]) + (" …" if len(left) > 10 else "") + ". Case không chạy được thì ghi BLOCKED kèm lý do.")
