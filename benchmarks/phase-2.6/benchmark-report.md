# Đánh giá model · 21/12/2026

**Giữ routing hiện hành và chưa mở Phase 3.** Không có cặp đo vòng 2. Trong hai dòng usage cục bộ, một dòng sai schema, dòng còn lại thiếu model, token và thời lượng. Không suy ra mức tiết kiệm. [Vòng 1](../../docs/review/2026-12-16-benchmark-model.md) chỉ đạt 2/3 mẫu mỗi phương án.

## 6.17 · Bộ mẫu v1

[Manifest](manifest.json) khóa năm prompt. Ba mẫu giữ nguyên từ vòng 1, thêm report và retest. Đối chiếu [đáp án](rubric.md) sau khi nhận câu trả lời.

## 6.18 · Quy trình đo

Sau 1–2 tuần có số đo hợp lệ theo [usage](../../rules/usage.md), chọn các model L1–L3 khả dụng cho từng agent trong config/models.yaml. Chạy từng prompt ở phiên CLI mới không có đáp án. So mặc định với ứng viên cùng quyền, công cụ, phiên bản CLI và prompt. Chỉ đổi model hoặc effort mỗi đợt, lặp tối thiểu hai cặp. Ghi riêng theo nhà cung cấp, không cộng token giữa nhà cung cấp.

Từ gốc repo chạy `python3 benchmarks/phase-2.6/evaluate.py < measurements.jsonl`. Mỗi dòng theo ví dụ dưới, thay toàn bộ giá trị bằng dữ liệu đo. conditions là mã giao thức chung cho cặp, session là mã ẩn danh duy nhất, repeat là số cặp. Ghi lượt sửa cùng nhánh theo thứ tự đến khi đạt, dùng null cho số đo thiếu. Lưu câu trả lời đã lọc, nhận xét và quota theo mã phiên ngoài Git.

```json
{"case":"9508","sha256":"từ manifest","conditions":"cli-v1","repeat":1,"arm":"baseline","session":"s1","agent":"codex","provider":"openai","model":"ID thực","effort":"medium","accepted":false,"critical":true,"input_tokens":null,"output_tokens":null,"duration_ms":null}
```

Nhánh còn lại dùng candidate. Script cộng cả lượt sửa, giữ null nếu thiếu. Với lượt chưa đạt, tổng chỉ là chi phí đã phát sinh.

## 6.19 · Quyết định tạm thời

Kiểm tra đủ mẫu, lượt lặp, tỷ lệ thiếu và tính tương đương từng cặp trước khi chọn. Loại ứng viên bỏ sót lỗi trọng yếu hoặc giảm chất lượng. Chỉ đổi cấu hình công đoạn có lợi ích thời gian hoặc token đo được đến khi đạt. Chạy lại test router và đánh giá chi phí bàn giao thủ công trước khi mở Phase 3.
