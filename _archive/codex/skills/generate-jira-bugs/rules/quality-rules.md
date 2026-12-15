# Quy tắc chất lượng và an toàn

## 1. Hai tầng trạng thái

- `READY_FOR_REVIEW`: đủ dữ liệu cốt lõi để dựng preview cho tester xem. Trạng thái này không phải quyền tạo Jira.
- `CREATE_READY`: preview không còn cảnh báo chặn và có thể được đưa vào batch tạo sau xác nhận.
- `NEEDS_CLARIFICATION`: dựng được preview nhưng còn dữ liệu mơ hồ/không hợp lệ nên mặc định không được tạo.
- `SKIP_EXISTING`: đã có Jira key hoặc đã xác nhận có issue tương đương.
- `INVALID`: Sheet/file thiếu summary/title, steps, expected hoặc actual; hoặc chat không có cả summary/title lẫn actual nên không thể dựng draft có nghĩa.

Không yêu cầu test-case ID hoặc status để một bug đạt `READY_FOR_REVIEW` hay `CREATE_READY`.

Related task là gate ở cấp yêu cầu: thiếu task thì dừng toàn bộ trước preview/tạo; không gắn trạng thái cho candidate nào. Project nhập riêng không khớp task cũng chặn toàn batch.

## 2. Chọn candidate an toàn

- Jira key trống chỉ là điều kiện chống trùng, không phải tín hiệu tạo bug.
- Chấp nhận candidate khi người dùng chỉ định row/ID, có ready flag hợp lệ, yêu cầu rõ lọc status, hoặc mô tả trực tiếp bug trong chat.
- Không có tín hiệu chọn: chỉ preview và yêu cầu chọn; không tạo issue.
- Dùng `--selection-mode candidates` cho trường hợp này; mode bị chặn khi kết hợp với `--create`.
- `--selection-mode all` chỉ dùng cho bug chat hoặc tập dòng đã được chọn trước.
- Status trống hoặc không đổi không làm bug invalid.

## 3. Rule chặn chất lượng

Đánh dấu `NEEDS_CLARIFICATION` khi:

- Actual nói rõ hệ thống đang đúng (“hoạt động bình thường”, “đúng như mong đợi”).
- Actual và Expected có độ tương đồng rất cao thì thêm cảnh báo không chặn để tester review; engine không tự suy luận ngữ nghĩa ngoài các dấu hiệu xác định.

Riêng nguồn **Sheet/file**, các dấu hiệu Actual yếu **không chặn tạo**:

- Actual chứa “cần confirm”, “chưa check”, “chờ kiểm tra”, “đợi dev fix”, “TBC”, “không rõ”, “có vẻ” hoặc tương đương → cảnh báo `actual_needs_confirmation`.
- Actual chỉ nói “lỗi”, “bị lỗi”, “đang lỗi”, “hiện tại đang lỗi”, “không đúng”, “sai” hoặc quá ngắn → cảnh báo `actual_too_vague`.
- Expected và Actual giống nhau → cảnh báo `expected_equals_actual`.
- Nhiều dòng Sheet cùng Actual nhưng khác `TEST CASE ID` không bị `INVALID` vì trùng nội dung.

Nhưng Sheet/file **vẫn chặn** khi Actual không cho ra được triệu chứng để đặt tên bug — cảnh báo chặn `actual_not_a_symptom`, `summary_proposal.symptom_state=unavailable`:

| `symptom_issue` | Dấu hiệu | Ví dụ |
|---|---|---|
| `review_note` | Actual là ghi chú xử lý/đánh giá, khớp `quality.symptomless_actual_markers` | “những case phân quyền cần xem lại”, “nên không cần phải đợi giới hạn” |
| `not_run` | Actual khớp `quality.not_run_markers` | “NOT RUN: case lỗi dịch vụ email” |
| `question` | Actual là câu hỏi (có `?` cuối câu) | “Chỗ này có phải bug không?” |
| `no_observable_symptom` | Sau khi rút gọn không còn triệu chứng, hoặc chỉ còn cụm trong `quality.vague_actuals` | “Hiện tại đang bị lỗi” |

Case bị chặn vẫn ở `READY_FOR_REVIEW` để tester thấy và sửa; gỡ chặn bằng cách bổ sung `ACTUAL RESULT` mô tả hành vi quan sát được hoặc điền `BUG SUMMARY`. `--allow-quality-warnings` chỉ dùng sau khi tester xác nhận rõ.

