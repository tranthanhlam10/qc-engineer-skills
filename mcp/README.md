# MCP của nhóm QC

[Danh sách theo agent](servers.redacted.json) ghi tên đăng ký và trạng thái bật trong cấu hình tại thời điểm tổng hợp. Tên gốc nằm ở trường `name`. Không dùng file này để nhập thông tin đăng nhập.

## Claude Code

Ba MCP ở phạm vi người dùng gồm `jira`, `google-sheets` và `confluence`. Kiểm tra bằng `claude mcp list`. Khi dùng CLI, tên Sheets của Claude có dấu gạch ngang, tên tương ứng trong Codex là `google_sheets`.

Trên máy đã thiết lập, Claude Code gọi `~/.claude/mcp-wrappers/qc-mcp.py` bằng Python Homebrew. Khi khởi động, trình này lấy cấu hình từng server từ `~/.codex/config.toml`, chuyển thông tin xác thực qua biến môi trường và đặt thư mục chạy riêng trong `~/.claude/mcp-wrappers/logs/`. Nếu di chuyển hoặc đổi cấu trúc cấu hình Codex, cần kiểm tra lại trình khởi chạy. Khi đổi token, khởi động lại kết nối MCP.

Đã kiểm tra đọc một ticket Jira, danh sách tab Google Sheets và một trang Confluence ngày 15/12/2026. Quyền ghi chưa được kiểm tra. MCP DB, Redis, Solr và Airflow là tùy chọn theo mục 5.4.

## Cập nhật

Khi thêm MCP, đối chiếu cấu hình Codex, Claude Code và Antigravity rồi cập nhật danh sách theo phạm vi của từng agent. Giữ token, thông tin tài khoản và file khóa ngoài repo. Các bản trong `_archive/` chỉ dùng để đối chiếu lịch sử.
