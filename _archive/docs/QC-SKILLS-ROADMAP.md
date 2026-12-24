> **Bản lưu ngày 24/12/2026, không còn cập nhật.** Nội dung hiện hành ở `docs/ROADMAP.md`. Link bên dưới theo cấu trúc cũ.

# Kế hoạch mở rộng qc-engineer-skills

> Đây là đề xuất ban đầu ngày 15/12. Xem [tình trạng các skill và hướng phát triển hiện tại](STATUS.md#skills) cùng [thứ tự ưu tiên của pipeline](STATUS.md#next) trước khi chọn việc mới.

**15/12/2026 · Codex · 10 skill đề xuất · Phạm vi bản đầu**

**Làm `review-test-artifacts` trước.** Đội QC đã có công cụ viết test plan, test case, tạo dữ liệu, thực thi và lập bug. Khoảng trống rõ nhất là phát hiện expected lỗi thời, case trùng và thiếu biến thể trước khi cả đội dùng chúng để seed dữ liệu, viết automation hoặc báo bug. Hai lần review trước đã có kết quả để đo chất lượng ngay.

**Ba lần bàn giao đầu tiên** lần lượt là báo cáo review TP/TC, danh sách quyết định BA–Dev và báo cáo khoanh vùng lỗi. Với một ticket mới, thứ tự sử dụng sẽ khác thứ tự xây dựng. Rà yêu cầu trước khi viết TP/TC, review lại sau khi viết, rồi mới tạo data và chạy.

## 1. Thứ tự triển khai

Ưu tiên theo bằng chứng công việc lặp lại, tác động khi làm sai và khả năng kiểm chứng ngay bằng tài liệu hoặc bộ chạy có sẵn. Ước lượng dưới đây dành cho một QC làm tập trung, gồm thử trên mẫu và sửa vòng đầu. Chưa tính thời gian chờ tài khoản, môi trường hoặc quyết định nghiệp vụ.

| Đợt | Thứ tự | Skill | Có thể làm ngay | Điều kiện để mở rộng |
|---|---:|---|---|---|
| 1 · Tuần 1 | 1 | `review-test-artifacts` | Review TP Markdown, TC Sheet/CSV, so với 9513 và 08-F01 | Chốt nguồn expected theo từng phiên bản |
| 1 · Tuần 1 | 2 | `review-requirements` | Rà ticket, BA, Dev và biên bản đã chốt | Thêm quy tắc riêng của sản phẩm khi có ví dụ thật |
| 2 · Tuần 2 | 3 | `triage-root-cause` | Điều tra một lần chạy 9432 bằng evidence cũ hoặc MCP đọc | Cần log có ID liên kết nếu muốn kết luận qua nhiều service |
| 2 · Tuần 2 | 4 | `generate-automation-tests` | Một luồng YAML của crawler v2, kiểm tra offline | Thêm UI khi đã xác định repo và fixture đăng nhập |
| 3 · Tuần 3 | 5 | `review-automation-pr` | Review diff cục bộ, dùng ngay cho patch của bước 4 | Lấy MR tự động cần quyền đọc đúng Git host |
| 3 · Tuần 3 | 6 | `generate-qa-signoff-report` | Lập báo cáo nháp từ một đợt test | Cần quy tắc release và ánh xạ severity để kết luận |
| 4 · Tiếp theo | 7 | `test-api` | Viết ma trận, chạy mock và kiểm tra schema | Cần endpoint testing, tài khoản theo quyền và quy tắc đối soát |
| 4 · Tiếp theo | 8 | `impact-analysis` | Diff cục bộ và đề xuất regression theo flow | Cần đúng base/head của bản release và liên kết TC với code |
| 4 · Tiếp theo | 9 | `triage-flaky-tests` | Đọc log, trace và phân loại một lần đỏ | Cần lịch sử nhiều lần chạy tương đương để kết luận flaky |
| 4 · Sau cùng | 10 | `test-performance-smoke` | Soạn workload và cách đọc số đo | Cần runner, ngưỡng, giới hạn tải và môi trường riêng |

Nếu tuần tới có release, đưa **báo cáo sign-off** lên sau bước 2 khi đã có danh sách case thuộc release và exit criteria. Nếu ưu tiên sprint là giảm thời gian viết automation, làm **bước 4 và 5** liền nhau sau bước 1. Nếu thường xuyên có CI đỏ và đã lưu nhiều lần chạy cùng commit, đưa **bước 9** lên ngay sau bước 3.

## 2. Hạ tầng đã kiểm tra

| Hạng mục | Bằng chứng trên máy ngày 15/12 | Ý nghĩa khi triển khai |
|---|---|---|
| Codex | 16 MCP được khai báo, 15 bật. `computer-use` tắt. 7 skill cá nhân gồm 6 skill QC và `hatch-pet`. | Dùng 6 skill QC làm nền. Việc đọc file, diff và chạy CLI cục bộ không phụ thuộc `computer-use`. |
| Nguồn nghiệp vụ | Đọc được Jira YNMPECA-9513, trang Confluence về ECI ClickHouse và danh sách 4 tab của Sheet 9513. Có FRD và bảng chênh lệch BA–Dev trong `~/product-ai-docs`. | Có thể thử review ngay. 67 TC và 41 ghi chú là số liệu của bản review ngày 08/12. Chụp lại phiên bản trước khi so với Sheet hôm nay. |
| Testing | MySQL và ClickHouse trả về 1 cho `SELECT 1`. MongoDB đọc được danh sách database. Airflow báo scheduler và metadatabase healthy. | Đủ để bắt đầu kiểm tra kết nối và thiết kế truy vấn. Chưa chứng minh quyền đọc từng bảng, log task hoặc khả năng chạy DAG. |
| Staging | Có cấu hình ClickHouse, Redis identity/topicpost/ecishops và Solr master/topic/eci. Chưa thử trực tiếp. | Xác minh môi trường, tenant và khóa của lần chạy. Không nối dữ liệu testing với staging chỉ vì ID giống nhau. Với sự cố production, bản đầu nhận log đã lọc do đội vận hành cung cấp. |
| Crawler | `~/Auto-project/ynmqc-automation-v2-test` dùng YAML v2, TypeScript, Vitest. Validator trả 0 lỗi, 3 cảnh báo, 7 thông tin. Dry-run `sample-identity` liệt kê 5 case, 13 lượt dự kiến, 11 case bỏ qua. | Có thể sinh và review YAML. Tách số case khỏi số lượt, ghi lý do skip. Chưa có kết luận về kết quả chạy thật. |
| UI và API | `~/qc-ui-automation` có Playwright, Vitest, YAML/BDD, 3 suite manifest hợp lệ. Validator backend kiểm tra 12 scenario, 0 lỗi. Có trace và báo cáo local. `~/Ai_studio_automation` dùng Playwright TypeScript, Page Object và fixture. | Chọn đầu ra theo repo. Mẫu `studio-api` là smoke offline. Chưa xác nhận API hoặc UI thật hoạt động. |
| CI và tải | Có Git local, cấu hình GitLab CI, GitHub Actions và báo cáo Allure. Chưa kiểm tra quyền tải artifact CI. Không thấy `k6` hay `locust` trong PATH. | Bắt đầu từ diff và artifact lưu trên máy. Hoãn chạy tải đến khi chọn runner và xác định mức tải phù hợp. |

### Những phần nên dùng lại

- Trong `~/product-ai-docs/.agents/skills/`, tham khảo `ynm-qc-review-docs-v5` cho BA, `ynm-qc-review-techs-v2` cho technical spec và `ynm-qc-review-cross-v2` cho nhiều FRD. Skill mới gom các quyết định, điểm chặn và câu hỏi theo ticket, kể cả khi nguồn chỉ là Jira hoặc Wiki.
- `ynm-qc-review-testcase-v6` đã xử lý bundle Gherkin v6 có file oracle. Với đúng bundle, dùng bộ review đó. Phần mới tập trung TP Markdown, TC 7 cột, OverView và phản hồi cho người viết.
- Với Loader QC Portal trong `~/Auto-project/automation-crawler-pipeline`, đã có `loader-flow-registration`, `qc-test-generator` và `tracking-from-log`. Tái dùng theo đúng repo. Báo cáo số lượt sử dụng Portal không thể thay thế kết quả pass/fail của release.
- Bộ `execute-testcases` cá nhân đã có hướng dẫn riêng cho Mobile Job và Airflow của 9432. Dùng làm ca thử đầu tiên. Mỗi pipeline khác cần mô tả riêng về đầu vào, tín hiệu hoàn thành và nơi đọc kết quả.

## 3. Bản đầu của từng skill

Các tên file dưới đây là đề xuất cho thư mục làm việc của từng ticket, tương thích với mẫu `work/<TICKET>/` trong kế hoạch setup. Có thể dùng file có sẵn ở nơi khác. Báo cáo chính dành cho người đọc, CSV/JSON dùng khi cần đối chiếu hoặc truyền dữ liệu giữa các bước.

### 01 · `review-test-artifacts` — Review trước khi thực thi

**Đầu vào.** Một TP Markdown hoặc bộ TC Markdown, CSV, Sheet kèm tab/range. Để đánh giá coverage cần có AC, phạm vi và quyết định BA còn hiệu lực. Nếu chỉ có TC, vẫn review cấu trúc, tính thực thi và trùng lặp, ghi rõ phần chưa đối chiếu.

**Đầu ra.** `02-review.md` gồm kết luận, các lỗi ưu tiên và ví dụ sửa cho người viết. `02-findings.csv` có mã lỗi, mức độ, mục TP hoặc TC ID và dòng, hiện trạng, nguồn, tác động và đề xuất. `02-coverage.csv` ánh xạ AC/biến thể với assertion cụ thể, phân loại đủ, một phần, thiếu, chưa rõ hoặc ngoài phạm vi có lý do.

**Cách chấm.** Kiểm 7 phần TP, 7 cột TC, ID, module khớp OverView, tiền điều kiện, dữ liệu, expected quan sát được, quyền, negative, boundary và trùng logic. Mỗi tiêu chí ghi đạt, cần sửa, thiếu căn cứ hoặc không áp dụng. Ưu tiên lỗi làm chấm sai PASS/FAIL. Nếu AC chưa chốt, tách câu hỏi BA khỏi lỗi tác giả. Giữ nguyên các cột execution.

**Nghiệm thu.** Dùng bản 9513 ngày 08/12 để bắt expected dựa trên FRD cũ và thiếu tình huống hai người cùng sửa. Dùng 08-F01 để nhận ra 027 có thể gộp vào 008 nếu giữ assertion bổ sung, còn 040 chạy lại dữ liệu và 070 thoát sớm khi DONE kiểm hai rủi ro khác nhau. Không tính coverage bằng 67 TC chia 77 AC.

### 02 · `review-requirements` — Chốt vấn đề trước khi viết test plan

**Đầu vào.** Ticket hoặc tài liệu BA, phạm vi phiên bản. Bổ sung spec Dev, lịch sử quyết định và bằng chứng triển khai nếu có. Ghi ngày hoặc revision của mỗi nguồn.

**Đầu ra.** `00-context.md` tóm tắt phạm vi, AC, quy tắc đã chốt và khác biệt còn tồn tại. `00-need-confirm.csv` có ID, rủi ro, nguồn đối chiếu, câu hỏi cụ thể, người cần trả lời, phần kiểm thử bị chặn và các bước vẫn làm được. Chuyển phần đã chốt cho `write-test-plan`.

**Nghiệm thu.** Với 9513, áp dụng quyết định BA về giới hạn theo vai trò và cập nhật một phần khi lỗi. Không hỏi lại điểm đã có quyết định hợp lệ. Với 9508, nhận ra có thể kiểm routing của voucher và variation trong khi vẫn cần Dev xác nhận nơi lưu output, retry và cách liên kết log để chấm end-to-end.

### 03 · `triage-root-cause` — Khoanh vùng theo một lần chạy

**Đầu vào.** Expected, actual, môi trường, build, khung thời gian và ít nhất một khóa tra cứu như TC ID kèm run ID, PI ID kèm ngày chạy hoặc request ID. Nhận thêm log, ảnh, DAG/task và code đúng phiên bản.

**Đầu ra.** `04-triage.md` ghi dòng thời gian, chặng cuối đúng, chặng đầu lệch, giả thuyết FE/BE/data/infra, bằng chứng ủng hộ và phản bác, độ tin cậy, bước kiểm tra tiếp theo và nhóm phụ trách. Khi đủ căn cứ, tạo phần mô tả có thể đưa vào `generate-jira-bugs`.

**Nghiệm thu.** Thử case 5 của 9432. Tách kết quả theo logic Dev, khả năng xác nhận BA và phạm vi Mobile/Detect/Calculate. Nếu thiếu lịch sử hiệu lực để dựng tình huống BA, kết luận thiếu dữ liệu cho phần đó. Không suy ra toàn luồng đạt chỉ từ trạng thái DAG hoặc một job.

### 04 · `generate-automation-tests` — Chuyển manual TC thành test chạy được

**Đầu vào.** TC đã review có expected rõ, repo/nhánh, flow hoặc suite, ví dụ đang chạy, fixture và cách cleanup. Nhận dữ liệu synthetic từ `test-data-generator`. Tách case chưa có cách quan sát kết quả hoặc chưa đủ điều kiện automation.

**Đầu ra.** Patch đúng cấu trúc repo, dữ liệu độc lập theo run, bảng TC ID → file → test ID → assertion và lệnh kiểm tra kèm kết quả. Ghi riêng trạng thái đã sinh, đã validate, đã chạy và bị chặn.

| Repo đích | Định dạng nên sinh |
|---|---|
| `ynmqc-automation-v2-test` | YAML v2 trong flow hoặc suite, dùng vocabulary, kiểm tra `requires`, fixture và assertion nội dung |
| `qc-ui-automation` | Kịch bản trong `suites/frontend` hoặc `suites/backend`, tái dùng locator, action và contract của suite |
| `Ai_studio_automation` | Playwright TypeScript, Page Object và fixture có sẵn, ưu tiên role/test-id và chờ trạng thái quan sát được |

**Nghiệm thu.** Bắt đầu bằng một case dương và một case biên trên `sample-identity`. Validate và dry-run phải liệt kê đúng case mới. Chạy selftest trong môi trường giả, chủ động đổi một giá trị expected trên bản thử để chứng minh assertion bắt sai, sau đó khôi phục. Mở rộng UI khi đường thử đầu tiên ổn định.

### 05 · `review-automation-pr` — Review thay đổi trước khi merge

**Đầu vào.** Git diff hoặc PR/MR kèm base/head, chuẩn của repo, TC liên quan và kết quả CI nếu có.

**Đầu ra.** `automation-review.md` xếp lỗi theo tác động, mỗi lỗi có file và dòng thay đổi, tình huống gây sai, hướng sửa và phép thử xác minh. Tách lỗi cần chặn merge khỏi gợi ý cải thiện. Kiểm tra locator, sleep, cleanup theo run, dữ liệu dùng chung, assertion, retry và khả năng chuyển logic xuống tầng API.

**Nghiệm thu.** Dùng cảnh báo AT-V186 tại `suites/crawler/api-error.case.yaml` làm mẫu đối chứng. Nếu mục tiêu là kiểm nội dung, giải thích vì sao chỉ đếm số message có thể cho PASS sai. Kiểm tra phiên bản đã thêm assertion. Với PR thật, ghi riêng vấn đề có từ trước, tránh quy nhầm cho tác giả.

### 06 · `generate-qa-signoff-report` — Báo cáo cho PM và người quyết định release

**Đầu vào.** Release/build, môi trường, thời điểm chốt, danh sách TC trong scope, Sheet execution hoặc JSON/JUnit, Jira filter, ánh xạ mức lỗi và exit criteria. Xác định lần chạy hợp lệ cho từng TC, biến thể, nền tảng và môi trường.

**Đầu ra.** `06-signoff.md` dài một trang và `06-metrics.json` có nguồn số liệu. Hiển thị PASS, FAIL, BLOCKED, NOT RUN, trạng thái chưa ánh xạ, lỗi Critical/Major còn mở, AC chưa kiểm, người xử lý và khuyến nghị Go, Go có điều kiện, No-Go hoặc chưa đủ dữ liệu. Gắn từng kết luận với tiêu chí release. Chỉ áp dụng điểm số rủi ro nếu team đã thống nhất thang điểm.

**Nghiệm thu.** Với 10 case gồm 6 pass, 2 fail, 1 blocked và 1 chưa chạy, tỷ lệ đạt trên số có kết luận là 6/8 = 75%, tỷ lệ có kết luận trên phạm vi là 8/10 = 80%. Một rerun thay thế kết quả cũ theo quy tắc đã chọn, không cộng thêm case. Tách số case lỗi khỏi số bug Jira duy nhất. Xác nhận ý nghĩa `BUG`, `OPEN` và ô trống trước khi quy đổi. Không đề xuất Go nếu thiếu căn cứ đánh giá tiêu chí bắt buộc.

### 07 · `test-api` — Thử hành vi API và contract

**Đầu vào.** OpenAPI hoặc route, DTO và rule nghiệp vụ, môi trường, vai trò test, fixture, mã lỗi dự kiến. Khi cần đối soát DB, cung cấp khóa liên kết và thời gian chờ dữ liệu theo thiết kế.

**Đầu ra.** `api-matrix.csv`, test theo runner của repo, kết quả HTTP và sai khác schema theo đường dẫn field. Ghi riêng bằng chứng DB đã lọc, kết quả cleanup và case chưa chạy. Bao phủ happy path, quyền, validation, boundary và idempotency khi hợp đồng có cam kết này.

**Nghiệm thu.** Dùng `studio-api` thử bộ chạy offline, sau đó chọn một endpoint nghiệp vụ testing. Bộ test phải phát hiện phản hồi 200 nhưng sai kiểu field, kiểm tra một vai trò bị từ chối theo spec và nhận biết khi thiếu khóa DB. Phân biệt mock, kết quả API thật và phần lưu dữ liệu đã kiểm.

### 08 · `impact-analysis` — Chọn regression theo thay đổi

**Đầu vào.** Repo và base/head, PR hoặc commit của release, danh sách flow, phụ thuộc, TC và thay đổi cấu hình/schema liên quan. Có thể bắt đầu từ tài liệu khi chưa có diff, đánh dấu phạm vi sơ bộ.

**Đầu ra.** `impact.md` và `regression.csv` nối thay đổi → module/API/queue/bảng → rủi ro → TC. Nhóm bắt buộc chạy, chạy nếu điều kiện xảy ra và có thể bỏ qua kèm lý do. Ghi khoảng trống chưa có TC. Đối chiếu cơ chế chọn flow sẵn có của CI crawler v2.

**Nghiệm thu.** Với 9508, giữ kiểm tra voucher đi luồng mới, variation đi luồng cũ và không trùng/mất tại ranh giới. Chỉ mở rộng sang WS/MS khi có bằng chứng đầu vào dùng chung bị ảnh hưởng. Phân biệt giả thuyết dựa trên test plan với ảnh hưởng đã xác nhận bằng diff.

### 09 · `triage-flaky-tests` — Giải thích CI đỏ

**Đầu vào.** Test ID, commit, môi trường, lịch sử lần chạy và retry, trace, screenshot, log hoặc JUnit/Allure. Đối chiếu runner, dữ liệu và mức song song trước khi so các lần chạy.

**Đầu ra.** `flaky-triage.md` nêu số lần lỗi/tổng lượt tương đương, bằng chứng tại bước lỗi, phân loại sản phẩm, test/locator/race, dữ liệu, hạ tầng hoặc chưa rõ. Đưa lệnh tái hiện, patch đề xuất nếu thuộc test và kết quả chạy lại nếu có. Chuyển nghi vấn lỗi nghiệp vụ sang bước 3.

**Nghiệm thu.** Thử một lỗi lặp lại ổn định và một test lúc đạt lúc lỗi trên cùng phiên bản. Một trace đơn lẻ chỉ đủ nêu giả thuyết. Với crawler, xác minh có bằng chứng loader hoàn thành vòng xử lý trước khi kết luận thiếu message. Tránh sửa bằng cách thêm sleep, tăng retry hoặc bỏ assertion.

### 10 · `test-performance-smoke` — Đo nhanh trước release

**Đầu vào.** API hoặc truy vấn đích, dữ liệu đại diện, môi trường, mô hình tải, giới hạn đồng thời, thời gian warm-up và đo, điều kiện dừng, baseline hoặc ngưỡng đã chốt. Với truy vấn DB cần xác định runner có driver tương ứng.

**Đầu ra.** Script k6 hoặc Locust, cấu hình tải, số mẫu, p95/p99, throughput, error rate, chênh lệch với baseline, tiêu chí đạt và giới hạn phép đo. Ghi riêng kết quả warm-up, lỗi và lần phải dừng sớm.

**Nghiệm thu.** Bắt đầu với một endpoint đọc trong môi trường dành cho thử tải. Chứng minh runner dừng khi vượt điều kiện quy định. Nếu số mẫu thấp, ghi p99 chỉ để tham khảo. Nếu thiếu ngưỡng, dùng kết quả làm baseline và để ngỏ kết luận đạt.

## 4. Kế hoạch 5 ngày đầu

| Ngày | Việc thực hiện | Điều kiện bàn giao |
|---|---|---|
| 1 | Chọn mẫu 9513 và 08-F01, lưu phiên bản tài liệu và TC riêng khỏi đáp án review trước. Tạo mẫu sạch và mẫu thiếu AC. | Có danh sách kỳ vọng do QC xác nhận và vị trí nguồn cho từng lỗi mẫu. |
| 2 | Xây `review-test-artifacts` cho Markdown/CSV, sau đó thêm đọc tab Sheet và OverView. Dùng script cho ID, header, module và đếm. | Mỗi lỗi có vị trí, tác động và đề xuất sửa cụ thể. Không thay đổi nội dung nguồn. |
| 3 | Review độc lập hai bộ, sau đó so với ghi chú cũ. Kiểm tra lại các cảnh báo sai và biến thể mất khi gộp. | Bắt đủ lỗi nghiêm trọng đã chọn, không gộp nhầm 040/070. Báo riêng phát hiện mới cần xác minh. |
| 4 | Xây `review-requirements` dựa trên các câu hỏi còn lại của 9508 và quyết định đã chốt của 9513. | Mỗi câu hỏi có chủ thể trả lời, quyết định cần chốt và phần bị ảnh hưởng. |
| 5 | Dùng thử trên một ticket mới. So thời gian review và số sửa đổi với một lượt review tay tương tự. | QC duyệt từng phát hiện quan trọng, ghi lỗi bị bỏ sót và quyết định có dùng thường xuyên hay cần sửa. |

**Ví dụ một dòng review mong đợi**

| Vị trí | Phát hiện | Hệ quả | Gợi ý cho người viết |
|---|---|---|---|
| 08-F01 · 040 và 070 | 070 kiểm job đã DONE thoát sớm. 040 cần thực sự xử lý lại cùng dữ liệu. | Nếu chỉ chạy 070, lỗi cộng dồn khi xử lý lại vẫn lọt. | Giữ hai case. 040 so dữ liệu trước và sau lần xử lý thứ hai. 070 chứng minh job dừng trước thao tác ghi. |

**Cách đo sau hai tuần.** Ghi thời gian review mỗi bộ, số phát hiện được QC chấp nhận trên số đã xem, số lỗi quan trọng bỏ sót khi đối chiếu độc lập, và số case phải sửa expected sau khi đã tạo data. Dùng tuần đầu làm mốc. Chỉ đặt mục tiêu tiết kiệm thời gian sau khi có số đo cùng loại công việc.

## 5. Nguồn nội bộ để tái kiểm tra

- `~/YNM-testing/Ai_Agents/test_cases/` có `Review_HuongDanTest_YNMPECA-9513_Dynamic_Field.md` và `Review_78_Cases_Trung_Lap_Logic_2026-11-09.md`. Nếu thiếu bản TC gốc trước chỉnh sửa, dựng mẫu nhỏ có đáp án rõ và ghi là dữ liệu mô phỏng.
- `~/YNM-testing/Ai_Agents/test_plans/TestPlan_YNMPECA-9508_Shopee_PI_Voucher_Seller_API.md`, mục 3.5 và 5. `~/product-ai-docs/EcomHeat/specs/07-dynamic-field/technical-specs/_code-vs-business-gaps.md`, phần hành vi đã chốt.
- `qc-engineer-skills/skills/` có chuẩn trong `write-test-plan/references/`, `write-test-cases/references/` và tài liệu `execute-testcases/references/9432.md`. Tham khảo `QC-AGENT-SETUP-PLAN.md` cho quy ước bàn giao.
- `~/Auto-project/ynmqc-automation-v2-test/README.md`, `~/qc-ui-automation/AGENTS.md`, `~/Ai_studio_automation/pages/` và `~/Auto-project/automation-crawler-pipeline/skills/` mô tả các cách triển khai khác nhau.

Đây là kế hoạch phát triển. Các tên file đầu ra và thời lượng là đề xuất. Phạm vi kiểm chứng hiện tại gồm đọc nguồn, kiểm tra kết nối nêu trên, validate và dry-run offline. Chưa thực thi test nghiệp vụ, tải hoặc phát hành báo cáo.
