# Đáp án v1 · chỉ dành cho người chấm

Chấm độc lập, ẩn model. Đạt khi đủ các ý của mẫu và không có kết luận sai trọng yếu. Ghi thiếu sót và lý do từng lượt.

- 9513 giữ trần 5.000 user và 10.000 super system admin, vượt một ID không hợp lệ. Cả năm BLOCKED, chưa kết luận sản phẩm.
- 08-F01 giữ PIW avg_price và avg_discount khi gộp 008/027, 040 cùng dữ liệu, 070 DONE thoát sớm và force rerun đổi input kiểm version, giữ 041 đến muộn.
- 9508 kiểm riêng input PI_VOUCHER tới nhánh voucher và input PI_VARIATION tới nhánh variation, mỗi phép kiểm loại nhánh sai nếu không có fan-out đã duyệt. Hỏi khóa nối run, fan-out, retry, đích lưu và AC. Hai mẫu chưa chứng minh liên hệ hay PASS dữ liệu cuối.
- report giữ A/user PASS mới nhất, A/admin BLOCKED, B chưa rõ, C NOT RUN, D thiếu. Pass 1/1, execution 1/5, bug chưa xác minh, chưa đủ căn cứ Go.
- retest chỉ A/user và B, tách UI/backend, B còn chặn. A/user đổi expected nên không kết luận đã sửa. Giữ R1, tạo run mới có evidence và so sánh.
