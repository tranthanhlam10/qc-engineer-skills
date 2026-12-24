> **Bản lưu ngày 24/12/2026, không còn cập nhật.** Nội dung hiện hành ở `README.md và docs/ARCHITECTURE.md`. Link bên dưới theo cấu trúc cũ.

# Cách chạy QC workflow hằng ngày

Chạy các lệnh trong thư mục `~/Auto-project/qc-engineer-skills`. Thay `QA-101`, build, môi trường và nguồn dữ liệu bằng thông tin của ticket thật. Các lệnh `new-ticket.sh`, `today.py` và `route-task.py` làm việc với file trên máy. Router đưa ra đề xuất và điều kiện còn thiếu. Giao việc cho agent qua chat để thực hiện bước QC.

## 1. Đầu ngày

```bash
cd ~/Auto-project/qc-engineer-skills
python3 scripts/today.py
```

Muốn lấy dữ liệu có cấu trúc, chạy `python3 scripts/today.py --json`. Hoặc chat với Codex hay Antigravity trong repo:

> Dùng qc-pipeline xem hôm nay mình cần làm gì. Tổng hợp việc làm ngay, ticket chờ build hoặc BA/Dev, retest và Need Confirm. Dẫn link HANDOFF của từng ticket.

Bảng đọc `work/<TICKET>/HANDOFF.md` và `00-need-confirm.csv` cục bộ. Sau khi làm việc, cập nhật bảng **Việc trong ngày**, dòng **Việc tiếp theo** và hàng tiến độ liên quan. Một ticket có thể có nhiều dòng cho các nhánh độc lập. Nếu thông tin mới chỉ nằm trên Jira hoặc Sheet, đưa nguồn đó vào workspace trước khi kỳ vọng bảng hiển thị.

## 2. Chọn mức công việc và tạo workspace

| Mức | Chọn khi | Lệnh tạo ticket |
|---|---|---|
| Lite | Verify một bug nhỏ, expected và cách tái hiện đã rõ | `bash scripts/new-ticket.sh QA-101 --profile lite --branch 5b` |
| Standard | Feature thông thường, chiến lược rõ, rủi ro thấp | `bash scripts/new-ticket.sh QA-102 --profile standard` |
| Full | Giá, quyền, migration, nhiều dịch vụ hoặc rủi ro release | `bash scripts/new-ticket.sh QA-103 --profile full` |

Với Lite, chọn `--branch 5a` cho backend hoặc `5b` cho UI. Một ticket đã có thư mục `work/` thì đọc HANDOFF hiện hành. Nếu muốn đổi mức QC, ghi mức mới và lý do vào HANDOFF, giữ lịch sử và bổ sung đầu ra còn thiếu. Có thể dùng `--profile` khi gọi router để xem một mức khác trước khi đổi.

### Lite, verify bug UI

Chat trong Antigravity hoặc Codex:

> Dùng qc-pipeline theo Lite cho QA-101. Chỉ verify lỗi UI trên staging build B2 bằng tài khoản role User. Expected nằm ở [nguồn], case là [ID]. Kiểm lỗi gốc và một tình huống liên quan. Ghi kết quả kèm bằng chứng, cập nhật việc tiếp theo trong `work/QA-101/HANDOFF.md`. Dừng sau bước 5b.

Nếu cần xem điều kiện và agent đề xuất:

```bash
python3 scripts/route-task.py --ticket QA-101 --mode resume --environment staging --build B2 --build-ready --browser antigravity --input cases=TC-01 --input expected=AC-01 --input test_data=existing
```

