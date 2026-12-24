---
name: execute-testcases
description: Thực thi testcase backend theo runbook của ticket và quyền MCP; seed, xác minh, dry run, chạy thật, so expected và cleanup. Không tự cập nhật Jira/Sheet.
---

# Execute Testcases

Viết tiếng Việt ngắn, rõ: case nào, input nào, chạy job nào, actual/expected và kết luận ở bước nào.

## Phạm vi và nguồn

Hỗ trợ YNMPECA-9432: Mobile Price Override riêng và full flow Airflow testing. Đọc [9432.md](references/9432.md) khi chạy task này. Ticket khác dùng `work/<TICKET>/backend-runbook.md` riêng, viết theo [cách khai báo runbook](references/runbook-format.md). Các lệnh, bảng, namespace và quy tắc job bên dưới thuộc 9432. Quy trình chung là đối chiếu expected, phạm vi dữ liệu, quyền, dry run, xác nhận ghi, verify và cleanup theo runbook của ticket.

## Chọn cách chạy

- **Mobile Job:** expected chỉ kiểm history, source, sáu giá/sáu `*_old`, version hoặc rerun Mobile. Dùng quy trình Job từ CronJob bên dưới.
- **Full flow Airflow:** user yêu cầu full flow hoặc expected cần Detect sửa sold/buff, PIW/PIM, giá trung bình, abnormal, Solr, thứ tự/dependency/retry/enable của DAG. Đọc [airflow-9432.md](references/airflow-9432.md), dùng MCP `airflow_testing` và các gate chung về oracle/seed/verify/cleanup. Quy tắc tạo Job thủ công từ CronJob chỉ áp dụng nhánh Mobile riêng; Pod do Airflow tạo giữ owner/controller của Airflow.
- **WS/MS downstream Jobs (9432):** case có `period_values_BA`, `period_values_Dev_documented`, `avg_discount`, PIW/PIM hoặc expected cần Solr phải chạy thêm theo thứ tự `cronjob-eca-detect-invalid-job-testing` rồi `cronjob-eca-ws-ms-calculate-pi-histories-testing` sau Mobile. Clone mỗi CronJob thành Job riêng, giữ ownerReference về đúng CronJob cha; không sửa CronJob gốc. Override theo fixture: Detect dùng `DETECT_INVALID_ENABLE=true` và `DETECT_INVALID_DATE_RUN`; Calculate dùng `CALCULATE_REPORT_ENABLE=true`, `CALCULATE_REPORT_DATE_RUN`, `CALCULATE_REPORT_IS_CALCULATE_WEEKLY` và `CALCULATE_REPORT_IS_CALCULATE_MONTHLY`. Hai CronJob này chưa có dry-run contract đã xác minh; yêu cầu chỉ dry-run thì không gọi downstream, chỉ báo Mobile và downstream NEEDS-CONFIRMATION.
- **Notification/UI:** chạy đến output cần thiết, rồi kiểm sink/harness hoặc UI theo contract riêng. Airflow success chưa chứng minh notification/UI PASS.

Với yêu cầu “chạy case X”, tự chọn theo expected và nói rõ mode. Case thiếu oracle BA vẫn có thể kiểm phần Dev đã xác định, ghi BA NEEDS-CONFIRMATION. Thiếu contract chạy/scope/hook thì hoàn tất các kiểm tra độc lập và nêu đúng phần còn thiếu; không thay full flow bằng Mobile PASS.

Yêu cầu thực thi trên testing cho phép seed và chạy các bước cần thiết trong phạm vi case. Yêu cầu chỉ kiểm seed/log không cho phép seed lại hoặc chạy job. Dùng authorization trong cuộc hội thoại, không hỏi lại cùng một hành động đã được phép.

## Trình tự bắt buộc

