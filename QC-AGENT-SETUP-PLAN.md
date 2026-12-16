# Kế hoạch setup 3 AI agent cho công việc QC Engineer

> Mục tiêu: dùng **Claude Code, Codex và Antigravity** như một đội QC. Mỗi agent làm đúng việc mình mạnh, dùng chung một bộ skill, rule và MCP, và bàn giao việc cho nhau qua file. Khi một agent hết quota, việc vẫn chạy tiếp.

Ngày lập: 2026-12-15 · Repo: `~/Auto-project/qc-engineer-skills`

---

## Mục lục

1. [Hiện trạng](#1-hiện-trạng)
2. [Phân vai các agent](#2-phân-vai-các-agent)
3. [Cấu trúc repo trung tâm](#3-cấu-trúc-repo-trung-tâm)
4. [Phase 0: Chuẩn bị](#4-phase-0-chuẩn-bị)
5. [Phase 1: Hợp nhất skill, rule và MCP](#5-phase-1-hợp-nhất-skill-rule-và-mcp)
6. [Phase 2: Quy trình bàn giao theo ticket](#6-phase-2-quy-trình-bàn-giao-theo-ticket)
   - [Phase 2.5 – Chọn model và tối ưu token](#phase-25--chọn-model-và-tối-ưu-token)
7. [Phase 3: Tự động điều phối (tùy chọn)](#7-phase-3-tự-động-điều-phối-tùy-chọn)
8. [Phase 4: Công cụ giao diện (tùy chọn)](#8-phase-4-công-cụ-giao-diện-tùy-chọn)
9. [Quy trình làm việc hằng ngày](#9-quy-trình-làm-việc-hằng-ngày)
10. [Quy tắc điều phối theo quota](#10-quy-tắc-điều-phối-theo-quota)
11. [Quy tắc an toàn](#11-quy-tắc-an-toàn)
12. [Checklist nghiệm thu](#12-checklist-nghiệm-thu)

---

## 1. Hiện trạng

| Hạng mục | Codex | Antigravity | Claude Code |
|---|---|---|---|
| Gói | Plus | (Gemini + Claude/GPT) | Team |
| Skill QC | 7 skill gốc tại `~/.codex/skills` | 6 skill bản convert tại `~/.gemini/config/plugins/qc-engineer-skills/skills` | **Chưa có** |
| MCP | 16 server (Jira, Sheets, Confluence, DB, Airflow, Redis, Solr...) | 11 server testing/staging trong plugin, cộng Jira, Sheets, Confluence ở global | **Chưa có** |
| File rule | `~/.codex/AGENTS.md` | `~/.gemini/GEMINI.md` | Chưa có `CLAUDE.md` |
| Chạy headless (CLI không cần giao diện) | `codex exec "<prompt>"` | `agy -p "<prompt>"` | `claude -p "<prompt>"` |

**Vấn đề:**
- Skill đang nằm ở 2 nơi. Bản Antigravity khác bản Codex ở phần mô tả công cụ browser, nên mỗi lần sửa phải sửa 2 chỗ và dễ lệch.
- Claude Code chưa gọi được Jira, Sheets hay DB.
- Chưa có cơ chế bàn giao việc giữa các agent.

---

## 2. Phân vai các agent

| Agent | Vai trò | Lý do | Skill chính |
|---|---|---|---|
| **Claude Code** (Team) | **Phân tích và review.** Việc cần suy luận sâu và viết chất lượng cao | Mạnh ở phân tích nghiệp vụ và viết tài liệu. Quota tuần thường dùng nhiều nhất nên cần để dành | `write-test-plan`, `write-test-cases`, review cuối, báo cáo |
| **Codex** (Plus) | **Chạy test backend.** Thao tác DB, Airflow, Jira | Đã có đủ MCP testing/staging và skill gốc | `test-data-generator`, `execute-testcases`, `generate-jira-bugs` |
| **Antigravity** | **Đọc tài liệu dài, chạy UI, làm dự phòng** | Có browser subagent, Gemini đọc được tài liệu dài, và có các lựa chọn Claude theo mục 6.4 | Đọc Jira/Confluence dài, `test-ui`, review chéo, thay Claude khi Claude hết quota |

> Chưa xác minh quota Claude trong Antigravity có độc lập với Claude Code hay không. Kiểm tra tại mục 6.8 trước khi chuyển việc vì quota.

---

## 3. Cấu trúc repo trung tâm

Repo `qc-engineer-skills` là **nguồn duy nhất** cho skill, rule và template. Các agent chỉ đọc skill từ đây qua symlink.

```
qc-engineer-skills/
├── QC-AGENT-SETUP-PLAN.md      # File này
├── AGENTS.md                   # Rule chung cho mọi agent (Codex đọc trực tiếp)
├── CLAUDE.md                   # Chỉ chứa: @AGENTS.md
├── GEMINI.md -> AGENTS.md      # Symlink cho Antigravity
├── .gitignore                  # Chặn .env, secrets, dữ liệu test thật
│
├── skills/                     # Nguồn skill DUY NHẤT
│   ├── write-test-plan/
│   ├── write-test-cases/
│   ├── test-data-generator/
│   ├── execute-testcases/
│   ├── test-ui/
│   └── generate-jira-bugs/
│
├── mcp/
│   ├── servers.redacted.json   # Danh sách MCP chuẩn (đã che secret)
│   └── README.md               # Cách thêm MCP cho từng agent
│
├── scripts/
│   ├── sync.sh                 # Symlink skills/ sang 3 agent
│   └── new-ticket.sh           # Tạo thư mục work/<TICKET>/ từ template
│
├── templates/
│   └── ticket/                 # Mẫu cho một ticket (xem Phase 2)
│
├── work/                       # Mỗi ticket một thư mục, dùng để bàn giao việc
│   └── YNMPECA-xxxx/
│
└── _archive/                   # Bản cũ: codex/, antigravity/ (giữ để tham chiếu)
```

---

## 4. Phase 0: Chuẩn bị

**Thời gian:** khoảng 15 phút.

```bash
cd ~/Auto-project/qc-engineer-skills

# 1. Backup cấu hình hiện tại của 3 agent
BK=~/agent-config-backup-$(date +%Y%m%d)
mkdir -p "$BK"
cp -R ~/.codex/skills "$BK/codex-skills"
cp ~/.codex/config.toml "$BK/codex-config.toml"
cp -R ~/.gemini/config/plugins/qc-engineer-skills "$BK/antigravity-plugin"
cp -R ~/.claude/skills "$BK/claude-skills" 2>/dev/null

# 2. Đưa repo vào git để theo dõi thay đổi skill
git init
cat > .gitignore <<'EOF'
.env
*.env
**/secrets/**
*mcp*config*.json
!*redacted*.json
work/**/03-data/*.real.*
.DS_Store
EOF
git add -A && git commit -m "Snapshot trước khi hợp nhất agent"
```

---

## 5. Phase 1: Hợp nhất skill, rule và MCP

**Thời gian:** khoảng nửa ngày.

### 5.1. Gom skill về `skills/`

1. Lấy **bản Codex làm gốc**, vì đó là bản đầy đủ, có thư mục `agents/openai.yaml`, scripts và tests:
   ```bash
   mkdir -p skills _archive
   for s in write-test-plan write-test-cases test-data-generator execute-testcases test-ui generate-jira-bugs; do
     cp -R "codex/skills/$s" "skills/$s"
   done
   git mv codex antigravity _archive/   # giữ lại để tham chiếu
   ```
   `hatch-pet` là skill riêng của app Codex nên giữ nguyên ở `~/.codex/skills`, không đưa vào repo.

2. **Viết lại các câu phụ thuộc công cụ cho trung lập.** Hiện bản Codex và bản Antigravity chỉ khác nhau ở các câu kiểu "dùng browser automation/CUA" và "dùng subagent `browser` của Antigravity". Thay bằng một câu dùng chung, ví dụ trong `skills/test-ui/SKILL.md`:
   ```markdown
   - Chỉ thao tác website cần test bằng công cụ browser automation của agent đang chạy
     (Codex: browser/CUA · Antigravity: subagent `browser` · Claude Code: Playwright MCP hoặc Claude in Chrome nếu đã cài);
     không dùng web search.
   ```
   Kiểm tra lại cả 4 skill có khác biệt: `execute-testcases`, `generate-jira-bugs`, `test-ui`, `write-test-cases`.
   ```bash
   diff -r _archive/codex/skills _archive/antigravity/qc-engineer-skills/skills
   ```

3. Thư mục `agents/` (chứa `openai.yaml` của Codex) **giữ nguyên**. Claude và Antigravity bỏ qua thư mục này nên không ảnh hưởng gì.

### 5.2. Script `scripts/sync.sh`

Script này symlink mỗi skill sang 3 agent, nên sửa skill ở một chỗ là cả 3 cùng nhận.

```bash
#!/usr/bin/env bash
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
TARGETS=(
  "$HOME/.claude/skills"
  "$HOME/.codex/skills"
  "$HOME/.gemini/config/plugins/qc-engineer-skills/skills"
)
STAMP=$(date +%Y%m%d-%H%M%S)

for target in "${TARGETS[@]}"; do
  mkdir -p "$target"
  for skill in "$REPO"/skills/*/; do
    name=$(basename "$skill")
    dest="$target/$name"
    # Thư mục thật (không phải symlink) thì đổi tên thành backup trước
    if [ -e "$dest" ] && [ ! -L "$dest" ]; then
      mv "$dest" "$dest.bak-$STAMP"
    fi
    ln -sfn "${skill%/}" "$dest"
    echo "✓ $dest -> ${skill%/}"
  done
done
```

```bash
chmod +x scripts/sync.sh && ./scripts/sync.sh
```

Lưu ý: nếu một agent không đọc skill qua symlink, đổi `ln -sfn` thành `rsync -a --delete` và chạy lại `sync.sh` mỗi khi sửa skill.

### 5.3. Rule chung: `AGENTS.md`

```markdown
# Rule chung cho mọi agent: QC Engineer

## Ngôn ngữ và văn phong
- Trả lời và viết tài liệu bằng tiếng Việt, ngắn gọn, dễ hiểu.

## Môi trường
- Chỉ thao tác trên môi trường **testing/staging**. Tuyệt đối không chạm production.
- Chỉ dùng MCP đã cấu hình để đọc/ghi Jira, Google Sheets, Confluence, DB.

## Ghi ra hệ thống ngoài
- MỌI thao tác ghi (tạo/sửa Jira, ghi Google Sheet, ghi DB, trigger Airflow)
  phải **preview và chờ người dùng xác nhận** trước khi thực hiện.

## Bàn giao giữa các agent
- Làm việc trong `work/<TICKET>/`.
- Luôn đọc `work/<TICKET>/HANDOFF.md` trước khi bắt đầu.
- Xong việc: cập nhật HANDOFF.md (đã làm gì, file đầu ra, bước tiếp theo, agent đề xuất, blocker).
- Không xóa hay ghi đè đầu ra của agent khác. Nếu cần sửa thì ghi chú lý do trong HANDOFF.md.

## Phân vai mặc định
- Claude Code: test plan, test cases, review cuối.
- Codex: test data, chạy testcase backend, tạo Jira bug.
- Antigravity: đọc tài liệu dài, chạy UI test, review chéo, dự phòng khi agent khác hết quota.
```

```bash
echo "@AGENTS.md" > CLAUDE.md
ln -s AGENTS.md GEMINI.md
```

Lưu ý: Codex đọc `AGENTS.md` ở thư mục project. Hãy kiểm tra Antigravity có đọc `GEMINI.md` (hoặc `AGENTS.md`) ở cấp project không bằng cách hỏi nó: "Rule ghi ra hệ thống ngoài của project này là gì?".

### 5.4. Thêm MCP cho Claude Code

Lấy cấu hình từ `~/.codex/config.toml`, chuyển sang định dạng JSON rồi thêm ở **scope user**. Secret giữ trong biến môi trường hoặc file ngoài repo, **không commit**.

Thứ tự ưu tiên:
1. **Bắt buộc:** `jira`, `google-sheets`, `confluence`. Claude cần đọc yêu cầu và ghi test case.
2. **Tùy chọn:** các MCP DB (`mysql_testing`, `clickhouse_testing`...), chỉ khi muốn Claude chạy hoặc kiểm tra dữ liệu thay Codex.

```bash
# Mẫu: thay command/args/env bằng giá trị trong ~/.codex/config.toml
claude mcp add-json --scope user jira '{
  "command": "npx",
  "args": ["-y", "<jira-mcp-package>"],
  "env": { "JIRA_URL": "...", "JIRA_TOKEN": "..." }
}'

claude mcp list   # kiểm tra trạng thái kết nối
```

Cập nhật `mcp/servers.redacted.json` làm danh sách chuẩn. Mỗi khi thêm MCP mới, thêm cho **cả 3 agent** theo bảng:

| Agent | Nơi cấu hình MCP |
|---|---|
| Claude Code | `claude mcp add-json --scope user ...` |
| Codex | `~/.codex/config.toml` |
| Antigravity | `~/.gemini/config/plugins/qc-engineer-skills/mcp_config.json` (testing/staging) hoặc `~/.gemini/config/mcp_config.json` (global) |

---

## 6. Phase 2: Quy trình bàn giao theo ticket

**Thời gian:** khoảng 1 giờ.

### 6.1. Template `templates/ticket/`

```
templates/ticket/
├── HANDOFF.md
├── 00-context.md        # Tóm tắt yêu cầu từ Jira/Confluence/BA
├── 01-test-plan.md
├── 02-test-cases.md     # Hoặc link Google Sheet
├── 03-data/             # Test data synthetic
├── 04-results.md        # Kết quả chạy backend + UI
└── 05-bugs.md           # Bug preview, kèm link Jira sau khi tạo
```

### 6.2. Mẫu `HANDOFF.md`

```markdown
# HANDOFF: <TICKET>

| Bước | Agent | Trạng thái | Đầu ra |
|---|---|---|---|
| 1. Thu thập context | Antigravity | ⬜ | 00-context.md |
| 2. Test plan | Claude | ⬜ | 01-test-plan.md |
| 3. Test cases | Claude | ⬜ | 02-test-cases.md |
| 3b. Review chéo test cases | Antigravity | ⬜ | ghi chú bên dưới |
| 4. Test data | Codex | ⬜ | 03-data/ |
| 5a. Chạy backend | Codex | ⬜ | 04-results.md |
| 5b. Chạy UI | Antigravity | ⬜ | 04-results.md |
| 6. Tạo bug Jira | Codex | ⬜ | 05-bugs.md |
| 7. Review cuối + báo cáo | Claude | ⬜ | tóm tắt bên dưới |

Trạng thái: ⬜ chưa làm · 🟡 đang làm · ✅ xong · ⛔ blocked

## Nhật ký
<!-- Mỗi agent thêm 1 mục khi xong việc -->
### [YYYY-MM-DD HH:mm] <Agent>: <Bước>
- Đã làm:
- File đầu ra:
- Bước tiếp theo / agent đề xuất:
- Blocker / câu hỏi cho người dùng:
```

### 6.3. Script `scripts/new-ticket.sh`

```bash
#!/usr/bin/env bash
set -euo pipefail
[ $# -eq 1 ] || { echo "Dùng: $0 <TICKET-ID>"; exit 1; }
REPO="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$REPO/work/$1"
[ -e "$DEST" ] && { echo "Đã tồn tại: $DEST"; exit 1; }
cp -R "$REPO/templates/ticket" "$DEST"
sed -i '' "s/<TICKET>/$1/g" "$DEST/HANDOFF.md"
echo "✓ Tạo $DEST"
```

---

## Phase 2.5 – Chọn model và tối ưu token

**Đã chạy benchmark vòng 1 · 16/12/2026. Chưa đạt điều kiện sang Phase 3.** Sau khi có HANDOFF.md, người nhận cần biết nên dùng agent nào, model nào và đọc những file nào để tiếp tục. Phase 2.5 đưa ra đề xuất có lý do. Người dùng chọn và khởi chạy agent. Phase 3 mới tự động gọi CLI.

**Mục tiêu** là giảm tổng token và thời gian trên mỗi đầu việc được QC chấp nhận, đồng thời giữ chất lượng nghiệp vụ. Tính cả chi phí đọc lại context, review, sửa sai và chuyển agent.

### 6.4. Kiểm kê model và công cụ

**Kết quả ngày 16/12/2026** trong [config/models.yaml](config/models.yaml)

| Agent | ID theo agent | Nguồn và cách đếm |
|---|---:|---|
| Codex | 9 | Cache cục bộ, chỉ lấy `visibility=list`. Xem thời điểm lấy cache ở `cache_at`. |
| Claude Code | 13 | Lệnh điều khiển `initialize` trả 14 lựa chọn. Gộp theo `resolvedModel` vì `default` và `sonnet` cùng trỏ tới `claude-sonnet-5-5`. |
| Antigravity | 20 | `agy models` liệt kê các biến thể suy luận thành ID riêng. |

Claude Code có 3 ID đã lưu `configured_effort`. Trường `efforts` ghi các mức CLI công bố theo từng ID. Haiku 4.5 chưa có thông tin này nên giữ `unknown`. Chưa chạy smoke test, xác minh quyền MCP hay phân cấp năng lực.

**Kiểm kê lại khi đổi tài khoản hoặc cập nhật CLI**

Chạy [scripts/discover-models.py](scripts/discover-models.py) từ gốc repo với Python 3, Ruby và các CLI đã đăng nhập. Xem danh sách ID thêm, bỏ trước khi lưu.

```bash
python3 scripts/discover-models.py
python3 scripts/discover-models.py --write
```

Script chỉ cập nhật danh mục model và `models_checked_on` khi cả ba nguồn trả về danh sách hợp lệ. Giữ kết quả benchmark của ID còn tồn tại. Khi đổi tài khoản, kiểm tra lại quyền, MCP, phiên bản CLI và `checked_on` riêng. Kiểm tra lại cả smoke test nếu quyền sử dụng thay đổi.

Cập nhật `config/models.yaml` theo từng tài khoản Codex, Claude Code và Antigravity. Với mỗi model, ghi ID thực tế, mức suy luận hỗ trợ, nhóm năng lực, cách chọn qua CLI hoặc giao diện, ngày kiểm tra và nguồn xác minh. Ghi riêng MCP, browser, quyền truy cập và giới hạn môi trường của agent. Phân biệt model được liệt kê với model đã chạy thử. Đánh dấu `unknown` nếu chưa xác minh.

| Cấp | Cách xử lý | Ví dụ QC |
|---|---|---|
| L0 | Script độc lập, không gọi LLM | Đếm dòng, kiểm ID, so schema, xuất CSV |
| L1 | Model nhẹ | Trích thông tin đã rõ, tóm tắt log đã lọc |
| L2 | Model cân bằng | Thiết kế TC, tạo fixture, đọc flow và đối chiếu AC |
| L3 | Model suy luận mạnh | Xử lý mâu thuẫn BA–Dev, logic tính giá, rủi ro dữ liệu và kết luận khó |

L0 là phương thức thực thi. Nếu agent đọc đầu ra script hoặc gọi MCP qua LLM, tính token của lượt đó. Xếp model theo kết quả thử tại mục 6.10, tránh suy đoán từ tên hoặc gói thuê bao.

### 6.5. Quy tắc chọn agent và model

Đã bổ sung [quy tắc chọn agent và model](rules/model-routing.md) và kiểm tra offline ngày 16/12/2026. Mục 5 trong file ghi kết quả kiểm ID, mô phỏng chuyển L3 và các trường hợp phải dừng. Với mỗi đầu việc, áp dụng theo thứ tự sau.

1. Đọc trạng thái, vướng mắc và đường dẫn phiên bản hiện hành trong `HANDOFF.md`. Xác định thao tác, dữ liệu, quyền và công cụ bắt buộc. Loại các agent thiếu điều kiện. Nếu không có lựa chọn phù hợp, ghi rõ phần bị chặn và việc độc lập vẫn có thể làm.
2. Dùng L0 cho phần có đáp án xác định. Chọn cấp thấp nhất đã đạt chất lượng cho phần còn lại. Dùng L3 ngay nếu sai sót có thể làm chấm sai luồng chính, ảnh hưởng nhiều bản ghi hoặc dẫn đến quyết định release sai.
3. Trong các lựa chọn đủ năng lực, ưu tiên agent đã có context phù hợp, sau đó xét quota ở mục 10 và chi phí bàn giao. Không tự chuyển sang agent khác để vượt giới hạn quyền.
4. Nếu kết quả thiếu căn cứ, chỉ chuyển phần lệch kèm nguồn liên quan lên cấp cao hơn. Nếu thiếu quyết định BA, thiếu build hoặc quyền, ghi `Need Confirm` hoặc `BLOCKED`. Dừng thử lại khi không có thêm bằng chứng. Khi chưa rõ thao tác ghi trước đó đã thành công hay chưa, kiểm tra trạng thái trước khi giao tiếp.
5. Lưu lý do chọn và kết quả thực tế vào nhật ký. Mọi thao tác ghi bên ngoài vẫn áp dụng quy tắc tại mục 11.

### 6.6. Ánh xạ 8 skill QC

Đã đối chiếu [config/skill-routing.yaml](config/skill-routing.yaml) với 8 skill và danh mục agent ngày 16/12/2026. Áp dụng [quy tắc 6.5](rules/model-routing.md) cho từng công đoạn. Giữ `model_id: null` đến khi có bằng chứng benchmark ở 6.10.

Đã kiểm tra cấu hình cho bốn tình huống. Kiểm cấu trúc bằng script dùng L0. Tính giá WS/MS cần L3. Codex chỉ dự phòng UI khi đủ điều kiện, thiếu build hoặc quyền ở cả hai agent thì ghi `BLOCKED`. Khi chưa rõ kết quả ghi, phải xác minh bằng thao tác đọc trước khi thử lại. Đây là kiểm tra tĩnh, chưa chạy bộ điều phối 6.9.

| Skill | Agent chính → dự phòng | Cấp mặc định | Khi cần L3 |
|---|---|---|---|
| `review-requirements` | Antigravity → Claude Code | L1 trích nguồn, L2 đối chiếu | Quyết định BA mâu thuẫn với đặc tả Dev |
| `write-test-plan` | Claude Code → Antigravity | L2 | Nhiều dịch vụ, ranh giới release chưa rõ |
| `write-test-cases` | Claude Code → Codex | L2 | Tính giá WS/MS, chuyển trạng thái phức tạp |
| `review-test-artifacts` | Antigravity → Codex | L0 kiểm cấu trúc, L2 review | Expected sai hoặc bỏ sót AC trọng yếu |
| `test-data-generator` | Codex → Antigravity | L2 sinh, L0 kiểm | Lịch sử hiệu lực, mapping nhiều DB |
| `execute-testcases` | Codex → Antigravity | L0 đối soát, L2 phân tích | Sai giá, sai phiên bản, chưa rõ tác động ghi |
| `test-ui` | Antigravity → Codex | L2 | Kết quả UI và bằng chứng nghiệp vụ mâu thuẫn |
| `generate-jira-bugs` | Codex → Claude Code | L0 kiểm trường, L1 soạn | Chưa rõ ảnh hưởng hoặc nguyên nhân phức tạp |

Kiểm tra lại công cụ trước mỗi lần chuyển. Với UI cần trình duyệt và phiên đúng vai trò. Với backend cần đúng MCP và hợp đồng chạy của flow. Khi review chéo, ưu tiên phiên độc lập với người viết.

### 6.7. Chọn context vừa đủ

Đã bổ sung [quy tắc chọn context](rules/context-policy.md) cho 8 skill và báo cáo cuối. Ngày 16/12/2026 đã đối chiếu 5 liên kết của YNMPECA-9513 và kiểm tra SHA-256 trên bản sao tạm của TC v2. Phát hiện được thay đổi nội dung dù giữ nguyên tên file. Bắt đầu từ phần “Tiếp tục từ đây”, hàng tiến độ liên quan và lần bàn giao gần nhất. Ưu tiên liên kết phiên bản hiện hành, kể cả khi tên khác file mẫu.

| Công việc | Đọc trước | Mở rộng khi cần |
|---|---|---|
| Rà yêu cầu | Ticket, AC, phạm vi và quyết định | Phiên bản FRD, technical spec, lịch sử sửa đổi |
| Viết TP/TC | Context, rule đã chốt, TP hiện hành nếu có | Đoạn nguồn liên quan đến từng nhánh |
| Review độc lập | AC gốc và TP/TC đang dùng | Quyết định BA, ghi chú review cũ sau lượt độc lập |
| Tạo data, chạy test | TC được chọn, fixture, expected, runbook | Schema, query và log theo ID hoặc thời gian |
| Log bug và báo cáo | Expected, actual, evidence, tập case đã chạy | Nguồn gốc của sai lệch và rủi ro chưa giải quyết |

Khi tài liệu dài hoặc dùng lại nhiều lần, tạo theo nhu cầu trong `work/<TICKET>/context/` các file `source-index.json`, `business-rules.md`, `technical-flow.md`, `decisions.md` và `glossary.md`. Chỉ mục ghi nguồn, phiên bản, mục và rule liên quan. Khi nguồn thay đổi, kiểm lại phần bị ảnh hưởng trước khi dùng bản tóm tắt.

### 6.8. Đo token và quota

Đã bổ sung [chính sách quota](config/quota-policy.yaml) theo mục 10, nhật ký cục bộ `work/<TICKET>/usage-log.jsonl` và [script báo cáo](scripts/usage-report.py). Xem [cách ghi và đọc số đo](rules/usage.md). Báo cáo dùng số liệu được nhập, chưa tự lấy quota từ tài khoản. Mỗi lượt ghi thời gian, mã lượt và bước, skill, agent, model đề xuất và thực tế, cấp suy luận, token vào/ra/cache nếu có, thời lượng, kết quả QC, lý do chuyển và nguồn số đo quota.

- Dùng `null` khi chưa có số đo. Ghi rõ cửa sổ quota, thời điểm đo và thời điểm reset nếu biết. Không quy đổi phần trăm quota thành token.
- Gộp theo mã công việc, loại lượt trùng và tính cả lượt thất bại. Tách số liệu theo nhà cung cấp khi cách đếm khác nhau. Không cộng cache hai lần.
- Chỉ lưu metadata đã lọc. Để log ngoài Git, không ghi prompt, token đăng nhập hoặc dữ liệu khách hàng.

### 6.9. Script đề xuất cách chạy

Đã triển khai [scripts/route-task.py](scripts/route-task.py) và [kiểm thử điều phối](tests/test_route_task.py). Chạy từ gốc repo bằng Python 3.10+ trên macOS/Linux với PyYAML hoặc Ruby. Script chỉ đọc file cục bộ và in JSON. Lệnh sau đề xuất cách viết lại TC trong hồ sơ YNMPECA-9513.

```bash
python3 scripts/route-task.py --ticket YNMPECA-9513 --skill write-test-cases --complexity high
```

Ví dụ đầu ra khi chưa xác minh model cụ thể trên máy.

```yaml
status: NEEDS_VERIFICATION
recommended_agent: claude_code
model_tier: L3
model_id: null
reason: "Agent chính theo skill. Độ phức tạp cao → L3."
fallback_agent: codex
context_files:
  - HANDOFF.md
  - requirements-01/00-context.md
  - requirements-01/00-need-confirm.csv
  - 01-test-plan-v2.md
  - 02-test-cases-v2.md
  - acceptance/sources.md
missing: ["Xác minh model L3 khả dụng và đạt benchmark trước khi chạy."]
```

Đường dẫn tính từ thư mục ticket. Kiểm tra file có thật và báo rõ nếu tác vụ yêu cầu khác bước hiện tại. Với YNMPECA-9513, bước 5b thiếu build và quyền đăng nhập phải trả về `BLOCKED` dù còn nhiều quota. Script chỉ đề xuất, không tự gọi agent hay ghi vào các hệ thống ngoài.

**Cách kiểm tra đề xuất**

```bash
# UI bị chặn trong HANDOFF của 9513
python3 scripts/route-task.py --ticket YNMPECA-9513 --skill test-ui

# Mô phỏng Claude Code hết quota, Codex đã dùng 40%
python3 scripts/route-task.py --ticket YNMPECA-9513 --skill write-test-cases --complexity high --quota claude_code=100 --quota codex=40

# Kiểm tra cấu trúc độc lập
python3 scripts/route-task.py --ticket YNMPECA-9513 --skill review-test-artifacts --stage check_structure
```

- Xem tên công đoạn `--stage` và mã `--risk` trong [skill-routing.yaml](config/skill-routing.yaml). Rủi ro chỉ định hoặc `--complexity high` yêu cầu L3. Không tự suy ra nghiệp vụ từ nội dung ticket.
- Script đọc quota trong usage-log của ticket. `--quota AGENT=PERCENT` thay số liệu của agent cho lần đề xuất này. Nếu có nhiều cửa sổ, nhập từng cửa sổ và dùng mức đã dùng cao nhất. Xác minh độ mới và hạn mức dùng chung trước khi chuyển.
- Dùng `--exclude AGENT` để loại phiên không khả dụng. Khai báo từng MCP cần dùng bằng `--require-mcp SERVER`. Chỉ thêm `--verified-mcp AGENT=SERVER` khi đã kiểm tra quyền thực tế. Backend cần MCP theo flow. Khi chạy UI, chỉ thêm `--environment testing` hoặc `--environment staging`, `--build-ready` và `--browser AGENT` khi đã xác minh build và phiên đúng vai trò. Các cờ không xóa trạng thái ⛔ trong HANDOFF.
- `BLOCKED` yêu cầu xem missing và excluded. `SCRIPT_ONLY` dành cho L0. `NEEDS_VERIFICATION` chỉ đề xuất agent và cấp. `RECOMMENDED` có ID khi danh mục ghi đúng tier và smoke_test là `passed`. Đọc warnings và checks trước khi quyết định. Mọi trạng thái đều không tự thực thi.

### 6.10. Benchmark và quyết định chuyển Phase 3

Xem [báo cáo benchmark vòng 1](benchmark-report.md). Hai cách cùng đạt 2/3 mẫu. Cần bổ sung kiểm routing 9508 và đo lại trước khi áp dụng rộng. Chạy cùng đầu vào và phiên bản nguồn ở hai chế độ, một lượt theo cách hiện tại và một lượt theo đề xuất. Dùng phiên mới cho mỗi lượt và cùng đáp án QC để đối chiếu.

| Mẫu | Kết quả cần giữ |
|---|---|
| 9513 · Dynamic Field | Phân biệt trần 5.000 và 10.000 theo vai trò, ghi đúng 5 case UI bị chặn |
| 08-F01 · Mobile Price | Phân biệt xử lý lại cùng dữ liệu với thoát sớm khi DONE, giữ assertion khi gộp case |
| 9508 · Voucher | Tách routing voucher và variation, chỉ rõ phần chưa đủ căn cứ để kết luận dữ liệu cuối |

Đo token và thời gian trên mỗi đầu việc được chấp nhận, số lần phải làm lại, số lần chuyển model và lỗi quan trọng bị bỏ sót. So sánh theo cùng loại công việc. Chỉ áp dụng rộng nếu không phát sinh lỗi nghiêm trọng, không giảm chất lượng và có lợi ích đo được về token hoặc thời gian. Nếu thiếu số liệu, ghi rõ phần chưa thể kết luận.

---

## 7. Phase 3: Tự động điều phối (tùy chọn)

Chỉ triển khai khi quy trình bàn giao đã ổn định **1–2 tuần**, kết quả Phase 2.5 đạt tiêu chí ở mục 6.10 và việc chuyển thủ công vẫn tốn thời gian. Dùng đề xuất của `route-task.py` để chọn agent, model và dữ liệu đầu vào trước khi gọi CLI.

Ý tưởng: **Claude Code làm điều phối**, giao việc cho Codex và Antigravity qua CLI headless. Cả hai CLI này đã được kiểm tra có chế độ headless trên máy.

```bash
# Claude gọi Codex sinh test data cho ticket
codex exec "Đọc work/YNMPECA-9432/HANDOFF.md và 02-test-cases.md, dùng skill test-data-generator \
tạo data vào 03-data/, sau đó cập nhật HANDOFF.md. Không ghi ra hệ thống ngoài."

# Claude gọi Antigravity tóm tắt tài liệu dài
agy -p "Đọc Jira YNMPECA-9432 và các trang Confluence liên quan, tóm tắt yêu cầu vào \
work/YNMPECA-9432/00-context.md theo mẫu, rồi cập nhật HANDOFF.md." --output-format text
```

Có thể đóng gói thành một skill `dispatch` cho Claude. Skill này đọc HANDOFF.md, tìm bước tiếp theo, gọi đúng CLI theo bảng phân vai và quy tắc quota.

Lưu ý:
- Việc điều phối **cũng tốn quota Claude**. Chỉ giao việc lớn, đừng chia nhỏ quá.
- **Không** dùng `--dangerously-skip-permissions` hoặc chế độ tự động duyệt với các bước ghi Jira, Sheet hoặc DB.
- Không nên dùng framework multi-agent kiểu LangGraph hay CrewAI. Chúng gọi API trả phí theo token, không dùng được quota subscription bạn đang có.

---

## 8. Phase 4: Công cụ giao diện (tùy chọn)

| Công cụ | Dùng để | Đánh giá cho QC |
|---|---|---|
| **VS Code / tmux** | Mỗi agent một terminal, chạy song song | Đủ dùng. Nên bắt đầu từ đây |
| **Orca** (stablyai, MIT) | App desktop chạy nhiều CLI agent song song, mỗi agent một git worktree, review diff, xem usage và giờ reset của Claude/Codex | Đáng thử để thay terminal và app theo dõi usage. Worktree ít lợi với việc QC vì chủ yếu viết tài liệu và chạy test, không sửa code. Chưa xác nhận Orca hỗ trợ Antigravity |
| **App theo dõi usage** (đang dùng) | Xem % quota 5h/tuần của cả 3 | Giữ nguyên, dùng để ra quyết định ở mục 10 |

Orca, VS Code hay tmux chỉ là **giao diện để chạy agent**. Chúng không thay repo, AGENTS.md, HANDOFF.md hay quy tắc điều phối.

---

## 9. Quy trình làm việc hằng ngày

### 9.1. Cho một ticket

Sau khi triển khai Phase 2.5, dùng mục 6.9 trước mỗi lần giao việc, kiểm tra công cụ và quota, rồi ghi kết quả theo mục 6.8. Sơ đồ dưới đây là phân công mặc định.

```
./scripts/new-ticket.sh YNMPECA-xxxx
        │
[1] Antigravity (Gemini) ─ đọc Jira/Confluence/BA ───────────► 00-context.md
[2] Claude ─ write-test-plan ────────────────────────────────► 01-test-plan.md
[3] Claude ─ write-test-cases ───────────────────────────────► 02-test-cases.md (+ Sheet)
[3b] Antigravity ─ review chéo test cases (thiếu case? sai expected?)
[4] Codex ─ test-data-generator ─────────────────────────────► 03-data/
[5a] Codex ─ execute-testcases (DB/Airflow) ─┐
[5b] Antigravity ─ test-ui (browser) ────────┴─ song song ───► 04-results.md
[6] Codex ─ generate-jira-bugs: preview → BẠN XÁC NHẬN → tạo ─► 05-bugs.md
[7] Claude ─ review cuối, báo cáo, chốt HANDOFF ✅
```

Câu mở đầu dùng cho mọi agent:
> "Làm bước **<N>** cho ticket **<ID>**. Đọc `work/<ID>/HANDOFF.md` trước, xong thì cập nhật nhật ký."

### 9.2. Chạy nhiều ticket song song

Chạy so le để không agent nào phải chờ:

| Thời điểm | Claude | Codex | Antigravity |
|---|---|---|---|
| Sáng | Ticket A: test cases | Ticket B: chạy backend | Ticket C: đọc tài liệu |
| Chiều | Ticket C: test plan | Ticket A: test data | Ticket B: chạy UI |

---

## 10. Quy tắc điều phối theo quota

Các ngưỡng dưới đây là đề xuất thử nghiệm cho Phase 2.5. Đọc **phần trăm đã dùng** trong từng cửa sổ mà tài khoản cung cấp. Nếu nhiều giới hạn cùng áp dụng, chọn mức hạn chế nhất. Ghi riêng nguồn và thời điểm cập nhật.

| Quota đã dùng | Cách phân công |
|---|---|
| Dưới 50% | Ưu tiên chuyên môn, công cụ và context sẵn có |
| Từ 50% đến dưới 75% | Tăng sử dụng L0 và L1 cho phần có thể kiểm chứng |
| Từ 75% đến dưới 90% | Cân nhắc agent dự phòng đủ quyền và đủ năng lực, kể cả chi phí đọc lại |
| Từ 90% đến dưới 100% | Giữ dung lượng còn lại cho bước quan trọng cần đúng model hoặc công cụ đó |
| Hết quota | Ghi bước đã làm, bằng chứng và việc còn lại vào HANDOFF.md. Chuyển agent đủ điều kiện hoặc chờ reset |
| Chưa có số liệu | Ghi `unknown`, chọn theo năng lực và công cụ, không suy đoán quota |

Kiểm tra khả năng dùng chung hạn mức giữa các model hoặc agent trước khi chuyển. Hiệu chỉnh ngưỡng bằng dữ liệu ở mục 6.10. Không hạ cấp tác vụ rủi ro cao chỉ để tiết kiệm quota.

---

## 11. Quy tắc an toàn

- **Không commit secret.** Chỉ commit file `*.redacted.json`. Token để trong env hoặc config local.
- **Chỉ dùng testing/staging.** Ghi rõ trong AGENTS.md và trong từng skill.
- **Mọi thao tác ghi ra hệ thống ngoài** (Jira, Sheet, DB, Airflow) phải preview và được bạn xác nhận.
- **Test data là synthetic.** Không đưa dữ liệu khách hàng thật vào `work/`.
- Khi sửa skill: sửa trong `skills/`, chạy thử trên 1 agent, rồi `git commit`. Symlink sẽ cập nhật cho cả 3 agent.

---

## 12. Checklist nghiệm thu

**Phase 0–1**
- [ ] Đã backup cấu hình 3 agent, repo đã `git init`
- [ ] `skills/` có 8 skill, câu mô tả công cụ đã trung lập
- [ ] `./scripts/sync.sh` chạy xong; `ls -la ~/.claude/skills ~/.codex/skills ~/.gemini/config/plugins/qc-engineer-skills/skills` thấy symlink
- [ ] Mỗi agent liệt kê được 8 skill QC (hỏi: "Bạn có những skill nào?")
- [ ] `claude mcp list` thấy `jira`, `google-sheets`, `confluence` đã kết nối
- [ ] Cả 3 agent trả lời đúng câu: "Rule ghi ra hệ thống ngoài của project này là gì?"

**Phase 2**
- [ ] `./scripts/new-ticket.sh TEST-1` tạo đủ thư mục và file mẫu
- [ ] Chạy thử trọn quy trình 7 bước cho 1 ticket thật; HANDOFF.md có đủ nhật ký của 3 agent

**Phase 2.5 – Chọn model và tối ưu token**

- [x] 6.4 · Có danh sách model, công cụ và ngày xác minh cho ba agent.
- [x] 6.5 · Thử chọn L0, chuyển lên L3 và dừng đúng khi thiếu căn cứ.
- [x] 6.6 · Cả 8 skill có lựa chọn chính, dự phòng và điều kiện sử dụng.
- [x] 6.7 · Dùng đúng phiên bản theo HANDOFF.md và phát hiện nguồn đã thay đổi.
- [x] 6.8 · Báo cáo phân biệt số 0 với dữ liệu thiếu, tính cả lượt thử lại và loại bản ghi trùng.
- [x] 6.9 · Thử quota cạn, quota chưa biết, thiếu MCP, thiếu build và không có agent phù hợp.
- [x] 6.10 · Đối chiếu ba bộ mẫu với cách làm hiện tại, ghi chất lượng, thời gian, token và quyết định triển khai.

**Đánh giá sau 1–2 tuần**
- [ ] Không agent nào chạm giới hạn tuần trước ngày reset
- [ ] Thời gian xử lý mỗi ticket giảm so với trước
- [ ] Quyết định có làm Phase 3 (tự động điều phối) và Phase 4 (Orca) hay không
