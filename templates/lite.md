# Bàn giao <TICKET>

Mức QC · lite

## Tiếp tục từ đây

| Thông tin | Nội dung hiện tại |
|---|---|
| Việc tiếp theo | Bước <STEP> · xác minh build, role và expected trước khi kiểm lỗi |
| Điểm đang chờ và người xử lý | Chưa ghi nhận |

## Việc trong ngày

| Bước | Trạng thái | Ưu tiên | Agent | Chờ ai | Hạn | Cập nhật | Việc tiếp theo |
|---|---|---|---|---|---|---|---|

Mỗi nhánh một dòng. Dùng READY, WAIT, RETEST, CHECK hoặc DONE. P0 cho blocker release. Ngày theo YYYY-MM-DD. Cập nhật cả dòng Việc tiếp theo phía trên để resume.

## Tiến độ

| Bước | Agent | Trạng thái | Đầu ra |
|---|---|---|---|
| <STEP>. Verify | <AGENT> | ⬜ | [Kết quả](<RESULT>) |

Ghi kết quả bằng `scripts/record-results.py`, bảng tự hiện trong file Kết quả.

## Nhật ký

Ghi một dòng mỗi lượt gồm thời điểm, agent, dòng cho HANDOFF do script in ra và việc tiếp theo. Expected, actual và bằng chứng đã nằm trong file kết quả.
