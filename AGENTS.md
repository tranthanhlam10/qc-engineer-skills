# Quy tắc chung cho QC Engineer

Trả lời và viết tài liệu bằng tiếng Việt, ngắn gọn, dễ hiểu. Giữ nguyên tên kỹ thuật và mã định danh cần đối chiếu.

## Môi trường và công cụ

- Chỉ thao tác trên **testing** hoặc **staging**. Không truy cập hay thao tác trên production. Nếu chưa xác định được môi trường, làm phần độc lập và nêu thông tin còn thiếu.
- Chỉ dùng MCP đã cấu hình để đọc hoặc ghi Jira, Google Sheets, Confluence và cơ sở dữ liệu. Nếu thiếu công cụ hoặc quyền, báo rõ bước bị chặn.
- Dùng dữ liệu kiểm thử tổng hợp. Loại thông tin đăng nhập và dữ liệu khách hàng khỏi file bàn giao.

## Ghi ra hệ thống ngoài

- Trước mọi thao tác ghi ra hệ thống ngoài, **trình bày bản xem trước và chờ người dùng xác nhận**. Quy tắc này áp dụng cả khi skill mô tả bước ghi tự động.
- Nêu hệ thống, môi trường, đối tượng, phạm vi và thay đổi dự kiến. Ví dụ gồm tạo hoặc sửa Jira, cập nhật Sheet hay Wiki, seed hoặc cleanup DB và kích hoạt Airflow.
- Chỉ thực hiện đúng phạm vi đã xác nhận. Nếu đổi đích hoặc mở rộng phạm vi, trình bày phần thay đổi để xác nhận. Xác nhận tạo bug Jira không bao gồm ghi lại kết quả lên Sheet.
- Sau khi ghi, kiểm tra kết quả và lưu bằng chứng. Nếu chưa rõ thao tác đã thành công hay chưa, kiểm tra trạng thái trước khi thử lại.

## Bàn giao công việc theo ticket

- Làm việc trong `work/<TICKET>/`. Trước khi bắt đầu, đọc `work/<TICKET>/HANDOFF.md`. Nếu đây là lượt đầu và chưa có file, tạo nhật ký trong thư mục ticket.
- Khi nhận việc, áp dụng [quy tắc chọn context](rules/context-policy.md) để chọn đúng phiên bản trong HANDOFF.md và kiểm tra nguồn trước khi dùng lại bản tóm tắt.
- Khi kết thúc hoặc bị chặn, cập nhật HANDOFF.md với thời điểm, agent, việc đã làm, kết quả, đường dẫn đầu ra, bước tiếp theo, agent đề xuất và điểm còn vướng.
- Giữ nguyên đầu ra của agent khác. Nếu cần sửa, lưu phiên bản mới và ghi lý do trong HANDOFF.md.
- Khi kết thúc mỗi lượt QC theo ticket, ghi metadata theo [hướng dẫn sử dụng token và quota](rules/usage.md). Giữ mã công việc khi thử lại, dùng mã lượt mới và để `null` cho số đo chưa có.

## Phân vai mặc định

- **Claude Code** soạn test plan, test case và review cuối.
- **Codex** tạo test data, chạy testcase backend và lập bug Jira.
- **Antigravity** đọc tài liệu dài, kiểm thử UI, review chéo và hỗ trợ khi agent khác hết quota.

Dùng các skill trong `skills/`. Thực hiện theo phân công cụ thể của người dùng nếu có.