1. **Chốt oracle trước khi ghi:** đọc đúng folder TD (owned-ids, SQL, run-config, expected, runbook), rule BA/Dev liên quan. Kiểm data có thể biểu diễn điều kiện business không. Thiếu lịch sử hiệu lực không được coi là seed business ready. Nếu user vẫn muốn kiểm implementation, chạy và báo riêng `Dev PASS/FAIL`, `BA NEEDS-CONFIRMATION`; không sửa expected theo actual.
2. **Precheck và cô lập:** xác minh môi trường, ID, schema và quyền. Snapshot MySQL PI list, các history của đúng ID, cấu hình và job record liên quan. Dùng Job thủ công từ CronJob; đặt tên Job theo quy tắc [9432.md](references/9432.md) để Pod hiện tên CronJob rút gọn + testcase + mode + thời gian, gắn ownerReference tới đúng CronJob cha (UID thực tế lấy từ API), và PI ID riêng của case trong bảng PI list testing chung; không sửa CronJob chung, không đổi active PI khác. Không tạo PI list mới. Trước seed kiểm PI ID của case không trùng; trước chạy thật xác minh dry run chỉ đề xuất ghi các owned IDs của case, tổng wouldInsert khớp mẫu và không có patch ngoài case. Nếu có patch ngoài case thì dừng, không thay đổi PI khác. Job tracking ID cũng phải riêng và kiểm từ log. Không reset/delete job chung để vượt trạng thái DONE.
3. **Seed có kiểm soát:** nếu ID chưa có, chạy SQL từng statement đúng thứ tự MySQL → variant history → PI history. Sau mỗi lần lỗi/timeout, đọc lại rồi quyết định; không retry INSERT mù. Nếu dữ liệu đã đúng thì dùng lại; nếu một phần thì chỉ thêm phần thiếu; nếu sai/trùng/đã override thì dừng dependent steps và xử lý ownership trước khi cleanup/reset. Không dùng upsert che xung đột.
4. **Xác minh seed:** so mọi field input liên quan, ID/ngày/variant, số dòng, giá, sold và version với fixture. Đọc Distributed để xác nhận job nhìn thấy data, không chỉ dựa SQL client báo success. Thiếu PI history thì Mobile không tự tạo ngày đó.
5. **Dry run:** tạo Job với dryRun=true và dateRun đúng fixture. Chờ hoàn tất trong deadline hữu hạn, cập nhật tiến độ tối đa 60 giây/lần. Lưu log đã loại secret và manifest thực thi đã che secret. Xác nhận đúng image, scope PI, job ID riêng, config dryRun, từng patch mẫu, bySource/wouldInsert và trạng thái DONE. Đọc DB xác nhận không đổi. `All jobs are done` mà không xử lý input không phải một lần test mới.
6. **Chạy thật:** chỉ sau dry run đạt oracle kỹ thuật và scope đã xác minh. Lấy cùng template/scope, đổi dryRun=false. Không chạy tiếp nếu lỗi ngoài dự kiến, scope khác hoặc DB bị đổi trong dry run. Với BA–Dev đã ghi nhận từ đầu, tiếp tục phần Dev nếu đó là phạm vi user yêu cầu; không biến thành PASS business.
7. **Verify:** lưu log thật, job stats và latest version theo (product_item_id,crawled_date), so giá/source/sáu *_old/sold/GMV với oracle. So input variant không bị thay đổi. Không dùng count version vật lý để kết luận ghi trùng sau merge; dùng timestamp và giá trị version mới nhất. Rerun chỉ thực hiện nếu testcase yêu cầu.
8. **Bằng chứng và hoàn tất:** lưu vào `runs/<RUN>/evidence/` snapshots trước/sau, log dry/real, manifests đã che secret, exact IDs và query verify/cleanup. Ghi kết luận từng case theo mục Ghi kết quả, không soạn thêm `report.md` hay `results.json`. Báo seed/dry/real/Dev/BA/downstream riêng. Sau khi đã lưu đủ evidence và hoàn tất các bước thuộc phạm vi case, mặc định cleanup đúng data QA của case rồi xác minh cả MySQL và ClickHouse Distributed về 0; giữ data nếu user yêu cầu, case còn bước phụ thuộc cần dữ liệu, hoặc ownership chưa xác minh. Ghi rõ tài nguyên riêng còn lại. Không gửi Jira/Sheet/chat khác nếu chưa được yêu cầu.

## Ghi kết quả

Mọi case ghi vào `work/<TICKET>/runs/<RUN>/results.csv` bằng script, chạy từ gốc repo. Không gõ bảng Markdown, `04-results-backend.md` tự sinh.

```sh
python3 scripts/record-results.py --ticket <TICKET> --run <RUN> --branch 5a --env testing --build <BUILD> --cases <FILE_TC> <<'EOF'
{"case_id":"TC_01","status":"PASS","actual":["điều thấy ở ý 1","điều thấy ở ý 2"],"evidence":"runs/<RUN>/evidence/tc-01.json"}
{"case_id":["TC_02","TC_03"],"status":"BLOCKED","actual":"Thiếu quyền ghi testing"}
EOF
```

