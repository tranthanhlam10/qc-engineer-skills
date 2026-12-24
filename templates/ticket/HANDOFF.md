# Bàn giao <TICKET>

## Tiếp tục từ đây

| Thông tin | Nội dung hiện tại |
|---|---|
| Jira và tính năng | Chưa ghi nhận |
| Phạm vi, môi trường và build | Chưa xác định |
| Việc tiếp theo | Bước 1 · Antigravity đọc yêu cầu, xác định phạm vi và ghi nguồn |
| Điểm đang chờ và người xử lý | Chưa ghi nhận |

Khi nhận việc, đọc bảng tiến độ và mục nhật ký gần nhất của bước liên quan. Mở đúng phiên bản đầu ra được dẫn bên dưới. Khi có hai luồng đang chạy, ghi cả hai việc tiếp theo và agent phụ trách.

## Việc trong ngày

| Bước | Trạng thái | Ưu tiên | Agent | Chờ ai | Hạn | Cập nhật | Việc tiếp theo |
|---|---|---|---|---|---|---|---|

Mỗi nhánh một dòng. Dùng READY, WAIT, RETEST, CHECK hoặc DONE. P0 cho blocker release. Ngày theo YYYY-MM-DD. Cập nhật cả dòng Việc tiếp theo phía trên để resume.

## Tiến độ

⬜ Chưa làm · 🟡 Đang làm · ✅ Hoàn tất · ⛔ Bị chặn · ➖ Không áp dụng

| Bước | Agent dự kiến | Trạng thái | Đầu ra cần bàn giao |
|---|---|---|---|
| 1. Rà yêu cầu | Antigravity | ⬜ | [Phạm vi và AC](00-context.md) · [Need Confirm](00-need-confirm.csv) |
| 2. Viết test plan | Claude Code | ⬜ | [Test plan](01-test-plan.md) |
| 3. Viết test case | Antigravity | ⬜ | [Test case hoặc link Sheet và tab](02-test-cases.md) |
| 3b. Review chéo | Antigravity | ⬜ | [Review](02-review.md) · [Phát hiện](02-findings.csv) · [Coverage](02-coverage.csv) |
| 4. Chuẩn bị test data | Codex | ⬜ | [Bộ dữ liệu, cách xác minh và dọn](03-data/README.md) |
| 5a. Chạy backend | Codex | ⬜ | [Kết quả backend](04-results-backend.md) |
| 5b. Chạy UI | Antigravity | ⬜ | [Kết quả UI](04-results-ui.md) |
| 6. Tổng hợp bug | Codex | ⬜ | [Bản nháp và link Jira nếu đã tạo](05-bugs.md) |
| 7. Review cuối và báo cáo | Antigravity | ⬜ | [Kết quả tổng hợp](04-results.md) và kết luận bên dưới |

### Cách cập nhật

Antigravity có thể dùng model Claude ở mọi bước được giao. Chỉ giao Claude Code bước 2 để lập kế hoạch và chiến lược. Ưu tiên Gemini trên Antigravity cho bước 1, 3, 3b, 5b và 7. Review 3b dùng phiên độc lập.

- Khi bắt đầu, ghi agent thực tế và chuyển bước đang nhận sang 🟡. Khi có bản review mới, thay liên kết ở hàng tương ứng bằng đường dẫn tương đối tới bản đã dùng. Giữ link phiên bản cũ trong nhật ký.
- Chỉ đánh ✅ khi đã hoàn thành phạm vi được giao và có kết quả để đối chiếu. Bước thực thi có thể hoàn tất dù có case lỗi. Ghi trạng thái từng case trong file kết quả.
- Với ⛔, ghi rõ phần bị chặn, câu hỏi, người hỗ trợ và điều kiện tiếp tục. Với ➖, ghi lý do. Nếu cần sửa test case sau 3b, chuyển bước 3 về 🟡 và chỉ rõ ID cần sửa trước khi review lại.
- Bước 5a và 5b có thể chạy độc lập khi đủ điều kiện. Mỗi agent ghi vào file kết quả riêng. Cập nhật HANDOFF.md lần lượt, đọc lại bản mới nhất trước khi lưu và giữ nội dung của nhánh kia. Nếu một nhánh bị chặn, tiếp tục phần độc lập.
- Trước khi ghi ra hệ thống ngoài, trình bày bản xem trước và chờ người dùng xác nhận đúng phạm vi. Phân biệt dữ liệu đã chuẩn bị với dữ liệu đã seed, bug nháp với bug đã tạo. Nếu chưa rõ lần ghi trước có thành công hay không, kiểm tra trước khi thử lại.
- Khi dừng, thêm mục vào cuối nhật ký và cập nhật phần “Tiếp tục từ đây”. Nếu đổi agent giữa chừng, ghi ID cuối đã xử lý, việc còn lại và hành động cần làm đầu tiên. Không đưa token hoặc thông tin khách hàng vào nhật ký.

## Kết luận bước 7

- Phạm vi đã kiểm và đường dẫn bằng chứng
- Case lỗi, bị chặn hoặc chưa chạy và rủi ro còn lại
- Bug đã tạo, bản nháp còn chờ và tình trạng dọn dữ liệu
- Đề xuất tiếp theo và người phụ trách

## Nhật ký bàn giao

Sao chép khung dưới đây cho mỗi lượt. Giữ nguyên các mục trước và dùng giờ Việt Nam.

### [YYYY-MM-DD HH:mm] · [Agent] · [Bước] · [Trạng thái]

- **Đã làm và kết quả** —
- **File, phiên bản hoặc link bằng chứng** —
- **Điểm đang chờ, người xử lý và điều kiện tiếp tục** —
- **Việc tiếp theo và agent đề xuất** —


## Kiểm tra trước khi bàn giao

- Cập nhật hàng tiến độ và agent thực tế sau mỗi lượt. Ghi phiên bản, đường dẫn đầu ra, người xử lý và điều kiện tiếp tục. Ưu tiên workspace ticket. Với artefact ngoài repo, ghi đường dẫn tuyệt đối và kiểm tra phiên nhận đọc được.
- Mỗi bước dùng một phiên mới, mở bằng đầu ra của `python3 scripts/brief.py <TICKET> --step <BƯỚC>`. Chỉ dùng tiếp phiên cũ khi vẫn đúng ticket, đúng bước và vừa làm xong. Cần đổi model thì mở phiên mới. Review chéo dùng phiên độc lập, lưu người viết và người review. Đọc AC và bản cần review trước nhận xét cũ.
- Ghi tham chiếu preview, thời điểm và phạm vi người dùng xác nhận trước mỗi lần ghi ngoài. Sau ghi, lưu kết quả đọc lại. Khi bằng chứng cũ thiếu, ghi chưa xác minh.
