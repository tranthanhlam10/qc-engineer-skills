---
name: import-existing-ticket
description: Tiếp nhận ticket QC đang làm dở từ Jira, Wiki, Google Sheets hoặc file local. Xác minh nguồn đã có, lưu phiên bản và cập nhật bàn giao để tiếp tục đúng bước.
---

# Tiếp nhận ticket đang làm dở

Làm việc từ gốc repo qc-engineer-skills. Xác định mã ticket, bước người dùng muốn tiếp tục và phạm vi nguồn. Đọc HANDOFF hiện hành nếu có. Dùng `config/step-dependencies.yaml` để phân loại đầu vào đã có, còn thiếu và ngoài phạm vi cho bước được yêu cầu.

## Xác minh nguồn

- Với Jira, đọc đúng issue qua Jira MCP, ghi key và phiên bản hoặc thời điểm cập nhật. Với Wiki, dùng Confluence MCP, ghi ID trang và mục. Với Sheets, dùng Sheets MCP để đọc đúng tab và vùng, kể cả hàng tiêu đề. Với file local, mở nội dung thực tế. File mẫu trống hoặc nguồn không mở được chưa phải đầu vào đã có.
- Ghi mapping tên cột gốc sang tên chuẩn, ID case, ID run và biến thể nếu có. Phân biệt ID test thiết kế với khóa kết quả theo case, run và biến thể. Nếu thiếu run, báo thiếu trước khi đếm kết quả. So các bản ghi khóa trùng. Chỉ coi là mâu thuẫn dữ liệu khi các giá trị tương ứng khác nhau trong cùng phạm vi so sánh.
- Với Jira, Wiki hay Sheet chưa có revision dùng được, tạo SHA-256 từ nội dung đã đọc trong phạm vi. Với Sheet, dùng dữ liệu đã đọc theo đúng thứ tự tiêu đề, hàng và cột. Lưu hash và metadata, tránh lưu toàn bộ phản hồi, token hoặc dữ liệu khách hàng. Nếu chưa xác minh được nguồn ngoài, ghi điểm chờ trong HANDOFF.
- Chỉ đưa nguồn đã đọc và metadata đã lọc vào công cụ ghi nhận. Giữ riêng lượt chạy mới, revision mới và các nhánh cũ. So rõ khác biệt trước khi dùng nguồn mới để tổng hợp.

## Ghi nhận và bàn giao

Gửi một đối tượng JSON cho `python3 scripts/import-ticket-source.py --ticket <TICKET>` qua stdin. Công cụ tạo workspace bằng `scripts/new-ticket.sh` nếu chưa có, ghi `context/source-index.json` và thêm mục tương ứng vào HANDOFF. Dùng `--agent codex`, `--agent claude_code` hoặc `--agent antigravity` để ghi tác giả.

```json
{
  "kind": "sheets",
  "role": "execution",
  "locator": "https://docs.google.com/spreadsheets/d/example/edit",
  "section": "Execution!A1:G20",
  "version": null,
  "sha256": "<SHA-256 của dữ liệu trong vùng đã đọc>",
  "mapping": {"Test Case ID": "case_id", "Status": "status", "Run": "run_id"},
  "records": [{"case_id": "TC-001", "run_id": "RUN-02", "variant": "admin"}]
}
```

- `kind` là `jira`, `wiki`, `sheets` hoặc `local`. `role` mô tả mục đích như `requirements`, `test_cases`, `execution`. `locator` là URL nguồn hoặc đường dẫn file local. File local được băm tự động. Khi nguồn ngoài có phiên bản rõ, có thể chỉ nhập version. `mapping` và `records` có thể bỏ qua nếu không có dữ liệu bảng. `records` chấp nhận `case_id`, `run_id`, `variant` cùng các trường tùy chọn `priority`, `status`, `build` và SHA-256 của nội dung bản ghi đã chuẩn hóa để đối chiếu.
- Nếu trả `unchanged`, dùng lại mục đã ghi. Nếu có `warnings` hoặc `needs_review`, đọc các bản liên quan, ghi điểm chưa rõ và xác định bản áp dụng trước khi bàn giao. Trùng khóa giữa nguồn chỉ là tín hiệu đối soát nếu chưa có hash tương ứng.
- Bổ sung vào HANDOFF phần ngoài phạm vi, đầu vào còn thiếu, điều kiện tiếp tục và nguồn được chọn cho đúng bước. Giữ nguyên trạng thái các bước trước khi chưa có bằng chứng hoàn thành. Bước tiếp theo chỉ chạy khi nằm trong yêu cầu.
