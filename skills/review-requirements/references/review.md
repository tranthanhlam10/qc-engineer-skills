# Cách đối chiếu và xếp rủi ro

## Cách đọc nguồn

1. Dựng một ví dụ đầu vào và xác định kết quả có thể kiểm chứng. Ghi điều kiện, vai trò, trạng thái trước, sự kiện, kết quả sau và nơi quan sát. Nếu có hai cách hiểu, chọn ví dụ mà chúng cho kết quả khác nhau.
2. BA/AC quyết định hành vi nghiệp vụ. Dev quyết định hợp đồng tích hợp và cách quan sát trong phạm vi được giao. Một thay đổi đã được đúng bên có thẩm quyền chấp nhận thay thế phần tương ứng ở tài liệu cũ. Kiểm thời điểm hiệu lực, role và release. Comment mới hơn hoặc code đang chạy tự nó chưa chứng minh BA đồng ý.
3. Đọc phần kết luận và ngoại lệ trước khi dùng bảng gap lịch sử. Nếu BA đã chấp nhận sai khác, ghi lại rủi ro còn lại, hướng kiểm và nguồn quyết định. Không hỏi lại cùng vấn đề. Nếu chưa rõ ai có thẩm quyền, giữ câu hỏi mở.
4. Khi thiếu Dev spec, tiếp tục thiết kế phần nghiệp vụ đã rõ. Khi thiếu căn cứ nghiệp vụ, chỉ mô tả phần kiểm kỹ thuật có thể làm. Nếu chưa đọc được tài liệu do quyền truy cập, ghi giới hạn đọc thay vì kết luận spec thiếu.

## Chọn góc review có liên quan

| Tín hiệu | Câu hỏi để QC tự rà |
|---|---|
| Phân quyền, tenant, cấu hình | Ai được xem, sửa, duyệt, thao tác hàng loạt? Điều gì xảy ra khi quyền đổi trong phiên? Có ngoại lệ theo vai trò hoặc môi trường? |
| Input và bộ lọc | Rỗng, null, trùng, sai định dạng, đơn vị và làm tròn có khác nhau? Thử sát dưới, bằng và sát trên mốc đã nêu. Tách quy tắc nhập giá trị khỏi quy tắc lọc. |
| Trạng thái, chỉnh sửa đồng thời | Khi hai người sửa hoặc đối tượng bị xóa giữa lúc mở và lưu, dữ liệu nào được giữ? Có thể ghi một phần hay phải hoàn tác? |
| API và tích hợp | Phân biệt response thành công với dữ liệu đã lưu. Xác định schema, field bắt buộc, mã lỗi, quyền, timeout và tác dụng của yêu cầu lặp. |
| Loader, queue, Airflow | Theo dấu một ID qua nguồn → bộ lọc → queue → consumer → nơi lưu. Xác định routing, duplicate, retry, lỗi cuối, cách phát hiện mất message và bằng chứng hoàn tất từng chặng. |
| Dữ liệu theo kỳ | Kiểm múi giờ, khoảng hiệu lực, lịch sử thêm/xóa, dữ liệu tới muộn, chạy bù và tính lại. Dữ liệu test có biểu diễn được tình huống BA không? |
| Hiệu năng, vận hành | Nếu có mục tiêu, xác định tải, đơn vị, khoảng đo, ngưỡng và cách thu bằng chứng. Không biến đề xuất QC thành SLA đã duyệt. |

## Xếp câu hỏi

- HIGH khi mơ hồ có thể gây sai quyền, mất/sai dữ liệu, chấm sai luồng chính hoặc không xác định được tiêu chí nghiệm thu trọng yếu.
- MEDIUM khi ảnh hưởng nhánh phụ, lỗi có thể phục hồi, tích hợp hoặc khả năng quan sát một phần.
- LOW khi chỉ còn chi tiết ảnh hưởng nhỏ nhưng cần quyết định cụ thể. Bỏ nhận xét thuần văn phong.
- Đánh giá riêng mức chặn thiết kế. ALL chặn toàn bộ phạm vi đang review, PART chặn một phần, NONE vẫn thiết kế được. Không suy từ HIGH ra ALL. Nêu phần vẫn làm được, kể cả khi chỉ có thể chuẩn bị dữ liệu hoặc rà tài liệu.
- Mỗi câu hỏi yêu cầu một quyết định. Nêu input cụ thể và khác biệt về expected. Giao theo vai trò BA, Dev, Data, DevOps hoặc Product khi có căn cứ. Tránh tự gán cá nhân. Ví dụ “Khi xử lý lại cùng message sau timeout, kết quả lưu một bản ghi hay thêm phiên bản mới?” tốt hơn “Confirm retry?”.

## Quy ước dữ liệu cho report.py

- ticket, scope, limits là chuỗi. partial là true nếu còn thiếu nguồn trọng yếu hoặc chưa rà hết phạm vi. sources ánh xạ mã nguồn đến vị trí và phiên bản cụ thể. Không đăng ký nguồn chưa đọc làm bằng chứng.
- items là danh sách quyết định. id duy nhất, key mô tả một quyết định cụ thể, ac ghi mã AC hoặc mục nguồn. refs liệt kê mã nguồn. fact mô tả căn cứ hoặc điểm thiếu. test mô tả cách kiểm tiếp hoặc lý do loại trừ.
- GAP và MISSING cần thêm risk, block, question, owner, impact và blocked. GAP cần hai căn cứ trở lên, có thể là hai mục trong cùng tài liệu. Dùng hai mã nguồn khác nhau nếu hai mục khác nhau. CONFIRMED và OUT không mang câu hỏi mở.
- Script kiểm cấu trúc, sắp xếp và xuất file. QC chịu trách nhiệm xác minh bằng chứng, thẩm quyền, trùng nghĩa và mức độ rủi ro. Trạng thái sẵn sàng chỉ áp dụng trong phạm vi review.

## Đối chứng bằng tài liệu cũ

- Dynamic Field 9513, bảng chênh lệch mục A1 và B1 ngày 30/11 và 07/12. Tách giới hạn FE 5.000 và 10.000 theo vai trò, tránh suy ra giới hạn SL-API. Lượt dưới 1.000 PI có thể cập nhật một phần khi lỗi đã được chấp nhận. Không mở lại yêu cầu rollback cũ nếu quyết định này vẫn hiệu lực.
- Voucher 9508, bản TP nháp mục 3.5. Có thể thiết kế kiểm routing voucher và variation trước khi biết nơi lưu output. Tách câu hỏi về nơi lưu, retry, kết nối log và tiêu chí dữ liệu cuối. Kiểm lại quyết định hiện hành trước khi đưa bất kỳ câu nào vào báo cáo thực tế.
- Hai tình huống trên chỉ để đánh giá phương pháp, không phải mặc định cho ticket mới.
