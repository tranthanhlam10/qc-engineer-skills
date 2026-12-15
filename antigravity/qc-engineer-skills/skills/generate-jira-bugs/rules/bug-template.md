# Template nội dung bug Jira

Dùng template đầy đủ cho bug từ test case/Sheet và template tối giản cho bug nhập trực tiếp trong chat. Giữ nguyên nội dung tester trong Description; riêng Summary có thể được rút gọn theo rule bên dưới và phải hiện ở preview để review.

Tất cả section heading và nhãn metadata do template sinh ra phải dùng tiếng Anh. Nội dung tester nhập có thể là tiếng Việt hoặc tiếng Anh và phải được giữ nguyên.

Template bên dưới mô tả nội dung logic. Runtime hiện tại render các section thành Jira Server wiki markup (`h3.`, `*`) theo cấu hình integration.

## Summary

```text
[MODULE/FEATURE] Hành vi lỗi quan sát được
```

Ví dụ:

```text
[Price Monitoring - Export] File XLSX vẫn chứa cột Total Sold
```

Không dùng `[BUG][TC_ID]`, priority, test type hoặc câu mục tiêu kiểm thử như “Kiểm tra...”.

Với Sheet/file:

- Ưu tiên `BUG SUMMARY` khi đây là tên lỗi rõ ràng.
- Nếu thiếu `BUG SUMMARY` hoặc nội dung chỉ là mục tiêu “Kiểm tra/Verify/Validate/Test...”, sinh theo `[MODULE/FEATURE] Triệu chứng ngắn - case: Đối tượng kiểm thử`. Triệu chứng luôn đứng trước để đọc tiêu đề là biết lỗi gì.
- “Triệu chứng ngắn” lấy từ Actual Result nhưng bỏ ví dụ, trigger và chi tiết lặp lại; không bê nguyên Actual Result vào Summary. Không cắt giữa đoạn code span trong dấu backtick.
- “Đối tượng kiểm thử” lấy từ `TEST NAME` sau khi bỏ metadata và động từ mục tiêu; đây chỉ là ngữ cảnh và bị bỏ trước khi cắt ký tự nếu Summary vượt giới hạn (`dropped_test_context`).
- Actual Result không mô tả triệu chứng thì KHÔNG ghép vào Summary: dùng `[MODULE/FEATURE] Đối tượng kiểm thử - chưa xác định triệu chứng` và chặn tạo Jira theo `actual_not_a_symptom` (chi tiết trong `quality-rules.md`).
- Không thêm nguyên nhân, tác động hoặc dữ kiện không có trong nguồn.
- Giới hạn `summary.max_length` mặc định 120 ký tự.
- Draft phải lưu `summary_proposal.source`, `summary_proposal.symptom_state`, `summary_proposal.symptom_issue`, `summary_proposal.transformations` và `summary_proposal.review_required=true` để tester review được thay đổi.

Ví dụ Sheet/file:

```text
[Label Validation] Model `SAMSUNG Galaxy S21` vẫn còn - case: Reset Brand và Model khi đổi Industry
[Label Validation] Chỉ người có quyền xem mới thấy chức năng - chưa xác định triệu chứng
```

Riêng nguồn chat, dùng `Testname` làm Summary. Chỉ loại metadata prefix priority/test type có trong policy, trim khoảng trắng và cắt theo giới hạn cấu hình; giữ nguyên prefix không nhận diện và không thay nội dung bằng Actual.

## Description

### Nguồn chat — template tối giản

```markdown
### Steps to reproduce

<Step>

### Actual result

<Actual Result>

### Expected result

<Expected Result>
```

Đây là ba section bắt buộc. Chỉ thêm Preconditions, Test data, Diagnostic data, Affected targets, Evidence hoặc Notes khi tester thực sự nhập; không thêm placeholder `Evidence`, `Diagnostic data` hay `Source information` cho chat.

### Nguồn test case/Sheet — template gọn

```markdown
### Preconditions

<PRE-CONDITION if provided>

### Steps to reproduce

1. <Step 1>
2. <Step 2>
3. <Step 3>

### Actual result

<ACTUAL RESULT provided by the tester>

### Expected result

<EXPECTED RESULT>

### Test data

<TEST DATA if provided>

### Evidence

- <Screenshot URL>
- <Log URL>
- <Video URL>
```

Chỉ sáu section trên được phép xuất hiện trong Description của Sheet/file. Bỏ `Preconditions`, `Test data` hoặc `Evidence` khi nguồn không có dữ liệu; không thêm placeholder. Diagnostic, target, label và source metadata vẫn được dùng để kiểm tra hoặc dựng Jira fields nhưng không render vào Description.

## Jira fields

- `project`: bắt buộc lấy từ related task (`YNMPECA-9361` → `YNMPECA`); không lấy project độc lập từ tester nếu không khớp task.
- `related task`: metadata bắt buộc của batch; không có task thì không dựng preview hoặc tạo bug.
- `issue link`: mỗi bug tạo thật phải có link loại `Relation` với related task. Quan hệ này là issue link, không phải parent/sub-task và không cần chèn vào Description.
- `issuetype`: mặc định `Bug`.
- `priority`: ưu tiên field nguồn, sau đó metadata prefix Testname, cuối cùng dùng default `Major(P3)` trong policy. Payload Jira dùng đúng tên `Blocker(P1)` / `Critical(P2)` / `Major(P3)` / `Minor(P4)` / `Trivial(P5)`.
- Sheet `High` → `Critical(P2)`, `Medium` → `Major(P3)`, `Low` → `Minor(P4)`. Trống → `Major(P3)`.
- `labels`: chỉ thêm label thuộc allowlist trong [bug-label-rules.md](bug-label-rules.md). Nếu nguồn không cung cấp label thì dùng `found-in-qc`.
- Không tự thêm `generated-by-qc`, `linked-testcase`, `no-testcase` hoặc label ngoài allowlist.
- `Found In Environment`: dùng custom field Jira với một trong `Testing`, `Staging`, `Production`; nếu nguồn bỏ trống thì dùng `Testing`.
- `assignee`: không map từ `ASSIGNED TO` nếu chưa có Jira account ID.
- Nếu tool Jira không hỗ trợ label/custom field, không được tuyên bố đã set; dùng REST script hoặc báo rõ giới hạn.
