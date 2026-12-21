# MCP phục vụ QC

[Danh sách server đã lọc thông tin đăng nhập](servers.redacted.json) cập nhật ngày 21/12/2026. [Bảng kiểm tài khoản, quyền và plugin](../docs/QC-MCP-ACCESS-AUDIT.md) ghi kết quả đối chiếu theo skill.

## Cấu hình trên máy này

| Agent | MCP liên quan QC | Vị trí cấu hình |
|---|---:|---|
| Codex | 14 server Jira, Sheets, Confluence, DB và Airflow | `~/.codex/config.toml` |
| Antigravity | 15 server, gồm `clickhouse` global và 11 server DB/Airflow trong plugin QC | `~/.gemini/config/mcp_config.json` và plugin QC |
| Claude Code | 14 server tương ứng Codex, phạm vi user | `~/.claude.json` |

`node_repl` là công cụ riêng của Codex. `computer-use` đang tắt. Hai mục này không có cấu hình MCP tương ứng để chuyển sang agent khác. Các skill QC dùng chung qua liên kết do `scripts/sync.sh` quản lý.

Ba server Jira, Google Sheets và Confluence của Claude Code đã hoạt động trước lần đồng bộ này. 11 server DB/Airflow được thêm từ cấu hình Codex vào Claude Code ngày 21/12/2026. Lệnh `claude mcp list` trả Connected cho cả 14. Antigravity đã có 11 server DB/Airflow giống lệnh và tham số Codex. Một lượt đọc Confluence qua MCP trên Antigravity đã hoàn thành sau khi đổi wrapper. Lệnh `agy mcp list` chỉ hiển thị cấu hình global, vì vậy cần kiểm tra plugin và thử quyền từng flow trong phiên Antigravity. Trạng thái Connected hoặc enabled chưa xác nhận quyền đọc/ghi vào mọi project, bảng, collection hay môi trường.

## Tài khoản và secret

- Jira dùng thông tin tài khoản trong cấu hình local của Codex. Google Sheets dùng đường dẫn service account có sẵn. Confluence dùng token local qua wrapper. Secret và file khóa nằm ngoài repo.
- Antigravity Confluence hiện gọi wrapper local lấy cấu hình từ Codex. File cấu hình Antigravity không còn chứa token ở tham số khởi chạy. Khi đổi token Codex, khởi động lại phiên Antigravity và Claude Code rồi kiểm tra kết nối.
- Skill `generate-jira-bugs` có đường chạy CLI riêng. File `.env` cục bộ đã được tạo từ cấu hình Jira Codex, quyền file `0600` và nằm trong `.gitignore`. Không đưa file này vào Git hoặc tài liệu.
- Các server DB/Redis/Solr/Airflow dùng wrapper và secret file đang tồn tại trên máy. Bản cấu hình này phụ thuộc đường dẫn local, cần kiểm tra lại khi đổi máy.

## Kiểm tra

```bash
cd ~/Auto-project/qc-engineer-skills
bash scripts/sync.sh --check
claude mcp list
agy mcp list
```

`codex mcp list` có thể hiển thị biến môi trường hoặc tham số nhạy cảm. Chỉ dùng khi cần kiểm tra trực tiếp trên máy, không dán đầu ra vào ticket hay báo cáo. Khi thử một skill, xác minh quyền theo đúng ticket, tab Sheet, runbook và môi trường testing hoặc staging. Trước khi ghi ra hệ thống ngoài, thực hiện quy tắc trong [AGENTS.md](../AGENTS.md).
