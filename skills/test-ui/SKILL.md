---
name: test-ui
description: Chạy test cases UI trên website, đối chiếu expected result, ghi kết quả kèm bằng chứng và cập nhật Google Sheet khi được xác nhận; dùng khi cần thực thi UI test có sẵn, không dùng để viết testcase, test API hay performance.
---

# Test UI từ test cases

## Mục tiêu

Chạy đầy đủ mọi UI case áp dụng được, xác nhận đúng từng expected result và báo cáo ngắn gọn. Không tự mở rộng sang API, DB, load test hay exploratory test ngoài phạm vi.

## Đầu vào

- Bắt buộc: URL website, tài khoản và mật khẩu test.
- Nguồn testcase được chọn theo thứ tự: link/file người dùng chỉ định; nguồn testcase gần nhất trong hội thoại; file khớp chính xác task/module trong `/Users/tranthanhlam/YNM-testing/Ai_Agents/test_cases`.
- Nếu không xác định được duy nhất một nguồn testcase, chỉ hỏi một câu ngắn xin link/file testcase.
- Không nhắc lại, ghi vào file/Sheet, chụp màn hình hoặc đưa credential vào báo cáo.

## Ranh giới công cụ

- Chỉ thao tác website cần test bằng công cụ tự động hóa trình duyệt đã cấu hình của agent hiện tại (Codex dùng browser/CUA, Antigravity dùng browser subagent, Claude Code dùng Playwright MCP hoặc Claude in Chrome nếu có). Không dùng web search. Nếu thiếu công cụ, ghi BLOCKED cho phần UI.
- Chỉ đọc/ghi Google Sheets, Drive, Jira và Wiki bằng MCP đã cấu hình. Không mở các hệ thống này bằng trình duyệt để thay thế MCP.
- Chỉ dùng credential cho đúng domain người dùng cung cấp. Khi chuyển sang domain đăng nhập ngoài dự kiến, gặp MFA, CAPTCHA hoặc SSO cần người dùng duyệt, dừng và xin handoff.

## Quy trình tối ưu

1. Đọc tối thiểu header và các dòng testcase thuộc phạm vi; không tải hay diễn giải lại toàn bộ workbook.
2. Mặc định chạy toàn bộ case UI trong phạm vi; trạng thái cũ không được dùng làm bằng chứng cho lần chạy mới. Chỉ bỏ qua case ghi rõ ngoài phạm vi/disabled hoặc không thể thực thi bằng UI.
   - Case đã tự động hóa và assertion đã được review là kiểm đủ expected: chạy bằng bộ tự động trên đúng build, rồi từ gốc repo chạy `python3 scripts/import-results.py --ticket <TICKET> --run <RUN> --branch 5b --env <testing|staging> --build <BUILD> --cases <FILE_TC> --reviewed --input <allure-results hoặc file .xml>`. Chỉ mở trình duyệt cho case FAIL, REVIEW hoặc chưa tự động hóa.
   - Bộ test chạy nhiều trình duyệt mà file JUnit không ghi trình duyệt thì mỗi trình duyệt một run, thêm `--variant browser=firefox`.
   - Case tự động chưa được review assertion thì vẫn chạy trên trình duyệt, nhập không kèm `--reviewed`. Không lấy PASS của bộ tự động làm kết luận.
3. Nhóm case có cùng màn hình, precondition và dữ liệu; chạy ưu tiên cao trước, thao tác chỉ đọc trước, thao tác thay đổi dữ liệu sau, thao tác rủi ro cuối cùng.
4. Đăng nhập một lần, kiểm tra đúng môi trường và role, rồi tái sử dụng session. Nếu session hết hạn, chỉ đăng nhập lại một lần.
5. Với từng case:
   - Bảo đảm precondition và dùng dữ liệu test riêng, dễ nhận biết.
   - Ưu tiên tìm phần tử theo role, label, text hoặc test-id; chỉ dùng tọa độ khi không có cách ổn định hơn.
   - Thực hiện đúng steps; sau thao tác làm đổi UI, chờ trạng thái/URL/phần tử mong đợi thay vì sleep cố định.
   - Kiểm tra mọi ý trong expected result. Chỉ PASS khi đã trực tiếp quan sát đủ tất cả assertion.
   - Thất bại tạm thời được thử lại một lần sau khi làm mới trạng thái; không lặp vô hạn.
   - Giữ kết quả độc lập giữa các case; cleanup chỉ khi an toàn và thuộc phạm vi được phép.
