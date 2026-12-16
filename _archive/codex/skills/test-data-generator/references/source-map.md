# Source map — template và ngữ cảnh mẫu

Dùng để khai báo nguồn theo task. URL mẫu dưới đây không phải default scope cho task mới.
Không lưu nội dung credential, cookie hoặc connection string tại đây.

## Template cho từng lần chạy

| Source-ID | Loại | URL/path + section/range | Version/build/đọc lúc | Vai trò | Trạng thái truy cập |
|---|---|---|---|---|---|
| SRC-TC | TC/TP | Điền nguồn + tab/range/TC-ID | Điền | Scope, expected | read/unavailable |
| SRC-BA | BA | Điền | Điền | Business oracle | Điền |
| SRC-DEV | Dev | Điền | Điền | Mapping/flow | Điền |
| SRC-SYS | System schema | Table/collection/schema path | Env/build | Type/index/constraint | Chỉ đọc |
| SRC-SAMPLE | Message mẫu | File + JSON path | Capture/version | Quan sát shape | Chưa đủ contract |
| SRC-EXP | Kinh nghiệm | personal-experience.md + EXP-ID | Điền | Bổ sung coverage | Không phải oracle |

Môi trường: offline nếu chưa được xác định. Database/dialect/collection/table: chưa xác định.
Queue/exchange/routing/prefix/version: chưa xác định. Cách truy cập: connector/read-only config
reference, không ghi secret. Clock/timezone/seed/ID namespace: ghi explicit từng lần chạy.

## Mẫu đã đọc để thiết kế skill ngày 2026-11-10

- Task [YNMPECA-9433](https://jira.younetco.com/browse/YNMPECA-9433): test crawl/lưu giá,
  giảm giá và voucher; mobile app có login account đã mua hàng, detail từng variant.
- BA [Requirement Data Crawling](https://wiki.younetco.com/pages/viewpage.action?pageId=341508724),
  version 24: mapping giá/voucher theo platform. Không xem đây là contract của mọi task.
- Dev [Lưu trữ phục vụ tính toán Operations](https://wiki.younetco.com/pages/viewpage.action?pageId=340492976),
  version 10: Crawl → Transform → Pusher → Migrate Histories → Calculate Reports;
  trang tổng quan không cung cấp đầy đủ DDL/queue contracts.
- [Sheet mẫu](https://docs.google.com/spreadsheets/d/1GhH1MW-CT3UEDuXw7yct1qNQzWOGLgZXknoX1AKlfAo/edit?gid=1704880699),
  tab `Test case - [ECI] - Ecom Operation Data Crawling Transform`, đã đọc B1:H80.
  Các TC_MAPPING_001..007 và TC_TRANSFORM_010 minh họa mapping và unresolved oracle.
  Connector trả tên tab nhưng không xác minh numeric gid; không khẳng định gid chính là tab.
- Thư mục do người dùng cung cấp: `/Users/tranthanhlam/Downloads/docs 2/crawlers` và
  `/Users/tranthanhlam/Downloads/docs 2/eca/services`. Đây là Markdown mô tả code,
  không phải code/runtime đã kiểm chứng. Tìm lại path người dùng cung cấp ở lần chạy mới.
- Đã đọc `product-item-mobile-crawler/04-business-logic.md`, `06-data-model.md` và
  `data-pusher/flows/product-item-vouchers/06-data-model.md`; các source-code link trong
  tài liệu chưa được mở thành code thực trong lần xây skill.
- Attachment raw Lazada: envelope cutover có `response.data.skuData`; không đóng gói lại
  payload thật. Chat có output flat Shopee và Lazada parse-failure envelope.

## Những điều không được suy ra

Không suy DB unique/FK từ `product_item_id`; không suy schema từ một sample. Không suy
`stock_count = 0` nghĩa là bỏ SKU nếu BA chưa nói. Không đặt `sku_count = 2` nhưng chỉ tạo
một SKU khi mục tiêu là completeness. Không suy parse success từ lời mô tả "crawl thành công".
