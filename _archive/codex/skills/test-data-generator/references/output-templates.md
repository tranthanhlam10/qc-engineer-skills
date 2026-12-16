# Output templates

## Cấu trúc mỗi lần chạy

```text
test-data/<task>/
  test-data-spec.md
  traceability.csv
  manifest.json
  setup.md
  verify.md
  cleanup.md
  data/TD-001-<ten-case>/input.json
  data/TD-001-<ten-case>/expected.json
  data/TD-002-<ten-case>/message.txt
```

Thêm state/SQL/CSV/sequence hoặc generator theo nhu cầu. Không tạo file trống cho đẹp.
`expected.json` là oracle/sidecar, không publish như input.

Với nhiều datastore/bước, thêm `START-HERE.md` chỉ cách chọn TD và đọc runbook; mỗi TD
có `runbook.md` ngắn. Case đơn giản có thể đặt runbook trong spec để tránh file thừa.
Không copy toàn fixture/TC vào runbook. Schema chung và phép ánh xạ chỉ ghi một lần
trong spec, từng TD link tới section đó và ghi khác biệt.

Mỗi runbook phải có dữ liệu thật hoặc link tới file input đã materialize, kèm bảng:

| File/JSON section | Env + MCP alias + đích vật lý | Thứ tự/thao tác | Job/API | Query verify + expected |
|---|---|---|---|---|
| Input/state | Table/collection hoặc vhost/exchange/queue/key | Seed/publish/configure | Tên đúng nguồn | Exact IDs, field/count |
| Metadata/expected | Không push | Đọc để tham chiếu/so | — | Link oracle |

Chỉ ghi đích vật lý khi đã xác minh. Phần còn thiếu phải ghi rõ `chưa seed được` và
thông tin user/Dev cần bổ sung; không bịa lệnh để lấp chỗ trống.

## test-data-spec.md

- Scope: task, TC-ID đầy đủ, môi trường, entrypoint, version, seed, clock/timezone.
- Source register: Source-ID, link/path/section/range, version, access status/evidence level.
- MCP evidence gọn: đích Dev chỉ định + locator → profile/env đã đối chiếu → metadata
  query/tool + thời điểm → schema/routing liên quan. Lưu một lần cho mọi TC dùng chung;
  không lưu credential, PII hoặc raw response lớn. Snapshot cũ cần kiểm freshness.
- Data Requirement matrix:

| TC-ID/subcase | Entity/field | Type/unit/constraint | Precondition/relation | Rule-ID/source | Min records | TD-ID |
|---|---|---|---|---|---|---|
| TC thật | Field path | Type/unit | State, dependency | Source + locator | Count + lý do | TD-001 |

- Rule mapping: source field → transform → target field, default/null/rounding và provenance.
- Discrepancies: ID, nguồn A/B, giá trị khác nhau, tác động TC, đề xuất và người xác nhận.
- Assumptions: ID, giả định, lý do, ảnh hưởng và điều kiện cần xác nhận.
- Coverage: từng TC/subcase ready/needs-confirmation/blocked; supplemental cases để riêng.
- Validation: kiểm gì, command/result, chưa kiểm gì; phân biệt offline và integration.

## traceability.csv

Cột: `TD-ID,TC-ID,subcase,purpose,entrypoint,input_files,expected_file,record_count,
message_count,rule_ids,source_ids,status,notes`.
CSV phải quote cell có dấu phẩy/xuống dòng. Một TD có thể có nhiều hàng nếu map nhiều TC
trong ngoại lệ được cho phép. Mỗi negative nêu chính xác constraint bị phá.

## manifest.json — contract của validator đi kèm

```json
{
  "task": "QA-DEMO",
  "seed": 42,
  "clock": "2026-11-10T03:00:00Z",
  "timezone": "Asia/Ho_Chi_Minh",
  "scope_tc_ids": ["TC-001"],
  "uncovered": [],
  "datasets": [{
    "id": "TD-001",
    "tc_ids": ["TC-001"],
    "status": "ready",
    "purpose": "Valid payload cho một sản phẩm",
    "entrypoint": "offline API fixture theo contract đã cung cấp",
    "expected": "data/TD-001/expected.json",
    "files": [{"path": "data/TD-001/input.json", "format": "json", "syntax": "valid"}],
    "owned_ids": ["qa_td_demo_001"],
    "notes": "Ready offline; không phải xác nhận được phép seed/publish"
  }]
}
```

`files` chỉ gồm input/state/sequence, `expected` riêng. Path tương đối và nằm trong dataset-root.
`status`: ready / needs-confirmation / blocked. `uncovered`: object `{tc_id, reason}`;
không để TC biến mất khỏi scope khi chưa đủ thông tin. `syntax`: valid / invalid chỉ nói
cú pháp, không nói schema. JSON sai schema vẫn có syntax valid. Malformed JSON:
`{"path":"data/TD-002/message.txt","format":"json","syntax":"invalid"}`.
SQL/CSV/bin/text dùng format tương ứng; validator chỉ kiểm tồn tại/không trống.
Không dùng `needs-confirmation` cho unknown oracle rồi báo tất cả TC đã ready.

## Expected tách khỏi payload

```json
{
  "oracle_status": "confirmed",
  "source_rules": ["BA-R01"],
  "assertions": [{"path": "body.price", "operator": "equals", "value": 100000}],
  "unresolved": []
}
```

Nếu thiếu output contract, assertion có thể diễn đạt nghiệp vụ rõ ràng thay vì field path
bịa. Ghi expected partial và `unresolved`; không dùng null để che giá trị chưa biết.

## Setup / Verify / Cleanup

Setup: prerequisites, quyền/môi trường, thứ tự dependency, frozen clock và ID exact;
commands chỉ khi đủ schema/contract. Verify: SELECT/query với exact IDs, expected counts,
field values, asynchronous window và evidence cần chụp. Cleanup: ownership/count precheck,
child trước parent, exact IDs từng store, kiểm số còn lại = 0; data có sẵn phải giữ nguyên.
Chưa thể tạo lệnh thật thì ghi template/guidance với điều kiện hoàn thiện; không đặt vào
file chạy được có trạng thái ready. Script thực thi nếu được yêu cầu phải fail closed khi
môi trường/destination chưa xác định, không tự kết nối hay publish khi chạy generator.
