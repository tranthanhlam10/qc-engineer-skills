# Checklist thiết kế data theo kiểu field và datastore

Dùng có chọn lọc theo TC. Không tự sinh mọi tổ hợp. Mỗi negative chỉ thay điều kiện mục tiêu.

## Theo kiểu field

| Kiểu | Đại diện và biên | Điều phải xác nhận |
|---|---|---|
| Required/nullable | absent, null, empty, whitespace, valid | absent khác null; default, trim |
| String | min−1/min/min+1, max−1/max/max+1; Unicode tiếng Việt, emoji; chuỗi dài | max theo byte/code point/grapheme; encoding, collation |
| Enum/boolean | từng partition được TC yêu cầu; sai case; số 0/1 vs false/true; unknown | enum/version thực; không coi observed values là đầy đủ |
| Number/money | 0, âm, min/max ± step; decimal; precision; overflow | unit/currency, Decimal scale, rounding, signed/unsigned |
| ID | đúng format, sai type, missing; duplicate; >2^53 | ID string hay number; không stringify trái contract |
| Time | trước/đúng/sau mốc; UTC offset; ranh giới ngày/tháng/năm; leap day; past/future; sai format | clock, timezone, precision, inclusive/exclusive, DST nếu timezone có DST |
| Array/object | absent/null/empty; một/nhiều; sai type; key dư; thứ tự | cardinality, additionalProperties, order significance |
| Nội dung đặc biệt | dấu nháy, backslash, xuống dòng, HTML/script, SQL/NoSQL injection string | dùng như literal data offline; không thực thi payload |

Boundary theo độ phân giải thật: tiền integer VND dùng 1, thời gian timestamp millisecond
có thể dùng 1 ms; không mặc định mọi boundary là ±1 integer.

## Theo datastore/entrypoint

- API: route/method/content-type, payload và expected status/body; tách validation business
  khỏi DB constraint. Không tự bịa endpoint hoặc HTTP code khi chỉ có schema.
- SQL: PK/unique/FK/check/default, parent-child, duplicate/orphan, collation, transaction và
  thứ tự insert. Insert record mồ côi chỉ là negative fixture; không coi seed thành công.
- MongoDB: collection validator, BSON type, ObjectId/date, nested arrays, unique/sparse/
  partial index; JSON serializable không đồng nghĩa đúng BSON hay đúng validator.
- ClickHouse: engine, order/partition key, version column, nullable và eventual merge.
  Không suy dedup/unique/FK từ tên field; kiểm hành vi query trước/sau merge nếu TC yêu cầu.
- Redis: key type, member/score, TTL, lock ownership; dataset phải mô tả cả initial state.
  Không dọn key chứa member khác; set/zset cleanup theo exact member.
- Queue: schema/version nếu tồn tại; valid, thiếu field, sai type, duplicate/idempotency,
  out-of-order, oversize, malformed. Ghi headers/properties và delivery order riêng.
  Không giả định có DLQ/retry/schema version hoặc exactly-once khi chưa có bằng chứng.
- CSV/file import: header/order, delimiter, UTF-8/BOM, quoting newline/comma, null marker,
  locale số/ngày. Phân biệt CSV parser error với row validation error.
- State/relationship: enabled/disabled/deleted, duplicate/orphan, stale version, sequence
  transition; mỗi state độc lập có snapshot riêng, sequence có lịch explicit.
- Volume/performance: generator seed cố định, distribution/skew/selectivity và giới hạn;
  file sample + count/checksum. Không gọi volume generator là load test đã chạy.

## Tiêu chí tối thiểu

1. Một case valid thường cần 1 entity chính và các parent bắt buộc.
2. Chống lẫn SKU/tenant cần ít nhất 2 entity có fingerprint giá trị khác nhau.
3. Duplicate cần 1 unique payload + 2 delivery (trừ khi TC kiểm khác).
4. Out-of-order cần ít nhất 2 event và thứ tự gửi explicit; không sort lại khi export.
5. Case chọn từ tập hợp cần đủ đối chứng để phân biệt rule, không thêm 10 voucher nếu 2 đủ.
6. Case thời gian cần frozen clock; không dùng timestamp cũ so với runtime hiện tại rồi
   tuyên bố hợp lệ. Thiếu freeze capability thì chuyển thành template tham số hóa.
