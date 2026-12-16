# MCP: chọn đích và đọc contract

## Quyết định kết nối

1. Trích đích Dev chỉ định cùng locator nguồn. Đối chiếu tool MCP thực sự khả dụng,
   environment và endpoint; tên alias có chữ testing chưa đủ chứng minh đúng đích.
2. Dev thiếu DB/service: hỏi user tự nhập. Có DB nhưng thiếu bảng/queue hoặc nhiều
   môi trường phù hợp: chỉ hỏi phần thiếu, không đoán từ tên gần giống.
3. Đúng đích + MCP hoạt động: chủ động đọc metadata liên quan. Thiếu tool: báo rõ, hỏi
   profile/endpoint hoặc DDL/routing export. API/CLI đọc đã cấp quyền có thể là fallback;
   ghi rõ cách đọc, không gọi đó là MCP đã hoạt động.
4. Auth lỗi: không lộ secret; chỉ thử lại khi có bằng chứng mới (credential/host/config
   được sửa), không lặp cùng credential hoặc thử nhiều password. Redis đã được user yêu
   cầu tạm bỏ qua trong phiên setup; không tự thử lại khi task không phụ thuộc Redis.

## Chỉ đọc metadata cần cho TC

| Hệ thống | Đọc trước | Chỉ bổ sung khi cần |
|---|---|---|
| MySQL | Cột/type/null/default, PK/index/FK của bảng Dev nêu | DDL/engine, quyền cần cho seed; dùng `database.table` |
| ClickHouse | Cột, engine, order/version key, local/distributed, timezone | Xác định bảng INSERT vật lý; SELECT `_distributed` không chứng minh đích INSERT |
| MongoDB | Collection, validator, index | Projection 1–3 document để hiểu shape; sample không phải required schema |
| RabbitMQ | Vhost/exchange/type/queue/binding/routing qua management metadata | TTL/DLX/arguments theo TC; AMQP auth không chứng minh management API hoạt động |
| Solr | Core/collection/alias, schema/uniqueKey | Field type/dynamic field và query verify; HTTP 200 không chứng minh MCP đã đăng ký |
| Redis | DB index, key pattern/type/TTL theo đích Dev | SCAN có giới hạn theo key cần; không KEYS *, không đọc toàn cache |

Lấy schema dùng chung một lần, lưu query/nguồn, thời điểm, env/version biết được trong
spec. Không chép response thô lớn vào hội thoại. Không consume/get message để khám phá
queue vì có thể đổi trạng thái/thứ tự. Không quét các DB ngoài scope chỉ vì user có quyền.

## Profile đã chuẩn bị trong phiên setup 2026-11-11

Đây là gợi ý discovery, cần kiểm tool và đúng đích trước khi dùng; không gán mọi task
vào các profile này và không tự cài lại server để generate data.

| Alias/hệ thống | Bằng chứng phiên setup |
|---|---|
| `clickhouse_testing` | MCP initialize/list_databases thành công |
| `mongodb_testing` | MCP list-databases thành công |
| `mysql_testing` | MCP SHOW DATABASES thành công; execute_sql có khả năng ghi, chỉ gọi câu đọc |
| Solr testing | HTTP Basic Auth đọc thành công, chưa đăng ký MCP |
| RabbitMQ | AMQP auth thành công, chưa đăng ký MCP; thiếu management endpoint |
| Redis | Auth chưa thành công, user yêu cầu tạm bỏ qua |

Không lưu host/password/URI có credential trong skill. Không coi readOnlyHint là bằng
chứng DB đã chặn ghi; tài khoản có thể rộng quyền hơn thao tác cần thực hiện.

## Phần thiếu và bước thực thi

Hỏi user phần cần thiết: environment; DB/service + table/collection/queue; endpoint,
port/TLS/tunnel hoặc MCP profile; cơ chế xác thực qua secret local. Không yêu cầu dán
password/token vào chat. Thiếu đích/contract: phần phụ thuộc needs-confirmation, tiếp
tục phần offline độc lập; không bịa SQL/payload ready.

Ghi/seed/publish chỉ khi user đã cho phép hành động và môi trường non-production.
Đối chiếu TD/payload, exact IDs/đích vật lý, quyền và snapshot/cleanup, rồi đọc lại để
kiểm actual. Việc sinh data không tự cho phép consume, tạo table/queue hay chạy job.
