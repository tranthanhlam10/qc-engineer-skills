# Kiểm kê MCP, plugin và quyền cho bộ QC

Ngày đối chiếu 21/12/2026. [Danh sách server](../../mcp/servers.redacted.json) chỉ ghi tên và trạng thái bật, không chứa token hoặc mật khẩu.

## Đã đồng bộ trên máy

| Thành phần | Codex | Antigravity | Claude Code | Kết quả |
|---|---|---|---|---|
| Jira, Google Sheets, Confluence | Có | Có trong global config | Có trong user config | Claude báo Connected. Quyền theo đối tượng cần thử khi dùng. |
| ClickHouse, MongoDB, MySQL testing và Airflow testing | Có | Có trong plugin QC | Đã thêm từ Codex | Claude báo Connected. Quyền query và chạy job chưa được xác minh theo flow. |
| Redis Identity, TopicPost, ECIshops staging | Có | Có trong plugin QC | Đã thêm từ Codex | Claude báo Connected. Quyền thao tác key chưa được xác minh. |
| Solr Master, Topic, ECI staging | Có | Có trong plugin QC | Đã thêm từ Codex | Claude báo Connected. Quyền query/update chưa được xác minh. |
| ClickHouse staging | Có | Có trong plugin QC | Đã thêm từ Codex | Claude báo Connected. Quyền query chưa được xác minh. |
| Skill QC | 12 liên kết | 12 liên kết trong plugin QC | 12 liên kết | `sync.sh --check` xác nhận 36/36. |

Claude Code dùng 14 MCP local ở phạm vi user. Antigravity có thêm server ClickHouse global nên có 15 tên cấu hình. Cấu hình MCP/plugin của hai agent không dùng chung định dạng. Đã dùng tên và lệnh MCP tương ứng, giữ các plugin sẵn có. Plugin `gsheets` của Antigravity tồn tại nhưng quyền và khả năng thao tác validation/table chưa được kiểm chứng. Các plugin Codex như Postman hoặc connector của ứng dụng không được sao chép vào Claude và Antigravity vì cơ chế cài đặt và đăng nhập riêng. Postman MCP trong Codex hiện báo chưa đăng nhập và không phải đầu vào bắt buộc của 12 skill QC.

## Chỗ cần tài khoản hoặc quyền khi chạy skill

| Skill / bước | Cần truy cập | Đã kiểm tra cấu hình | Cần xác minh theo ticket |
|---|---|---|---|
| `review-requirements`, `write-test-plan`, `write-test-cases`, `review-test-artifacts` | Jira và Confluence đọc; Sheets đọc cho TC hoặc review | Có MCP trên ba agent | Project Jira, space/page Wiki, đúng spreadsheet/tab. Sheets ghi và chỉnh validation chỉ khi được giao thao tác đó. |
| `import-existing-ticket`, `qc-pipeline` | Quyền đọc nguồn ticket được dẫn | Có các MCP liên quan | Link, phiên bản, quyền từng nguồn và môi trường. |
| `test-data-generator` | DB/MCP đọc schema và routing | Wrapper/secret file tồn tại | Database, bảng/collection, môi trường và quyền đọc. Seed cần quyền ghi và phạm vi dữ liệu riêng. |
| `execute-testcases` | MySQL, ClickHouse, MongoDB hoặc Airflow theo runbook | MCP testing có trên ba agent | Flow, quyền đọc/ghi, DAG và owned IDs theo runbook. Staging cần xác minh riêng. |
| `test-ui` | Browser, tài khoản đúng role; Sheets khi ghi kết quả | MCP Sheets có; browser của từng agent khác nhau | URL/build, login role và quyền ghi đúng cột execution. |
| `generate-jira-bugs` | Jira đọc task, tìm trùng, tạo issue và link | MCP Jira có; `.env` local cho CLI đã tạo | Quyền tạo/link trong project và xác nhận phạm vi từng lần ghi. |
| `generate-qa-signoff-report` | Sheets đọc execution, Jira đọc bug nếu dùng JQL | Có MCP trên ba agent | Sheet/tab/run, JQL và quyền đọc issue trong phạm vi báo cáo. |
| `retest-failed-cases` | Quyền của nhánh backend hoặc UI tương ứng | MCP đã cấu hình | Run gốc, build mới, quyền và điều kiện mở BLOCKED. |

## Giới hạn xác minh

`claude mcp list` trả Connected cho 14 server local. `agy mcp list` hiển thị bốn server global, còn 11 server nằm trong plugin QC và đã được đối chiếu lệnh, tham số với Codex. Sau khi đổi wrapper, Antigravity CLI đã đọc Jira `YNMPECA-9526` và trang Confluence `335446344` bằng MCP. Các kiểm tra này chưa xác nhận quyền trên mọi ticket, bảng hoặc môi trường. Codex có một số công cụ riêng như `node_repl`, browser và connector plugin. Skill đã mô tả cách dùng browser theo từng agent; các công cụ này không được sao chép như MCP stdio.

Khi thử quyền, dùng thao tác đọc trên testing hoặc staging trước. Với Sheets cần kiểm tab, vùng dữ liệu và quyền cập nhật nếu cần viết TC hoặc execution. Với Jira cần phân biệt quyền đọc với quyền tạo/link bug. Với DB/Airflow cần xác minh đúng flow và runbook. Ghi kết quả trong HANDOFF của ticket. Nếu server Connected nhưng bị từ chối trên một đối tượng, ghi rõ đối tượng và quyền còn thiếu. Không dùng tài khoản production.

## Thay đổi local và sao lưu

- Claude Code đã được thêm 11 MCP vào `~/.claude.json` ở phạm vi user. Bản sao cấu hình trước khi đổi nằm trong `~/.claude/` với tên bắt đầu `qc-mcp-backup-`.
- Antigravity Confluence được chuyển sang wrapper đọc cấu hình Codex để bỏ token trực tiếp khỏi cấu hình Antigravity. Bản sao trước khi đổi nằm cạnh file cấu hình với tên bắt đầu `mcp_config.backup-`.
- `.env` của skill Jira được tạo cục bộ, quyền `0600` và bị Git bỏ qua. Khi thay tài khoản Jira, cập nhật cấu hình nguồn và `.env` cục bộ rồi khởi động lại phiên.
