---
name: test-data-generator
description: >-
  Tạo test data synthetic tối thiểu, riêng từng test case từ TC/TP và BA/Dev.
  Dùng MCP đọc schema/routing của DB/services được Dev chỉ định; hỏi người dùng
  nhập đích còn thiếu. Dùng khi tạo test data, mock data, message queue hoặc file
  seed; mặc định sinh file, không tự seed hoặc chạy test thực tế.
---

# Test Data Generator

Viết tiếng Việt, giữ field kỹ thuật. QA phải biết **từng data đưa vào đâu, làm thế
nào và so expected nào**. Giữ nguyên TC-ID; scope chính là TC/TP người dùng đưa.

## 1. Chọn đích và đọc contract

- Đọc TC/TP, BA cho rule và Dev/code cho flow/mapping. Với Sheet, lấy metadata/header
  rồi đọc đúng range có expected; ghi locator nguồn.
- **Dev đã chỉ rõ DB/services:** tự đối chiếu MCP đang khả dụng với đúng môi trường
  và đích trong Dev; dùng MCP chỉ đọc lấy schema/routing cần cho TC. Không hỏi lại
  thông tin đã có, không dừng ở fixture logic khi MCP lấy được contract thật.
- **Dev chưa chỉ rõ hoặc chỉ nêu một phần:** cho user tự nhập phần thiếu: môi trường,
  DB/service, table/collection hoặc exchange/queue/routing key, endpoint và cách truy cập.
  Hỏi gộp một lượt ngắn; không tự chọn đích bằng cách quét toàn hệ thống.
- Khi cần DB/service, đọc [mcp-service-routing.md](references/mcp-service-routing.md).
  Thiếu kết nối/quyền hoặc sai môi trường: báo chính xác, hỏi thông tin cần thiết,
  tiếp tục phần offline độc lập; phần phụ thuộc là `needs-confirmation`.
  Password/token nhập qua secret local, không qua chat hoặc fixture.

## 2. Đọc vừa đủ và tránh làm lại

- Lập matrix ngắn TC → rule → field → đích → data tối thiểu → expected. Gom TC cùng
  schema để đọc schema một lần; vẫn materialize payload riêng từng case/subcase.
- Chỉ đọc section BA/Dev, code và bảng/queue liên quan. Batch lượt đọc độc lập, giữ
  bước phụ thuộc tuần tự. Không tải cả wiki/repo/database hay đọc cùng nội dung cho
  từng TC. Metadata trước; sample chỉ khi còn thiếu shape/đơn vị: 1–3 record với
  projection cần thiết và loại PII/secret. Không SELECT * để khám phá hàng loạt.
- Lưu schema/routing một lần trong spec với env, đích, thời điểm, nguồn/query và
  version/build nếu biết. Trong cùng task, dùng lại khi đích/version không đổi;
  lần chạy mới kiểm freshness trước khi dùng snapshot cũ. Chỉ đọc lại để giải quyết
  thay đổi, field thiếu hoặc mâu thuẫn cụ thể. Không hứa giảm token/tốc độ khi chưa đo.
- Không nạp mọi reference mặc định. Dùng [output-templates.md](references/output-templates.md)
  khi ghi file; [queue-and-crawling.md](references/queue-and-crawling.md) cho queue/parser;
  [data-design-techniques.md](references/data-design-techniques.md) khi chọn partition/biên;
  [personal-experience.md](references/personal-experience.md) cho sở thích chi tiết chưa
  có ở đây; [source-map.md](references/source-map.md) khi cần mẫu nguồn, không mở lại task mẫu.

## 3. Data tối thiểu và expected có nguồn

- Mỗi case độc lập một dataset, ít record nhất đủ chứng minh TC; mặc định một entity
  chính, thêm đối chứng có lý do. Có thể dùng chung generator, không yêu cầu QA ghép
  patch/mượn data case khác. Null/absent/0/empty hoặc A/B khác nhánh cần file riêng.