Nguồn **chat** vẫn chặn tạo khi Actual mơ hồ, chưa xác nhận, hoặc giống Expected.

Đánh dấu `NEEDS_CLARIFICATION` thêm khi:

- Steps không đủ để tái hiện và không có ngữ cảnh thay thế rõ ràng.
- Environment hoặc Priority có giá trị nhưng không map được sang giá trị Jira hợp lệ.
- Evidence URL chứa token, session, password hoặc API key trong query string.

Không chặn khi nguồn bỏ trống các trường có default:

- Environment trống → `Found In Environment = Testing` và cảnh báo không chặn `default_environment_applied`.
- Priority trống → dùng priority prefix hợp lệ nếu có; nếu không có thì `Major(P3)`. Cả hai là cảnh báo không chặn.
- Không có label rõ ràng → label `found-in-qc` và cảnh báo không chặn `default_label_applied`.

Đánh dấu `INVALID` với Sheet/file khi thiếu summary/title, steps, expected hoặc actual. Với chat, giữ draft ở `NEEDS_CLARIFICATION` nếu còn summary/title hoặc actual; không cho tạo cho tới khi đủ dữ liệu. Không bịa browser, environment, account, timestamp, response code, log, screenshot, tần suất, Steps, Expected hoặc root cause.

### Nguồn chat

- `Testname/Summary`, `Step`, `Actual Result`, `Expected Result` là bộ tối thiểu để xét `CREATE_READY`.
- Chat thiếu trường vẫn được parse thành `READY_FOR_REVIEW` + `NEEDS_CLARIFICATION` nếu còn Summary/Testname hoặc Actual. Mỗi trường thiếu phải có cảnh báo chặn rõ ràng.
- Parser xác định chạy trước và không gọi model. Nếu tầng agent đề xuất nội dung còn thiếu, phải ghi rõ là nội dung đề xuất và yêu cầu tester xác nhận; không ghi thẳng vào payload tạo Jira.
- Giữ nguyên câu chữ `Testname` sau khi loại metadata prefix hợp lệ; không viết lại Summary theo Actual và không ép Summary phải theo pattern module.
- Actual ngắn, chứa câu cần confirm hoặc Expected giống Actual vẫn được dựng `READY_FOR_REVIEW`, nhưng có `creation_state=NEEDS_CLARIFICATION` cho tới khi tester override/bổ sung hoặc xác nhận rõ.
- Vẫn chặn khi Actual nói rõ hệ thống đang đúng, khi Environment/Priority/label đã nhập không hợp lệ hoặc khi thiếu một trường cốt lõi.
- Không yêu cầu Evidence, Test Case ID, Module, Test Type, Root Cause, System hoặc Flow để đạt `READY_FOR_REVIEW`.

## 4. Rule summary và description

