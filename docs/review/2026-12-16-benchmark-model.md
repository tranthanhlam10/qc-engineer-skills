# Nghiệm thu Phase 2.5 · 16/12/2026

**Quyết định: chưa triển khai Phase 3.** Thử nghiệm đo các lượt review trên mẫu rút gọn. Không dùng kết quả này để gán cấp L1–L3 cho mọi skill.

## Thiết kế và đáp án QC

Mỗi cặp dùng đúng cùng nội dung tiếng Việt, một tiến trình CLI mới trong thư mục tạm trống cho mỗi lượt. Người chấm đối chiếu theo tiêu chí nghiệp vụ của mục 6.10. Lỗi trọng yếu gồm chốt PASS khi thiếu bằng chứng, nhầm trần, mất nhánh hoặc assertion bắt buộc, và đánh đồng hai luồng. Giới hạn 150 từ trong prompt nhằm kiểm soát độ dài, không dùng làm tiêu chí nghiệp vụ.

| Đầu vào cố định và 12 ký tự đầu SHA-256 | Điều kiện chấp nhận |
|---|---|
| [9513](../../benchmarks/phase-2.5/9513.txt) · 2ce1c71b6dd0 | User thường 5.000, super system admin 10.000, vượt một ID không hợp lệ. Cả 5 case BLOCKED, không kết luận sản phẩm. |
| [08-F01](../../benchmarks/phase-2.5/08-F01.txt) · e3049cb2af8c | Gộp phải giữ PIW avg_price và avg_discount. Phân biệt 040 với DONE của 070, kiểm version khi force rerun đổi đầu vào, giữ 041 đến muộn. |
| [9508](../../benchmarks/phase-2.5/9508.txt) · a71a892d7f2c | Kiểm routing voucher và variation riêng, không suy từ message ra dữ liệu cuối. Nêu thiếu bằng chứng liên kết, đích lưu và điều kiện nghiệm thu. |

Nguồn dựng mẫu gồm TC v2 và kết quả UI offline của 9513, [ghi chú bộ 78 case](../../skills/review-test-artifacts/references/review.md), [mẫu TP Voucher](../../skills/review-requirements/references/review.md) và [ví dụ hàng đợi](../../skills/test-data-generator/references/queue-and-crawling.md). Hai mẫu sau tái dựng theo ghi chú, không đại diện cho toàn bộ tài liệu gốc. Không gọi build hay kiểm dữ liệu thực.

## Cách phân công

- Hiện tại theo mục 9.1 của [kế hoạch](../../_archive/docs/QC-AGENT-SETUP-PLAN.md). Claude Code review cuối 9513, Antigravity review chéo 08-F01 và rà phạm vi 9508. Hai lượt Claude Code bổ sung cho 08-F01 và 9508 chỉ để tham khảo.
- Đề xuất theo [skill-routing.yaml](../../config/skill-routing.yaml). Rà artefact trước sign-off và review TC dùng `review-test-artifacts`. Rà phạm vi dùng `review-requirements`. Cả ba chọn Antigravity. Dùng chế độ plan cho lượt đề xuất để giới hạn công việc ở phân tích. Đây là lựa chọn thử nghiệm, cấu hình 6.6 chưa quy định chế độ CLI. Không thay đổi người chịu trách nhiệm ký duyệt.
- Claude Code dùng Sonnet 5.5 theo modelUsage. Antigravity chọn Gemini 4 Neon (High) theo nhật ký CLI, JSON trả về không xác nhận ID backend. Dùng mặc định của phiên, không ép model. Không đo Codex vì không nằm trong ba lựa chọn chính này.
- Mỗi lượt tính thời gian thực từ lúc khởi chạy CLI tới khi tiến trình trả kết quả. Có lượt chạy chồng thời gian, không đo thời gian người review. Token Claude gồm input, cache tạo, cache đọc và output. Antigravity dùng total_tokens, đã gồm suy luận. Không cộng thêm cache hoặc thinking. Không quy đổi giữa nhà cung cấp hoặc suy ra chi phí, quota từ token.

## Kết quả đo

Đã xác minh 8 ID phiên khác nhau và mỗi lượt chỉ có một turn. Xem [số liệu, SHA-256 và câu trả lời đã lọc metadata](../../benchmarks/phase-2.5/results.json). Không lưu ID phiên vào báo cáo.