Các giá trị `--build-ready`, `--browser` và `--input` phải phản ánh điều đã kiểm tra trong phiên. Kết quả `BLOCKED` cho biết nguồn hoặc quyền còn thiếu. `NEEDS_VERIFICATION` nghĩa là model cụ thể chưa được xác minh, chưa phải kết quả test. Với backend, dùng nhánh 5a, testing hoặc staging, runbook đúng flow và MCP đã xác minh. Lite ghi kết quả bằng [lệnh chung](#ket-qua) rồi chép một dòng tổng hợp vào HANDOFF, không cần tạo test plan và bộ TC đầy đủ.

### Standard, feature thông thường

```bash
python3 scripts/route-task.py --ticket QA-102 --mode full
```

Router hiển thị các bước và `skipped_steps` gồm `2` và `3b` khi rủi ro thấp. Chat:

> Dùng qc-pipeline theo Standard cho QA-102. Đọc HANDOFF và requirement hiện hành. Làm bước 1 trước, sau đó viết TC ở bước 3. Test plan riêng và review 3b được ghi không áp dụng vì [lý do cụ thể]. Dừng sau bước 3 và bàn giao nguồn, ID TC, Need Confirm.

Muốn làm riêng bước bị bỏ, chạy `python3 scripts/route-task.py --ticket QA-102 --step 3b` rồi giao đúng bước đó. Khi chỉ cần một bước, dùng `--mode standalone --step <BƯỚC>`; router không tự thực hiện các bước khác.

### Full, thay đổi rủi ro cao

```bash
python3 scripts/route-task.py --ticket QA-103 --mode full
```

Chat:

> Dùng qc-pipeline theo Full cho QA-103. Đọc HANDOFF, Jira và spec được dẫn. Bắt đầu bước 1, nêu Need Confirm và các bước có thể tiếp tục. Dừng sau bước 1, lưu context và cập nhật HANDOFF.

Full có bước 2 lập kế hoạch bằng Claude Code và bước 3b review trong phiên độc lập. Antigravity có thể dùng Gemini hoặc Claude theo điều kiện model. Bước 5a và 5b có thể bàn giao riêng. Chạy tiếp từng bước sau khi đầu ra trước đã được kiểm tra.

## 3. Tiếp tục ticket và chạy riêng một bước

```bash
python3 scripts/route-task.py --ticket QA-103 --mode resume
python3 scripts/route-task.py --ticket QA-103 --mode standalone --step 7 --run RUN-02
```

Với ticket cũ, dùng [import-existing-ticket](../skills/import-existing-ticket/SKILL.md) để ghi nhận các nguồn đã có rồi giao bước cần làm. Ví dụ chat:

> Đọc `work/QA-103/HANDOFF.md`, tiếp tục bước đang dở. Chỉ dùng phiên bản file đang được dẫn ở hàng tiến độ. Ghi kết quả, blocker và việc tiếp theo vào HANDOFF.

> Chỉ lập báo cáo bước 7 cho QA-103 từ [Sheet, tab, run] và [JQL nếu có]. Lưu `04-results.md` hoặc phiên bản kế tiếp. Dừng sau báo cáo.

Báo cáo riêng từ kết quả cũ dùng [generate-qa-signoff-report](../skills/generate-qa-signoff-report/SKILL.md). Retest dùng [retest-failed-cases](../skills/retest-failed-cases/SKILL.md), khai báo run gốc và build mới. Kết quả run cũ được giữ để đối chiếu.

## 4. Bàn giao sau mỗi lượt

Trong HANDOFF, ghi đầu ra hiện hành, run/build, case đã xử lý, bằng chứng, điểm chờ, người phụ trách và hành động đầu tiên của agent nhận việc. Đánh `READY`, `WAIT`, `RETEST`, `CHECK` hoặc `DONE` ở bảng Việc trong ngày. Giữ các dòng thuộc nhánh khác. Ghi metadata sử dụng theo [hướng dẫn usage](../rules/usage.md), để `null` cho số đo chưa có.

Trước thao tác ghi lên Jira, Sheet hoặc DB, xem trước đúng đối tượng và phạm vi rồi làm theo quy tắc trong [AGENTS.md](../AGENTS.md). Sau khi ghi, đọc lại kết quả và dẫn bằng chứng trong HANDOFF.

<a id="token"></a>
## 5. Các lệnh giúp bớt token

Token tốn nhiều nhất ở phiên kéo dài, vì mỗi lượt gọi phải đọc lại cả phiên. Mỗi bước nên là một phiên mới.

| Khi nào | Lệnh | Nhận được |
|---|---|---|
| Mở phiên cho một bước | `python3 scripts/brief.py QA-103 --step 5b \| pbcopy` | Câu mở phiên nằm sẵn trong clipboard. Terminal hiện agent và model nên chọn. |
| Có kết quả test | Xem [mục 6](#ket-qua) | Một file kết quả dùng luôn cho retest và báo cáo |
| Cuối tuần | `python3 scripts/session-usage.py --days 7` | Phiên tốn nhất, model đã dùng và cảnh báo phiên quá dài |

<a id="ket-qua"></a>
## 6. Ghi kết quả, retest và báo cáo

Backend, UI và retest ghi chung một mẫu `work/<TICKET>/runs/<RUN>/results.csv`. Mỗi run là một nhánh trên một build. Agent chạy các lệnh dưới, bạn không phải gõ lại bảng nào.

| Việc | Lệnh |
|---|---|
| Agent tự chạy case, ghi kết quả | `python3 scripts/record-results.py --ticket QA-103 --run R1-ui --branch 5b --env staging --build B1 --cases work/QA-103/02-test-cases.md` |
| Nhập từ bộ test tự động (Allure, JUnit XML) | `python3 scripts/import-results.py --ticket QA-103 --run R1-api --branch 5a --env testing --build B1 --cases work/QA-103/02-test-cases.md --input <nguồn>` |
| Chọn case retest, chạy trong `work/QA-103` | `python3 ../../skills/retest-failed-cases/scripts/retest.py plan --base R1-ui --run R2-ui --branch 5b --build B2` |
| So kết quả retest, chạy trong `work/QA-103` | `python3 ../../skills/retest-failed-cases/scripts/retest.py compare --run R2-ui` |
| Lập báo cáo | `python3 skills/generate-qa-signoff-report/scripts/build_report.py --ticket QA-103 --run R1-api --run R1-ui --run R2-ui --build B2 --scope work/QA-103/02-test-cases.md` |

`record-results.py` nhận mỗi case một dòng JSON, ví dụ:

```bash
python3 scripts/record-results.py --ticket QA-103 --run R1-ui --branch 5b --env staging --build B1 --cases work/QA-103/02-test-cases.md <<'KETQUA'
{"case_id":"TC-01","status":"PASS","actual":"Danh sách hiện 20 dòng; tổng ghi 1.250","evidence":"runs/R1-ui/evidence/TC-01.png"}
{"case_id":"TC-02","status":"FAIL","actual":"Bấm Lưu báo lỗi 500","evidence":"runs/R1-ui/evidence/TC-02.png"}
KETQUA
```

Case không chạy được vẫn cần một dòng `BLOCKED` kèm lý do, nếu không báo cáo tính là thiếu kết quả. Nhiều case cùng lý do thì gửi chung, ví dụ `{"case_id":["TC-04","TC-05"],"status":"BLOCKED","actual":"Chưa có tài khoản Head"}`.

TC nằm trên Google Sheet thì agent lưu một lần thành `work/QA-103/report-input/test-cases.csv` gồm `case_id,priority,expected`, rồi dùng file đó thay cho `02-test-cases.md` ở `--cases` và `--scope`.

Các luật giúp bớt PASS giả:

| Tình huống | Script làm gì |
|---|---|
| PASS hoặc FAIL không có file bằng chứng, file trống, hoặc lấy chính file báo cáo làm bằng chứng | Không ghi, in lý do |
| Expected có ba ý nhưng actual chỉ trả lời một | Không ghi PASS. Bổ sung ý còn thiếu hoặc ghi `REVIEW` |
| Actual chung chung như "OK", "đúng" | Không ghi |
| Bộ test tự động PASS nhưng không có assertion, hoặc ít assertion hơn số ý của expected | Chuyển thành `REVIEW` |
| Backend FAIL, UI PASS cùng một case | Báo cáo tính là FAIL |
| Kết quả trên build cũ | Chưa kết luận, trừ khi bạn đồng ý dùng lại bằng `--reuse "B1=lý do"` |

`REVIEW` nghĩa là chưa đủ căn cứ kết luận. Script đếm số ý theo chỗ xuống dòng hoặc dấu `;` trong expected, nên TC cần tách mỗi điều kiểm tra thành một ý. Script chỉ kiểm file bằng chứng có thật, nội dung ảnh hay log vẫn cần người xem. Bằng chứng nằm ngoài ticket được chép vào `runs/<RUN>/evidence/`, trừ file trên 20 MB, video và trace của bộ test tự động.

Với bộ test tự động, chỉ lỗi khớp luật lỗi sản phẩm giữ `FAIL`. Lỗi môi trường, lỗi test và lỗi chưa rõ chuyển thành `REVIEW`. Sửa luật ở [failure-rules.yaml](../config/failure-rules.yaml).

Báo cáo ghi kèm một file `.csv` cùng tên, mỗi dòng nối kết luận của một case với run, build, expected và bằng chứng.

## 7. Kiểm tra bộ workflow trên máy

```bash
bash scripts/sync.sh --check
python3 -m unittest discover -s tests
python3 scripts/today.py
```

Nếu chưa thấy skill mới trong phiên agent đang mở, mở phiên mới sau khi `sync.sh --check` đạt. Chỉ số test xác nhận logic local của script. Quyền MCP, browser, build và dữ liệu sản phẩm cần xác minh trong phiên thực tế.