- Summary mô tả triệu chứng, không mô tả mục tiêu kiểm thử.
- Với Sheet/file, ưu tiên `BUG SUMMARY` mô tả lỗi. Nếu thiếu hoặc chỉ là câu mục tiêu test, tạo `[Module] Triệu chứng ngắn - case: Đối tượng kiểm thử` từ một cụm Actual và Test Name; tối đa 120 ký tự. Vượt giới hạn thì bỏ phần `case:` trước, chỉ cắt ký tự khi riêng triệu chứng đã quá dài.
- Actual không cho ra triệu chứng thì Summary là `[Module] Đối tượng kiểm thử - chưa xác định triệu chứng` và draft bị chặn bằng `actual_not_a_symptom`; không ghép ghi chú, câu hỏi hay “NOT RUN” vào Summary.
- Chỉ áp dụng phép biến đổi xác định trong `summary.py`: bỏ từ mở đầu/lỗi chung chung, chuẩn hóa thuật ngữ theo policy, đưa triệu chứng lên trước trigger và rút gọn cấu trúc ví dụ. Không cắt câu bên trong code span backtick. Không gọi AI ngoài hoặc tự bổ sung dữ kiện.
- Actual nhiều mệnh đề thì chọn mệnh đề chứa dấu hiệu lỗi theo `quality.negation_markers`, không mặc định lấy mệnh đề đầu vì mệnh đề đầu thường mô tả hành vi đúng; việc chọn được ghi bằng `selected_defect_clause`.
- Preview phải cho biết Summary lấy từ đâu (`summary_proposal.source`), trạng thái triệu chứng (`symptom_state`, `symptom_issue`) và đã áp dụng phép biến đổi nào; tester review Summary trước khi tạo Jira.
- Engine phải trả `actual_expected_check` gồm `state`, `reason`, `similarity` và `containment`; không yêu cầu agent tự so sánh lại bằng prompt.
- Được thêm trigger/đối tượng từ steps khi đã xuất hiện rõ trong nguồn.
- Không thêm root cause, tác động, phạm vi hoặc tần suất nếu chưa có bằng chứng.
- Đặt Actual trước Expected.
- Dùng tiếng Anh cho mọi section heading và nhãn metadata do template sinh ra; giữ nguyên ngôn ngữ và câu chữ của dữ liệu tester nhập.
- Description Sheet/file chỉ render `Preconditions`, `Steps to reproduce`, `Actual result`, `Expected result`, `Test data`, `Evidence`; bỏ section tùy chọn khi trống.
- Nếu không có testcase, ghi `No linked test case`; không hỏi lại chỉ để điền ID.
- Evidence thiếu là cảnh báo không chặn; không render section hoặc placeholder vào Description.
- Nhiều Evidence được giữ thành danh sách có thứ tự và loại trùng theo URL.
- Nội dung log/JSON/query/command/stack trace paste trực tiếp được parse vào `Diagnostic data`, không giả làm Evidence URL; với Sheet/file dữ liệu này không render vào Description gọn.
- Diagnostic data được che secret trước khi dựng preview/payload. Việc đã che được báo bằng `sensitive_diagnostic_redacted` nhưng không chặn tạo vì payload không còn secret.
- Diagnostic data vượt `max_items`, `max_item_chars` hoặc `max_total_chars` bị cắt theo policy và có cảnh báo `diagnostic_data_truncated`; compact preview chỉ hiển thị excerpt theo `preview_max_chars` để giới hạn token.
- Branch, Domain và Target URL được giữ trong target metadata; với Sheet/file không render `Affected targets` vào Description và không dùng các giá trị này để tự nhân candidate.
- Riêng nguồn chat, dùng `Testname` sau khi loại metadata prefix hợp lệ làm Summary. Description tối thiểu chỉ gồm `Steps to reproduce`, `Actual result`, `Expected result`; không thêm placeholder `Evidence` hoặc `Source information` khi tester không nhập.

## 5. Chống trùng

- Có `BUG ID`, `Jira Key`, Jira URL hoặc issue tương đương thì `SKIP_EXISTING`.
- Jira search trả kết quả tương đồng chỉ tạo cảnh báo `possible_duplicate` và chuyển thành `NEEDS_CLARIFICATION`; không tự kết luận duplicate.
- Chỉ sau xác nhận rõ vẫn tạo mới mới đổi `duplicate_decision=create_new_confirmed`.
- Trong cùng input, phát hiện trùng test-case ID. Fingerprint module + summary + actual chỉ dùng khi không có test-case ID.
- `duplicate_fingerprint` phải được Python chuẩn hóa và hash ổn định; agent không tự ghép fingerprint trong prompt.
- Trước khi tạo thật, tìm Jira theo project, summary, module và test-case ID nếu có.
- Chỉ đề xuất issue có khả năng trùng; không tự gộp.
- Không retry toàn batch sau thành công một phần.

## 6. Priority, label và assignee

- Map priority đúng giá trị nguồn sang tên Jira YouNet; không tự nâng/hạ ngoài bảng alias. `High` luôn thành `Critical(P2)`, không gửi `High` lên Jira.
- Đọc và áp dụng [bug-label-rules.md](bug-label-rules.md) trước khi dựng payload.
- Chỉ đưa label thuộc allowlist của tài liệu label vào payload; label ngoài allowlist phải bị loại và tạo cảnh báo chặn `invalid_jira_label`.
- Không tự thêm label truy vết `generated-by-qc`, `linked-testcase`, `no-testcase` hoặc label tùy ý khác.
- Bắt buộc có tối thiểu một `sys-*` với nguồn Sheet/file; riêng nguồn chat, thiếu System chỉ là cảnh báo không chặn.
- Gắn đúng một `test-*` khi xác định được hoạt động test. Không gắn nhiều test type để “cover cho chắc”.
- Không suy đoán `rc-*`. Root Cause chưa xác định được phép để trống lúc tạo nhưng phải có cảnh báo `root_cause_pending` và cập nhật trước khi đóng.
- Chỉ gắn `flow-*` khi có bằng chứng rõ; không dùng Flow thay cho System.
- Mỗi label trong preview phải kèm provenance: `explicit_argument`, `source_field`, `prefix`, `keyword`, `derived` hoặc `default`. Label suy từ keyword phải nêu field và marker hỗ trợ.
- Map stage sang `Found In Environment`; nếu nguồn không có stage thì dùng `Testing`.
- `found-in-qc` là label mặc định khi nguồn không cung cấp label; đây không thay thế custom field `Found In Environment`.
- Nếu connector không hỗ trợ labels, dùng REST script hoặc báo rõ; không giả vờ đã set.
- `ASSIGNED TO` chỉ là tester/owner nguồn, không phải Jira assignee nếu chưa có account ID.