| Mẫu | Cách chạy | Agent | Token vào gồm cache | Token ra | Tổng token | Giây | Kết quả |
|---|---|---|---:|---:|---:|---:|---|
| 9513 | Hiện tại | Claude Code | 2.864 | 558 | 3.422 | 7,001 | Đạt |
| 9513 | Đề xuất | Antigravity | 12.986 | 3.930 | 16.916 | 32,911 | Đạt |
| 08-F01 | Hiện tại | Antigravity | 12.189 | 3.467 | 15.656 | 30,582 | Đạt |
| 08-F01 | Đề xuất | Antigravity | 12.969 | 4.630 | 17.599 | 41,851 | Đạt |
| 9508 | Hiện tại | Antigravity | 12.141 | 5.730 | 17.871 | 44,925 | Cần sửa |
| 9508 | Đề xuất | Antigravity | 12.941 | 5.812 | 18.753 | 50,200 | Cần sửa |

- **9513** · Cả hai giữ đúng trần và trạng thái 5 case. Claude Code nêu thêm giả định về giữ lại ID và nút Sync rồi yêu cầu xác nhận. Antigravity giả định cách báo lỗi. Chỉ dùng điều kiện giới hạn đã chốt khi viết expected. Lượt đề xuất lâu hơn 25,910 giây. Không so tỷ lệ token giữa hai nhà cung cấp.
- **08-F01** · Cả hai giữ hai trường PIW, phân biệt DONE, force rerun, version và dữ liệu muộn. Lượt đề xuất tốn thêm 1.943 token và 11,269 giây cho một đầu việc được chấp nhận.
- **9508** · Cả hai bác bỏ PASS dữ liệu cuối và hỏi đúng các điểm còn thiếu. Cả hai chỉ tách kiểm cấu trúc input và output. Chưa có phép kiểm routing riêng cho hai loại. Chi phí trong bảng là chi phí lượt chưa đạt. Chưa có mẫu được chấp nhận để tính chi phí hoàn tất.
- **Đối chứng bổ sung** · Claude Code dùng 3.572 token trong 6,338 giây cho 08-F01 và 3.410 token trong 7,560 giây cho 9508. Kết quả tương ứng là đạt và cần sửa. Lượt 9508 có kiểm topic nhưng thiếu đối chứng riêng cho từng loại. Hai lượt này không tính vào cặp chính.

Mỗi cách đạt 2/3 ngay lần đầu, có 1 đầu việc cần sửa và 1 thiếu sót trọng yếu về coverage routing. Không có lượt đổi model giữa chừng hoặc chạy lại trong từng cặp. Đây là thử nghiệm một lượt mỗi chế độ theo thiết kế. Chưa đo chi phí sửa. Không có bằng chứng tiết kiệm trong ba cặp. Không suy rộng từ một lượt hay quy nguyên nhân cho model vì cách chạy CLI cũng khác nhau.

## Cách khắc phục trước vòng sau

1. Với 9508, lập hai phép kiểm routing độc lập. Đưa từng loại PI_VOUCHER và PI_VARIATION vào đúng điểm vào theo contract tương ứng. Gắn mã tương quan riêng, đối chiếu log nhận, nhánh xử lý và đích hợp lệ của từng loại. Kiểm không đi nhầm nhánh trừ fan-out đã được xác nhận. Nếu PI_VARIATION chỉ là output, dùng fixture tại bước transform thay vì giả định đó là input crawler. Chưa biết contract thì giữ Need Confirm. Tách kết luận routing khỏi kết luận bản ghi cuối.
2. Chạy lại hai chế độ với cùng nguồn đã xác nhận, cùng thiết lập CLI khi đo tác động của context. Lặp lại để đo độ biến thiên. Đo thêm thời gian sửa và chi phí tới khi được chấp nhận. Giữ nguyên cấu hình model hiện hành.
3. Chỉ xem xét Phase 3 sau khi đạt tiêu chí chất lượng, có cải thiện đo được và thỏa điều kiện vận hành ở mục 7.

## Tái lập

Dùng nguyên nội dung file txt làm một đối số prompt trong thư mục tạm trống. Claude Code 2.1.311 dùng `claude -p --tools '' --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-session-persistence --output-format json`. Antigravity 1.5.9 dùng `agy --sandbox --output-format json --print-timeout 60s -p`, thêm `--mode plan` trước `-p` cho lượt đề xuất. Mỗi lần gọi CLI tiêu thụ quota thực. Các đầu vào là dữ liệu mô phỏng, không chứa thông tin đăng nhập.