- Giữ required fields; negative chỉ phá điều kiện đang kiểm. Không tự mở rộng scope.
  Cố định seed/clock/timezone; tên dễ đọc, số tròn khi không kiểm precision. Dùng
  Decimal/integer cho tiền, giữ chính xác ID/reference; numeric-only ID theo contract
  và vùng test, không ép prefix chữ. Chỉ synthetic, không sao chép record thật.
- Schema runtime đúng môi trường quyết định type/default/index/constraint; sample
  không chứng minh required/FK. BA/AC đã duyệt quyết định expected. Dev/runtime trái BA:
  ghi discrepancy gồm hai nguồn, TC bị ảnh hưởng và người cần chốt; không chọn ngầm.
- Expected riêng input: giá trị/count/state/routing cụ thể, phép tính cho tiền; tách
  assertion đã biết khỏi phần chưa chốt. Không dùng actual làm oracle duy nhất.

## 4. File và hướng dẫn từng case

Giao spec gọn, manifest, traceability và folder riêng từng TD theo output template.
Runbook ngắn từng case (có thể nằm trong spec nếu case đơn giản) có bảng:

| File/phần data | Đích chính xác | Thao tác + thứ tự | Job/API chạy | Verify + expected |
|---|---|---|---|---|
| Input/state | MCP alias + env + table/collection hoặc exchange/queue/key | Seed/publish/configure | Tên đã xác minh | Exact IDs/field/count |
| Metadata/oracle | Không push | Đọc để tham chiếu/so | — | Expected file |

- SQL/CSV/message phải đúng contract; tách input, state, expected. Payload ready không
  placeholder/field lạ/comment/TC-ID. Malformed JSON dùng `.txt`/`.bin` để giữ nguyên lỗi.
- Thiếu DDL/routing: ghi mapping còn thiếu và `chưa seed được`. Materialize dãy giá
  thành row theo ngày, subcase thành payload riêng; count/fault description không phải
  data đã push được. Volume lớn dùng generator có seed/count/giới hạn, không sinh file lớn mặc định.
- Giải thích/schema chung chỉ ghi một lần; runbook từng case ghi data, khác biệt và link
  cần thiết. Không chép toàn fixture, TC và hướng dẫn chung sang nhiều file.
- Setup theo dependency; verify đúng ID và observation window đã xác nhận. Cleanup
  chỉ exact IDs/key của run với ownership/count precheck; không TRUNCATE/purge/flush/wildcard delete.

## 5. Kiểm tra và giao kết quả

- Kiểm cú pháp, required/type/unit/reference, coverage TC/subcase, nguồn expected, đích
  và cleanup. `scripts/validate_dataset.py <root>` chỉ kiểm integrity/JSON, không chứng
  minh business/schema/runtime. Generator mới/sửa cần kiểm tính tái lập.
- Báo ready/needs-confirmation/blocked và lý do; thiếu oracle/đích không tính ready.
  Ready offline không có nghĩa đã seed/pass integration. Khi đủ bằng chứng thì giao,
  chỉ mở rộng kiểm tra để giải quyết lỗi/rủi ro cụ thể.
- Mặc định chỉ sinh file và đọc MCP. Ghi DB/publish/API ghi hoặc chạy job cần user đã
  cho phép rõ hành động và môi trường non-production; cấp credential không phải quyền
  seed. Không tự ghi Jira/Sheet/Wiki nguồn; không đưa secret vào output/log/lệnh hiển thị.

## PI IDs riêng cho task 9432
Dùng bảng MySQL testing chung `eca_crawler.product_item_vouchers` theo contract. Mỗi case/subcase có PI IDs synthetic riêng, xác nhận không trùng toàn bộ manifest. Không tạo bảng PI list theo case. Seed/cleanup chỉ đúng owned IDs và marker; giữ active/crawler_type theo scenario.