## 7. Dữ liệu nhạy cảm

- Không đưa password, API token, cookie, access token, private key hoặc session ID vào Jira.
- Python phải che các giá trị nhạy cảm trong Diagnostic data trước khi lưu vào draft, compact preview hoặc Jira payload; không giữ raw secret trong output trung gian.
- Che email, số điện thoại, user ID và dữ liệu khách hàng không cần thiết.
- Không tự upload attachment.

## 8. Preview và xác nhận

- “Log thử”, “preview”, “xem thử”, “draft”, “đừng đẩy Jira” không bao giờ là quyền tạo issue.
- Thiếu related task thì không tạo preview; yêu cầu tester gửi issue key hoặc URL của task.
- Preview phải hiển thị related task, link type `Relation`, project lấy từ task, selection mode/reason, issue type, số `READY_FOR_REVIEW`, `CREATE_READY`, `NEEDS_CLARIFICATION`, `INVALID`, `SKIP_EXISTING`, source row, test-case ID, Summary đề xuất, nguồn/phép chuẩn hóa Summary, priority source, `Found In Environment` và labels theo nhóm.
- Xác nhận hợp lệ phải nêu số lượng, project và related task.
- Nếu nguồn thay đổi, preview lại và xin xác nhận mới.
- Tối đa 10 issue mỗi batch.

## 9. Tạo issue và lỗi một phần

- Có auth/connector không đồng nghĩa được phép tạo.
- Trước issue đầu tiên, đọc related task để xác minh task tồn tại/đọc được và project thực tế khớp project của bug.
- Sau mỗi bug được tạo, tạo issue link `Relation` với task bắt buộc.
- Nếu bề mặt Jira không hỗ trợ tạo issue link, không tạo bug bằng bề mặt đó; chuyển sang REST script hoặc dừng và báo giới hạn.
- Chỉ tạo candidate `CREATE_READY`. Duplicate search và pipeline create + Relation chạy song song theo `max_parallel_jira_requests`; kết quả giữ thứ tự input. Candidate `NEEDS_CLARIFICATION` bị bỏ qua mặc định và liệt kê trong `creation_skipped`.
- Ghi nhận riêng created, linked, create_failed, link_failed và skipped; không tự retry.
- Nếu bug đã tạo nhưng link thất bại, báo thành công một phần cùng bug key để xử lý link thủ công; tuyệt đối không retry lệnh tạo bug.
- Chỉ retry issue thất bại sau khi kiểm tra chưa có key tương ứng và người dùng đồng ý.

## 10. Ghi ngược Google Sheets

- Cần xác nhận riêng với việc tạo Jira.
- Đọc lại ô Jira key ngay trước khi ghi; có dữ liệu thì dừng.
- Chỉ ghi key/URL từ issue tạo thành công.
- Không tự cập nhật `BUG STATUS`.

## 11. Ví dụ phải chặn

- Với nguồn Sheet/file, `Actual: Hiện tại đang lỗi` → cảnh báo không chặn; vẫn có thể `CREATE_READY` nếu đủ steps/expected và không còn cảnh báo chặn khác.
- Với nguồn chat, `Actual: Hiện tại đang lỗi` → `NEEDS_CLARIFICATION`.
- `STATUS=BUG` nhưng Actual trống → `INVALID`.
- Không có test-case ID, Environment và Priority nhưng đủ summary, steps, expected, actual → có thể `CREATE_READY` với default `Testing`, `Major(P3)`, `found-in-qc` nếu không còn cảnh báo chặn khác.
- Với nguồn chat, `Testname`, `Step`, `Actual Result`, `Expected Result` đầy đủ → `READY_FOR_REVIEW` kể cả khi thiếu Module, Test Type, Evidence và System. Chỉ `CREATE_READY` khi không có cảnh báo chặn.
