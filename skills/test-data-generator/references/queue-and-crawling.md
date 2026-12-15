# Queue và ví dụ crawling voucher

Đọc khi test message/pipeline; phần nền tảng dưới đây chỉ áp dụng task mẫu tương ứng.

## Tách tầng dữ liệu

| Tầng | Dữ liệu | Cách dùng |
|---|---|---|
| Loader/source | id, platform, crawler_type, social_id, shop_id, schedule/state | Input đi crawl; không phải price output |
| Response platform | HTTP content từ mobile service | Stub scraper/parser, giữ nested shape |
| Platform envelope | platform/domain/source_info/response/crawled_date/is_pre_extract_success | Replay đúng input downstream tương ứng |
| Raw storage | response có thể nén; message_id | Không thay bằng object plaintext nếu contract là compressed |
| Transform output | Flat price/sku/voucher fields | Test mapper/pusher; không dùng thay raw response |
| Finish/source-update | identity, scheduling/error/tier state | Test updater; khác DTO giá |

Ghi producer, consumer, entrypoint, serialization, logical/physical routing và schema version
nếu có bằng chứng. Metadata `TD-ID`/sequence để sidecar nếu message không có field tương ứng.
Không tự thêm correlation ID/version; ghi unknown nếu chưa biết.

## Các điểm cần phát hiện trong mẫu người dùng

1. Shopee input `PI_VOUCHER` và flat output `PI_VARIATION` có thể thuộc hai bước khác nhau;
   cần xác minh fan-out/transform, không đổi crawler_type bằng phép copy đơn giản.
2. Lazada envelope `is_pre_extract_success=false`, `response={}` là mẫu parse-failure theo
   flag/shape. HTTP crawl có thể thành công nhưng parse thất bại. Không dựng happy path
   bằng cách chỉ đổi flag thành true.
3. Raw Lazada cutover dùng `data.skuData[sku].skuSections`, BA minh họa `skuInfo[].price`
   và `promotionPanel.skuPromotionPanel`. Ghi khác version/shape, xác minh mapper cutover;
   không chép path legacy vào cutover rồi gọi đó là response platform thực.
4. Tài liệu crawler BL-13: cutover khi api chứa `cutover`, hoặc sections là array và không
   có module; phải có data và sections array. Đây là documented parser criterion,
   không chứng minh DTO transform đúng hoặc integration đã pass.
5. `coreData.vouchers` là danh sách voucher; không mặc định mọi voucher đều được áp dụng,
   không chọn max hoặc cộng tất cả nếu thiếu rule chọn/stacking/min-spend/cap.
6. Theo BA và TC_MAPPING_001, Shopee VN có unit 100000: 120000000000 → 1200000;
   2400000000 → 24000; 5880000000 → 58800; 24578400000 → 245784;
   87141600000 → 871416. Tổng kiểm: 1200000−24000−58800−245784=871416.
   Đây là check cho ví dụ này, không phải công thức voucher phổ quát.
7. Platform min_spend trong đoạn BA mẫu là 400000 VND, flat output chat là 300000.
   Hai sample chưa chứng minh cùng event/version; ghi sai khác cần xác nhận, không khẳng định bug.
8. Voucher text rule trong BA có chỗ nhắc `discount_amount`, còn ví dụ có breakdown text.
   TC_MAPPING_001/007 còn NC-04 về text/output và nhiều voucher. Không tự chốt chọn/tổng hợp.
9. Theo tài liệu crawler BL-06, parse error không retry crawl hoặc source-update; raw và
   platform error output vẫn phát. HTTP failure/retry là nhánh khác. Expected dựa tài liệu
   phải ghi mức documented cho đến khi xác minh build.

## Một bộ data cho từng case

Folder TD chứa đầy đủ input cần tại entrypoint, expected có nguồn và state/setup riêng.
Nếu test parser thì input là raw, flag parse kết quả nằm ở expected. Nếu test downstream
thì envelope có flag là input. Không nhầm flag do người tạo fixture đặt với kết quả parser.
Mỗi SKU đối chứng dùng amount/text khác nhau và ID nhất quán ở source, map key, selected SKU.
Chỉ dựng các tầng cần cho TC; tầng chưa có contract ghi thiếu, không bịa để đủ chuỗi end-to-end.

## Sequence và phép đo

- Duplicate: ghi 2 delivery của cùng file, cùng identity/body; không tự kết luận dedup.
- Out-of-order: file từng event + thứ tự explicit; freeze event time và processing time riêng.
- Negative: absent khác empty/null/wrong-type. Malformed lưu raw bytes và mô tả encoding.
- Retry: input counter + config threshold + từng attempt, không chỉ final message.
- No-output: nêu observation window/config; chỉ kiểm đúng test IDs. ACK, DB commit và
  trạng thái hai nhánh A/B là các assertion riêng, không gộp thành một "success".