6. Ghi kết quả vào mẫu chung theo mục dưới. Nếu Sheet có cột execution, lấy trạng thái từ `results.csv` để trình bản xem trước, chờ người dùng xác nhận rồi mới ghi bằng MCP vào đúng dòng; không sửa nội dung testcase hoặc cấu trúc Sheet. Đọc lại đúng các dòng vừa ghi để xác minh.

## Ghi kết quả

Mọi case ghi vào `work/<TICKET>/runs/<RUN>/results.csv` bằng script, chạy từ gốc repo. Không gõ bảng Markdown, `04-results-ui.md` tự sinh.

```sh
python3 scripts/record-results.py --ticket <TICKET> --run <RUN> --branch 5b --env staging --build <BUILD> --cases <FILE_TC> <<'EOF'
{"case_id":"TC_01","status":"PASS","actual":["điều thấy ở ý 1","điều thấy ở ý 2"],"evidence":"runs/<RUN>/evidence/tc-01.yml"}
{"case_id":["TC_02","TC_03"],"role":"Head","status":"BLOCKED","actual":"Chưa có tài khoản role Head"}
EOF
```

- Ghi theo nhóm 5–10 case, lần sau cùng run chỉ cần `--ticket`, `--run`, `--cases`. TC nằm trên Sheet thì lưu một lần `report-input/test-cases.csv` gồm `case_id,priority,expected`, giữ nguyên chỗ xuống dòng và dấu `;`, để dùng cho cả ghi kết quả, retest và báo cáo. Không có file TC thì thêm trường `expected` vào từng dòng.
- PASS phải trả lời đủ từng ý của expected. PASS và FAIL phải dẫn file thật do công cụ xuất ra. Ưu tiên snapshot dạng chữ của vùng đã kiểm, một file dùng được cho nhiều case cùng màn hình. File nằm ngoài ticket được script tự chép vào run.
- Script từ chối thì sửa theo lỗi in ra. Không đổi trạng thái hoặc tạo file cho có để qua bước kiểm.

## Phân loại kết quả

- `PASS`: tất cả expected result đã được quan sát.
- `FAIL`: kết quả thực tế khác expected result; ghi actual ngắn gọn và lưu screenshot lỗi nếu an toàn. Sheet dùng tên khác như `BUG` thì chỉ đổi tên khi ghi lên Sheet.
- `REVIEW`: đã chạy nhưng còn ý trong expected chưa kiểm được hoặc expected chưa rõ.
- `BLOCKED`: không thể chạy vì môi trường, quyền, dữ liệu, MFA/CAPTCHA hoặc precondition.
- `NOT RUN`: case không phải UI, ngoài phạm vi hoặc chưa được thực thi.
- Nếu Sheet dùng dropdown/tên trạng thái khác, map theo cùng ý nghĩa và chỉ dùng giá trị hợp lệ; không sửa data validation.
- Không suy luận trạng thái backend chỉ từ UI. Không biến blocker hay testcase mơ hồ thành FAIL/PASS.

## An toàn và bằng chứng

- Không chụp password, token, cookie, thông tin cá nhân hoặc dữ liệu khách hàng.
- Với thanh toán, gửi nội dung ra ngoài, đổi quyền, xóa hoặc thao tác khó hoàn tác, tuân thủ bước xác nhận bắt buộc trước khi thao tác.
- Không tự tạo Jira bug. Nếu người dùng yêu cầu, chuyển sang skill log bug và xác nhận trước external write.
- Case lỗi: giữ một screenshot đúng thời điểm, URL hiện tại và mô tả Actual ngắn. Case PASS chỉ cần snapshot dạng chữ, không cần ảnh trừ khi testcase yêu cầu.

## Báo cáo tiết kiệm token

Chỉ trả: dòng tổng hợp script in ra; danh sách ID FAIL, BLOCKED, REVIEW cùng một dòng lý do; link Sheet nếu có. Không kể lại các bước đã PASS, không in DOM/log dài và không lặp nội dung testcase.
