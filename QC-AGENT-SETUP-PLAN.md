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
| **Antigravity** | **Đọc tài liệu dài, chạy UI, làm dự phòng** | Có browser subagent, Gemini đọc được tài liệu dài, và có quota Claude/GPT riêng | Đọc Jira/Confluence dài, `test-ui`, review chéo, thay Claude khi Claude hết quota |

> Antigravity có quota **model Claude riêng**. Khi Claude Team gần hết quota, chọn model Claude trong Antigravity để tiếp tục viết hoặc phân tích mà không đổi chất lượng nhiều.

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

## 7. Phase 3: Tự động điều phối (tùy chọn)

Chỉ làm khi Phase 1 và 2 đã chạy ổn **1–2 tuần** và bạn vẫn thấy mất công copy kết quả giữa các agent.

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

Xem quota trên app theo dõi usage trước mỗi phiên làm việc.

| Tình huống | Hành động |
|---|---|
| Claude 5h > 80% | Chuyển việc viết/phân tích sang **Antigravity với model Claude** |
| Claude tuần > 85% | Claude **chỉ review cuối**. Antigravity lo phần soạn thảo |
| Codex 5h hoặc tuần > 80% | Chuyển việc chạy test sang **Antigravity**, vì đã có MCP testing/staging |
| Antigravity Gemini còn nhiều | Ưu tiên dồn việc đọc tài liệu dài và review chéo vào đây |
| Sắp reset cửa sổ 5h | Dùng nốt quota còn lại cho việc nhỏ. Việc nặng để sau khi reset |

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
- [ ] `skills/` có 6 skill, câu mô tả công cụ đã trung lập
- [ ] `./scripts/sync.sh` chạy xong; `ls -la ~/.claude/skills ~/.codex/skills ~/.gemini/config/plugins/qc-engineer-skills/skills` thấy symlink
- [ ] Mỗi agent liệt kê được 6 skill QC (hỏi: "Bạn có những skill nào?")
- [ ] `claude mcp list` thấy `jira`, `google-sheets`, `confluence` đã kết nối
- [ ] Cả 3 agent trả lời đúng câu: "Rule ghi ra hệ thống ngoài của project này là gì?"

**Phase 2**
- [ ] `./scripts/new-ticket.sh TEST-1` tạo đủ thư mục và file mẫu
- [ ] Chạy thử trọn quy trình 7 bước cho 1 ticket thật; HANDOFF.md có đủ nhật ký của 3 agent

**Đánh giá sau 1–2 tuần**
- [ ] Không agent nào chạm giới hạn tuần trước ngày reset
- [ ] Thời gian xử lý mỗi ticket giảm so với trước
- [ ] Quyết định có làm Phase 3 (tự động điều phối) và Phase 4 (Orca) hay không
