> **Bản lưu ngày 24/12/2026, không còn cập nhật.** Nội dung hiện hành ở `docs/ARCHITECTURE.md`. Link bên dưới theo cấu trúc cũ.

# Cẩm nang cấu hình agent, plugin và MCP

[Quay lại quy trình QC](../README.md) · [1. Đồng bộ skill](#sync) · [2. Server](#servers) · [3. Tài khoản](#access) · [4. Xử lý lỗi](#check) · [5. Phiên bản cũ](#history)

<a id="sync"></a>
## 1. Đồng bộ skill trên máy

Mở repo trên macOS với Bash, Python 3.10 trở lên và PyYAML hoặc Ruby cho router. [AGENTS.md](../AGENTS.md) là quy tắc chung. Claude Code nhập file này qua CLAUDE.md, Antigravity dùng liên kết GEMINI.md. Khi mở repo khác cần kiểm tra quy tắc của workspace đó.

```bash
cd ~/Auto-project/qc-engineer-skills
bash scripts/sync.sh --check
```

Với 12 skill trên ba agent, kỳ vọng 36 liên kết. Nếu thiếu, xem `bash scripts/sync.sh --dry-run` rồi chạy `bash scripts/sync.sh` và kiểm lại. Bản cũ trùng tên được lưu tại `~/.qc-engineer-skills-backups/<lần chạy>/<agent>/`. Các skill cá nhân khác được giữ nguyên.

Chỉnh [nguồn chung](../skills/) một lần cho cả ba agent. Khi thêm skill hoặc di chuyển repo, đồng bộ lại. Đích cài là `~/.codex/skills/`, `~/.claude/skills/` và `~/.gemini/config/plugins/qc-engineer-skills/skills/`.

<a id="servers"></a>
## 2. Server theo môi trường

[Danh sách server đã lọc thông tin đăng nhập](servers.redacted.json) cập nhật ngày 21/12/2026. [Bảng kiểm tài khoản, quyền và plugin](../docs/QC-MCP-ACCESS-AUDIT.md) ghi kết quả đối chiếu theo skill.

| Nhóm | Tên server | Công việc |
|---|---|---|
| Nguồn nghiệp vụ | `jira`, `confluence`, `google_sheets` (Codex) hoặc `google-sheets` | Đọc issue, Wiki, tab và vùng testcase |
| Testing | `clickhouse_testing`, `mongodb_testing`, `mysql_testing`, `airflow_testing` | Kiểm schema, dữ liệu và job theo runbook |
| Staging · dữ liệu | `clickhouse_staging`, `redis_identity_staging`, `redis_topicpost_staging`, `redis_ecishops_staging` | Đối soát truy vấn và key của flow |
| Staging · tìm kiếm | `solr_master_staging`, `solr_topic_staging`, `solr_eci_staging` | Kiểm chỉ mục theo dịch vụ |

Antigravity đặt ba MCP nguồn ở global và 11 MCP còn lại ở `~/.gemini/config/plugins/qc-engineer-skills/mcp_config.json`. Kiểm tra môi trường của `clickhouse` global trước khi dùng.

### Vị trí cấu hình

| Agent | MCP liên quan QC | Vị trí cấu hình |
|---|---:|---|
| Codex | 14 server Jira, Sheets, Confluence, DB và Airflow | `~/.codex/config.toml` |
| Antigravity | 15 server, gồm `clickhouse` global và 11 server DB/Airflow trong plugin QC | `~/.gemini/config/mcp_config.json` và plugin QC |
| Claude Code | 14 server tương ứng Codex, phạm vi user | `~/.claude.json` |

`node_repl` là công cụ riêng của Codex. `computer-use` đang tắt. Hai mục này không có cấu hình MCP tương ứng để chuyển sang agent khác. Các skill QC dùng chung qua liên kết do `scripts/sync.sh` quản lý.

Ba server Jira, Google Sheets và Confluence của Claude Code đã hoạt động trước lần đồng bộ này. 11 server DB/Airflow được thêm từ cấu hình Codex vào Claude Code ngày 21/12/2026. Lệnh `claude mcp list` trả Connected cho cả 14. Antigravity đã có 11 server DB/Airflow giống lệnh và tham số Codex. Một lượt đọc Confluence qua MCP trên Antigravity đã hoàn thành sau khi đổi wrapper. Lệnh `agy mcp list` chỉ hiển thị cấu hình global, vì vậy cần kiểm tra plugin và thử quyền từng flow trong phiên Antigravity. Trạng thái Connected hoặc enabled chưa xác nhận quyền đọc/ghi vào mọi project, bảng, collection hay môi trường.

<a id="access"></a>
## 3. Tài khoản và quyền truy cập

- Jira dùng thông tin tài khoản trong cấu hình local của Codex. Google Sheets dùng đường dẫn service account có sẵn. Confluence dùng token local qua wrapper. Giữ thông tin xác thực ngoài Git.
- Antigravity Confluence hiện gọi wrapper local lấy cấu hình từ Codex. File cấu hình Antigravity không còn chứa token ở tham số khởi chạy. Khi đổi token Codex, khởi động lại phiên Antigravity và Claude Code rồi kiểm tra kết nối.
- Skill `generate-jira-bugs` có đường chạy CLI riêng. File `.env` cục bộ đã được tạo từ cấu hình Jira Codex, quyền file `0600` và nằm trong `.gitignore`. Không đưa file này vào Git hoặc tài liệu.
- Các server DB/Redis/Solr/Airflow dùng wrapper và secret file đang tồn tại trên máy. Bản cấu hình này phụ thuộc đường dẫn local, cần kiểm tra lại khi đổi máy.

<a id="check"></a>
## 4. Kiểm tra và xử lý lỗi

```bash
cd ~/Auto-project/qc-engineer-skills
bash scripts/sync.sh --check
agy plugin list
```

`codex mcp list` có thể hiển thị biến môi trường hoặc tham số nhạy cảm. Chỉ dùng khi cần kiểm tra trực tiếp trên máy, không dán đầu ra vào ticket hay báo cáo. Khi thử một skill, xác minh quyền theo đúng ticket, tab Sheet, runbook và môi trường testing hoặc staging. Trước khi ghi ra hệ thống ngoài, thực hiện quy tắc trong [AGENTS.md](../AGENTS.md).

Nếu Antigravity trong một cuộc hội thoại báo không có quyền Wiki, mở cuộc hội thoại mới trong repo sau khi cấu hình MCP đã được cập nhật. Yêu cầu đọc đúng URL hoặc `pageId` bằng MCP `confluence`. Phân biệt công cụ không có trong phiên với lỗi 401/403 từ trang cụ thể. Antigravity CLI đã đọc được Jira `YNMPECA-9526` và Confluence `335446344` ngày 21/12/2026; điều này chưa xác minh trạng thái của mọi cuộc hội thoại trong ứng dụng Antigravity.


| Triệu chứng | Kiểm tra tiếp |
|---|---|
| Thiếu skill trong phiên | Kiểm symlink và plugin, mở lại phiên trong đúng repo. |
| Jira đọc được nhưng Wiki bị chặn | Dùng MCP confluence đọc đúng pageId. Ghi mã lỗi và trang bị ảnh hưởng. |
| Sheet đọc được nhưng không sửa dropdown | Kiểm quyền chỉnh sửa và khả năng xử lý validation của MCP. |
| DB đã kết nối nhưng truy vấn lỗi | Kiểm đúng alias, môi trường, quyền trên bảng và runbook của ticket. |

<a id="history"></a>
## 5. Phiên bản cũ và cách đối chiếu

| Bản lưu | Nội dung khi sao lưu | Cách đối chiếu hiện nay |
|---|---|---|
| [Codex MCP ngày 14/12/2026](../_archive/codex/mcp/README.md) | 16 server gồm 14 MCP QC, node_repl bật và computer-use tắt. Bản JSON đã che biến môi trường. | Dùng danh sách hiện hành ở mục 2 để chọn server. |
| [Codex skills](../_archive/codex/skills/README.md) | 8 skill gồm rà yêu cầu, viết TP, viết TC, review, tạo data, backend, UI và bug. Có scripts, references và tests. | Bộ hiện tại bổ sung tiếp nhận ticket, điều phối, retest và báo cáo. |
| [Plugin Antigravity](../_archive/antigravity/README.md) | Bản chuyển đổi ban đầu có 6 skill gồm TP, TC, data, backend, UI và bug. 11 MCP nằm trong plugin. Ba MCP nghiệp vụ dùng cấu hình global. | Dùng liên kết từ nguồn chung theo mục 1. Skill hatch-pet thuộc ứng dụng Codex. |

Các đường dẫn trong bản lưu phản ánh cấu trúc tại thời điểm sao lưu. Tra [danh sách 12 skill hiện hành](../README.md#skills) để chạy công việc mới.
