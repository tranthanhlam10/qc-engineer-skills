# Tiêu chí review QC

## Test plan

Tham chiếu chuẩn của `write-test-plan/references/test-plan-standard.md` cùng bộ nếu có. Đánh dấu từng tiêu chí đạt, cần sửa, thiếu căn cứ hoặc không áp dụng kèm lý do trong scope/limits hoặc findings. Nếu team dùng template khác, đối chiếu nội dung tương đương.

1. Mục tiêu và tổng quan có hành vi, người dùng, phiên bản và luồng bị tác động.
2. Phạm vi phân biệt trong/ngoài, upstream, downstream và regression. Không loại khỏi scope chỉ vì thiếu xác nhận.
3. Chiến lược nối từng rủi ro với phương pháp, dữ liệu phân biệt nhánh, kết quả cần quan sát và nơi thu bằng chứng.
4. Môi trường ghi đúng build, quyền, flag, điều kiện chạy, cách cô lập và dọn dữ liệu khi cần.
5. Entry/exit đo được. Không tự đặt ngưỡng SLA, tỷ lệ pass hoặc ngưỡng bug.
6. Rủi ro cụ thể gắn với tác động, cách nhận biết, giảm thiểu và owner.
7. Bàn giao có artifact và người nhận phù hợp. Khi chỉ có TP, cột tc trong ma trận ghi mục TP, assertion mô tả cách kiểm dự kiến. Nêu rõ mới đánh giá coverage ở cấp kế hoạch.

## Test case

Tham chiếu `write-test-cases/references/test-case-standard.md` nếu có. Rà ID duy nhất, module, tên, pre-condition, steps, data, expected. Không coi khoảng trống số thứ tự là lỗi nếu ID cũ được giữ sau khi gộp. Kiểm khả năng một QC khác tự thực hiện, không phạt thiếu cột ngoài template.

- Lập hàng theo AC × biến thể có rủi ro. Với nhiều TC cùng kiểm một biến thể, liệt kê ID chung và ghi assertion tương ứng. Không đếm coverage bằng số TC chia số AC. Khi không có mã AC, dùng mục nguồn và mã cục bộ có chú thích.
- `COVERED` có điều kiện, dữ liệu, thao tác và assertion phân biệt đúng/sai. `PARTIAL` thiếu một phần. `MISSING` có căn cứ trong scope nhưng thiếu case. `UNKNOWN` thiếu nguồn hoặc chưa chốt. `OUT` có lý do loại trừ. Ghi rõ phần thiếu hoặc lý do trong assertion. Không coi tên case hoặc remark là assertion.
- Xem xét quyền, dữ liệu rỗng/sai, chính xác tại biên và hai phía, chuyển trạng thái, lỗi giữa chừng, đồng thời, retry, idempotency và hồi quy khi có căn cứ. Không ép mọi case có đủ các nhóm. Khi chỉ có giả thuyết rủi ro, ghi gợi ý thay vì khẳng định lệch AC.
- Thử đặt câu hỏi nếu triển khai chọn nhánh sai, dữ liệu hiện tại có làm expected thay đổi không. Ví dụ giá web bằng giá mobile sẽ che lỗi chọn nguồn. Với pipeline phân biệt đầu vào, queue, job, store và UI. Thành công tại một chặng chỉ chứng minh chặng đó.
- So trùng bằng mục tiêu, trạng thái ban đầu, dữ liệu, hành động và assertion. Chỉ gợi ý gộp nếu giữ được mọi biến thể và có thể chấm độc lập. Nêu ID giữ, ID gộp, assertion và dữ liệu cần chuyển. Không gộp theo độ giống văn bản.
- Đối chiếu TP ↔ TC hai chiều. Nêu rule trong scope thiếu test và TC ngoài phạm vi chưa có căn cứ. Tránh ghi nhiều lỗi cho cùng nguyên nhân, liệt kê ID bị ảnh hưởng.

## Phân mức và phản hồi

- BLOCKER khi thiếu/sai điều kiện cốt lõi làm không thể chạy hoặc chấm đúng phần trọng yếu. MAJOR khi có nguy cơ bỏ lọt lỗi cụ thể. MINOR khi còn thực thi và chấm được nhưng cần làm rõ. NEED_CONFIRM khi thiếu quyết định, nêu câu hỏi cho BA/Dev và phạm vi bị ảnh hưởng. Nếu việc thiếu quyết định chặn toàn bộ bước quan trọng, dùng BLOCKER kèm câu hỏi.
- Mỗi finding ghi vị trí kiểm lại được, quan sát, căn cứ, cách sai sót có thể lọt qua, đề xuất sửa ngắn và owner theo vai trò. Góp ý vào artifact, tránh đánh giá cá nhân. Nếu expected chưa chốt, không tự viết đáp án thay BA.
- Kết luận theo thứ tự ưu tiên của report.py. BLOCKER chặn, MAJOR hoặc thiếu coverage cần sửa, thiếu căn cứ cần xác nhận, còn lại đạt hoặc đạt kèm góp ý. Kết luận tổng hợp không xóa các câu hỏi còn mở.

## Mẫu đối chứng từ công việc cũ

- 08-F01 bản 78 case, 027 có thể gộp vào 008 nếu bảo toàn assertion PIW avg_price/avg_discount. Phân biệt 040 xử lý lại cùng dữ liệu, 070 thoát sớm khi DONE và force rerun với dữ liệu đổi, 041 dữ liệu tới muộn. Nếu chuyển nhánh force rerun sang case khác, ghi nơi nhận và giữ kiểm tra version. Với bản 82 case kiểm lại theo nội dung mới.
- 9513 Dynamic Field, đọc quyết định BA có hiệu lực trước khi đánh giá rollback cập nhật hàng loạt. Nếu lỗi một phần đã được chấp nhận, expected cũ yêu cầu rollback hoàn toàn cần sửa. Rà quyền, thao tác đồng thời và trường bị archive trước Save theo scope. Không áp dụng quyết định này sang ticket khác.
- Khi đủ bundle Gherkin v6 và được yêu cầu review theo chuẩn v6, ưu tiên bộ chuyên dụng `ynm-qc-review-testcase-v6` nếu khả dụng. Không gán điểm v6 cho Sheet cá nhân.