- `--cases` nhận file TC `.csv` hoặc `.md` để tự lấy expected. TC nằm trên Sheet thì lưu một lần `report-input/test-cases.csv` gồm `case_id,priority,expected`, giữ nguyên chỗ xuống dòng và dấu `;`. Không có file TC thì thêm trường `expected`. Ghi nhiều case trong một lần gọi.
- PASS phải trả lời đủ từng ý của expected. PASS và FAIL phải dẫn file thô có thật như log, snapshot DB, response. File agent tự viết như báo cáo hay HANDOFF không tính là bằng chứng. File nằm ngoài ticket được script tự chép vào run.
- Đạt phần Dev nhưng BA chưa chốt, hoặc còn ý chưa kiểm, thì ghi `REVIEW`.
- Script từ chối thì sửa theo lỗi in ra. Không đổi trạng thái hoặc tạo file cho có để qua bước kiểm.

## Phân công model theo độ khó

Giữ model chính theo lựa chọn của người dùng. Khi phiên hỗ trợ và cho phép phân công, chọn agent phụ theo khả năng thực tế. Nếu không, thực hiện trực tiếp.

| Công việc | Cách xử lý ưu tiên |
|---|---|
| Count, hash, so field/expected, chờ Job, lọc log theo mẫu rõ ràng | Script/tool có sẵn; không mở thêm agent cho thao tác ngắn này. |
| Trích thông tin từ log đã che secret, tóm tắt nhiều file kết quả, viết bản nháp report từ assertion đã kiểm | Dùng model nhẹ, tăng mức suy luận khi cần đối chiếu nhiều nguồn. |
| Sửa helper theo schema đã chốt, phân tích lỗi kỹ thuật có phạm vi rõ | Dùng model phù hợp với code và kiểm helper offline trước khi dùng. |
| Mâu thuẫn BA–Dev, chốt oracle, schema mới, scope ghi ngoài case, timeout không rõ đã ghi hay chưa, lỗi giá/version khó | Agent chính xử lý với mức suy luận cao nhất phù hợp và kiểm lại bằng chứng. |

- Chỉ tách agent khi có một nhóm việc đủ lớn để bù chi phí giao việc. Case quen có helper đủ dùng thì chat chính gọi script trực tiếp, không bắt buộc dùng nhiều model. Không mở agent chỉ để thực hiện một lệnh tool.
- Khi dùng agent phụ, dùng ngữ cảnh riêng nếu có thể, chỉ gửi mục tiêu, file cần đọc, IDs/phạm vi, oracle liên quan và định dạng trả lời. Không truyền toàn bộ lịch sử chat. Agent trả status, mismatch, đường dẫn evidence và điểm chưa chắc; không lặp toàn bộ log.
- Mặc định tối đa một agent phụ đang chạy cho một case; tái dùng cùng agent cho nhóm việc liên quan. Không nhờ nhiều model kiểm lại cùng một kết quả đã có assertion đầy đủ. Nếu helper đã trả PASS, chỉ rà các gate chưa được helper bao phủ.
- Agent nhẹ chỉ đọc evidence/soạn report, không tự chốt oracle hoặc quyết định seed/reset/chạy thật/cleanup. Chat chính điều phối một luồng ghi duy nhất, kiểm evidence của các gate rồi mới thực hiện bước phụ thuộc. Khi cần suy luận phức tạp ở gate, dùng model mạnh trước khi tiếp tục.
- Escalate khi gặp field thiếu, mismatch chưa giải thích được, scope khác, kết quả mâu thuẫn hoặc agent báo chưa chắc. Gửi phần lệch và evidence liên quan cho model mạnh; không chạy lại toàn bộ test, không đổi expected để đạt PASS.
- Chỉ ghi model và agent thực tế đã dùng. Nếu phải thay đổi cách xử lý, ghi lý do. Giữ một model trong suốt một case. Cần đổi model thì xong case, cập nhật HANDOFF rồi mở phiên mới.
- Khi đổi hoặc dùng thêm model, ghi model đề xuất, model thực tế và lý do vào usage theo `rules/usage.md`. Token/chi phí không có số đo thì để `null`; model nhẹ không đồng nghĩa số token ít hơn. Giảm token bằng context nhỏ, output ngắn và script.

## Chạy gọn, vẫn đủ bằng chứng

