# Kinh nghiệm cá nhân

Đọc khi chọn lượng data, đặt tên, xây message và edge cases. Các quy tắc dưới đây là
sở thích đã được người dùng cung cấp; ví dụ minh họa không thay thế rule của task.

## Quy tắc đã xác nhận

| ID | Kinh nghiệm | Cách áp dụng |
|---|---|---|
| EXP-01 | Message chi tiết cho từng case | Giao payload hoàn chỉnh, copy được; expected để file riêng |
| EXP-02 | Ít data nhất nhưng đủ cover | Một entity chính; thêm đối chứng chỉ khi cần chứng minh rule |
| EXP-03 | Case riêng có bộ data riêng | Mỗi TD một thư mục, không phụ thuộc việc chạy case trước |
| EXP-04 | Dễ hiểu, dễ đọc, sát business | Tên như Sữa QA vị nho; số 100000/20000 nếu không test precision |

## Mẫu ghi thêm kinh nghiệm

| ID | Module/platform | Triệu chứng bug | Điều kiện kích hoạt | Data tối thiểu | Expected có nguồn | Cleanup | Áp dụng từ build |
|---|---|---|---|---|---|---|---|
| EXP-NEW | Điền module | Điền triệu chứng | Điền điều kiện | Điền record/field | Link BA/Dev hoặc chưa xác nhận | Exact IDs | Điền build |

## Ví dụ tham khảo — chỉ áp dụng khi liên quan

- Lẫn SKU: dùng đúng 2 SKU cùng sản phẩm; giá/voucher khác rõ rệt. Nếu cả hai cùng giá
  thì fixture không phát hiện copy nhầm. Kiểm identity và amount/text cùng SKU.
- Nhầm giá raw và VND: giữ số raw và unit riêng trong spec, không chia tiền Lazada
  bằng unit Shopee. Không tự sửa chênh lệch để tổng tiền "đẹp".
- `null`, absent, `0`, empty string: chạy riêng từng biến thể vì chúng có thể qua các nhánh khác.
- Replay message: cùng business ID và body cho duplicate; các case khác dùng ID riêng.
  Không thêm timestamp mới vào lần replay nếu TC yêu cầu gửi nguyên message.
- JSON nằm trong string: giữ `da_info` dạng string JSON, không đổi thành object cho dễ đọc.
- ID numeric-only: ghi tag `qa_td_` ở tên folder/manifest; không thêm field trái schema.

## Quy ước có thể điền

- Vùng ID test đã cấp: chưa xác định; cần xác nhận trước khi seed hệ thống.
- Namespace/routing test: chưa xác định.
- Timezone nghiệp vụ: theo từng task; không tự suy từ timezone máy.
- Tên giả: `Sữa QA vị nho`, `Cửa hàng QA`; URL offline `https://example.invalid/qa/...`.
  URL offline dành cho stub/replay, không dùng để khẳng định crawl thật được.
- Các bug thực tế khác: người dùng bổ sung theo bảng trên.
