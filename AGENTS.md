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

## Việc hằng ngày

Dùng `python3 scripts/today.py` để xem bảng đầu ngày. Theo [qc-pipeline](skills/qc-pipeline/SKILL.md) chọn Lite cho verify nhỏ, Standard khi đã rõ chiến lược và rủi ro thấp, Full cho thay đổi quan trọng. Với Lite ghi kết quả ngắn ngay trong HANDOFF. Cập nhật một dòng mỗi nhánh ở bảng Việc trong ngày, giữ các nhánh khác và đồng bộ Việc tiếp theo. Với ticket cũ có thể bổ sung bảng từ mẫu khi nhận việc.

## Phân vai mặc định

- **Claude Code** chỉ lập test plan và chiến lược kiểm thử ở bước 2. Antigravity có thể dùng model Claude ở mọi bước được giao.
- **Codex** tạo test data, chạy testcase backend và lập bug Jira.
- **Antigravity** ưu tiên Gemini để rà yêu cầu, viết TC, review ở phiên độc lập, kiểm thử UI và tổng hợp báo cáo.

Dùng các skill trong `skills/`. Thực hiện theo phân công cụ thể của người dùng nếu có.


## Kiểm tra trước khi bàn giao

- Cập nhật hàng tiến độ và agent thực tế sau mỗi lượt. Ghi phiên bản, đường dẫn đầu ra, người xử lý và điều kiện tiếp tục. Ưu tiên workspace ticket. Với artefact ngoài repo, ghi đường dẫn tuyệt đối và kiểm tra phiên nhận đọc được.
- Ưu tiên phiên đang có context đúng phiên bản và đủ quyền. Review chéo dùng phiên độc lập, lưu người viết và người review. Đọc AC và bản cần review trước nhận xét cũ.
- Ghi tham chiếu preview, thời điểm và phạm vi người dùng xác nhận trước mỗi lần ghi ngoài. Sau ghi, lưu kết quả đọc lại. Khi bằng chứng cũ thiếu, ghi chưa xác minh.