- Đọc đúng folder case một lần. Tái dùng contract/schema đã xác minh; kiểm freshness bằng image digest, hash fixture/expected và fingerprint schema. Khi đổi build/schema/rule hoặc gặp field mới thì đọc lại phần liên quan. Trạng thái DB, quyền, CronJob UID và scope luôn kiểm live mỗi execution.
- Dùng helper sẵn thay vì copy script case trước rồi thay ID bằng chuỗi. Giữ ID, dateRun, oracle, tên Job trong cấu hình execution; tạo tên mới bằng [job_name.py](scripts/job_name.py) ở đúng lúc launch từng mode; không dùng lại tên Job/TYPE cũ. Nếu helper chưa hỗ trợ thì xử lý rõ phần thiếu, không ép PASS.
- Batch các lượt đọc độc lập. Ghi snapshot/log đầy đủ đã bỏ secret vào file; tool chỉ trả counts, trạng thái, actual/expected và mismatch. Chỉ đọc chi tiết khi mismatch hoặc thiếu bằng chứng. Không SELECT * hoặc in lại toàn bộ JSON nếu projection đã đủ kiểm contract.
- Chờ Job theo từng lượt tối đa 30–45 giây, deadline hữu hạn; không poll 1–5 giây/lần qua model. Tiến trình chờ có thể theo dõi ở client; model nhận kết quả khi hoàn tất/lỗi hoặc đến lượt cập nhật. Không tạo Job retry khi timeout.
- Case chạy bằng bộ test tự động: từ gốc repo chạy `python3 scripts/import-results.py --ticket <TICKET> --run <RUN> --branch 5a --env testing --build <BUILD> --cases <FILE_TC> --input <allure-results hoặc file .xml>`. Đọc bảng tóm tắt, chỉ mở file thô của case FAIL hoặc REVIEW. REVIEW là chưa kết luận, kiểm xong thì ghi kết quả mới vào cùng run bằng `record-results.py`.
- So snapshot CH bằng helper offline [verify_ch.py](scripts/verify_ch.py). Helper chỉ kiểm CH, không thay gate MySQL, scope, log/job DONE, BA hoặc downstream. Chạy helper không cần đọc source vào context; chỉ đọc khi sửa hoặc không hỗ trợ schema.

```sh
python3 <skill>/scripts/verify_ch.py --phase seed --fixture <TD> --snapshot <seed-after.json> --out <seed-check.json>
python3 <skill>/scripts/verify_ch.py --phase dry --fixture <TD> --snapshot <after-dry.json> --before <seed-after.json> --out <dry-check.json>
python3 <skill>/scripts/verify_ch.py --phase real --fixture <TD> --snapshot <after-real.json> --before <seed-after.json> --out <real-check.json>
```

Snapshot là object có hai key `variant_item_histories_distributed`, `product_item_histories_distributed`, mỗi key chứa mảng rows. Seed phải có đủ field trong input-rows; real thêm delta_sold/gmv và các field expected/preserved. Thiếu field/oracle hoặc key không khớp là lỗi cần xử lý, không bỏ assertion. Không chỉnh expected để khớp actual.

Ghi thời gian bắt đầu/kết thúc mỗi phase và build/hash trong results; nếu runtime có token usage thì ghi số thật, nếu không thì ghi `unavailable`. Không lấy độ dài file hoặc số tool calls làm số token thực tế. Không hứa tỷ lệ tiết kiệm khi chưa đo.

Credential lấy từ secret hiện có, không in/lưu vào artifact. MCP chỉ đọc: dùng client được phép với cùng testing credentials cho thao tác ghi đã được yêu cầu; không sửa cấu hình read-only lâu dài. Mỗi phase tối đa một Job. Cleanup chỉ đúng ID/marker có ownership; chạy sau khi lưu evidence và xong các bước phụ thuộc. Với ClickHouse mutation bất đồng bộ, chờ is_done trên mọi replica rồi kiểm count Distributed=0; không xem lệnh ALTER được nhận là xóa xong. Không xóa job/bảng dùng chung. Trước case kế tiếp, precheck cả ID mới lẫn data QA còn sót của case trước trong cùng PI list/ngày; nếu còn sót có thể ảnh hưởng scope, cleanup trước rồi chạy lại dry run. Báo rõ khi dùng PI list chung vì precheck này không chứng minh toàn bộ PI khác không bị ảnh hưởng.
