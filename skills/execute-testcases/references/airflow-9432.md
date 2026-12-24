# Full flow Airflow — YNMPECA-9432

## Kết nối và trạng thái đã xác minh

- MCP `airflow_testing`, host `http://airflow-testing.ynm.local`, REST API v1, Airflow 2.6.3 (xác minh 17/11/2026; kiểm lại live khi chạy).
- Wrapper: `/Users/tranthanhlam/.codex/mcp-wrappers/airflow_testing.py`. Credentials reload mỗi request từ `/Users/tranthanhlam/.codex/mcp-secrets/airflow-testing.env`. Basic Auth trả 401; session login đã đọc được DAG/tasks/runs. Không in tài khoản, cookie, token hoặc raw connection env vào evidence.
- Tools: `health`, `list_dags`, `get_dag`, `list_runs`, `get_run`, `get_task_log`, `trigger_run`. Discover tên MCP thực tế trong session; nếu chưa load được thì dùng MCP stdio client với đúng registered command. Không dùng browser khi MCP đủ chức năng.
- DAG `automate_calculation_pi` có chuỗi đã quan sát: `InitStartDate → StartProcess → ModelMatching → EndModelMatching → MobilePriceOverride → DetectInvalid → CalculateReport → CheckWeeklyMigration → migrations các sàn → EndProcess`. Full DAG có nhiều bước hơn ba job tính giá; xem lại graph trước trigger.
- Standalone testing path cho WS/MS: sau Mobile, có thể clone `cronjob-eca-detect-invalid-job-testing` rồi `cronjob-eca-ws-ms-calculate-pi-histories-testing` thành Job one-shot để kiểm riêng từng checkpoint. Hai CronJob chưa có dry-run contract xác minh; không gọi khi user chỉ yêu cầu dry-run. Job phải giữ ownerReference về CronJob tương ứng, override date/enable/weekly-monthly bằng fixture, ghi log/tracking riêng; cleanup exact PI, tracking và Solr doc owned.
- Trigger có gate `AIRFLOW_ALLOW_TRIGGER=true`, allowlist `AIRFLOW_ALLOWED_DAGS=automate_calculation_pi`. Nếu cần bật cho execution đã được user yêu cầu, đó là bước cấu hình trong phạm vi đã cho phép; snapshot giá trị trước, khôi phục sau và xin quyền filesystem từ môi trường nếu cần. Không bật khi chỉ kiểm kết nối/review.

## Gate trước khi trigger

1. Đọc fixture/expected và xác định checkpoint cần kiểm: Mobile, Detect, Calculate, PIW/PIM, Solr và các bước sau có thể phát sinh ghi. Đọc DAG/task metadata, source/build hoặc cấu hình runtime được Dev chỉ định để xác minh input thật sự được dùng.
2. Xác minh contract cho `dateRun`, timezone, weekly/monthly periods, Mobile enable/dry-run, PI scope và job tracking của cả Mobile/Detect/Calculate. `logical_date` Airflow không tự động bằng business dateRun; `conf` không tự động override Variables. Không paste `run-config.json` vào Trigger JSON khi chưa thấy DAG đọc các key đó.
3. Kiểm DAG đang active/unpaused, các run đang chạy, image và quyền đọc log; failures lịch sử không tự động chặn test mới nhưng cần biết có gây xung đột hay không. Không unpause/reset/clear run cũ để vượt DONE. Run ID mới không đảm bảo MySQL job ID/dateRun mới; nếu job chung đã DONE phải dùng cơ chế rerun riêng đã xác minh cho từng bước.
4. Chốt scope thực tế của toàn DAG. ID riêng của case và dry-run Mobile chỉ bảo vệ phần Mobile, chưa giới hạn Detect/Calculate/ModelMatching/migrations. Nếu DAG chỉ hỗ trợ chạy toàn tập và có thể sửa dữ liệu ngoài case, cần người dùng chọn cửa sổ test/phạm vi đó hoặc Dev cung cấp scope/harness; không tự suy ra quyền sửa mọi PI từ yêu cầu chạy một case.
5. Snapshot đúng PI/ngày/kỳ trước seed: MySQL PI list/jobs, CH source/latest, bảng report và Solr docs nếu testcase cần. Seed metadata PI và dependency được Dev chỉ rõ; history SQL không đủ để chứng minh Solr document sẽ được tạo. Thiếu đích metadata/schema/lock/hook thì báo phần integration chưa runnable, không tạo bảng/cột giả hoặc quét mọi DB.

## Seed, dry-run và full run

- Seed và xác minh theo gate chung của SKILL.md; không cleanup giữa các bước phụ thuộc.
- Trước full run thật, kiểm Mobile dry-run chỉ đề xuất đúng owned IDs, expected patch khớp và DB không đổi. Có thể chạy Mobile Job riêng làm preflight nếu contract env tương đương với task Airflow được xác minh. Khi full DAG chạy dry-run, chỉ được coi toàn luồng không ghi nếu tất cả task có contract dry-run; cờ Mobile dry-run không tắt ghi Detect/Calculate/migrations.
- Sau gate dry-run, trigger một lần qua `trigger_run` với DAG ID cụ thể, run ID duy nhất `qa9432-tcNNN-real-YYYYMMDDHHMMSS` và conf đã xác minh. Ghi request đã che secret trước khi gọi. Không trigger thật chỉ để thử quyền.
- Timeout khi tạo run: dùng `get_run` với chính run ID đó trước khi quyết định; không tạo run khác để retry mù. Nếu HTTP 400/403 hoặc auth lỗi, lưu lỗi không chứa secret, chẩn đoán contract/quyền; không reset DB hoặc retry bằng browser.
- Theo dõi bằng `get_run` mỗi 30–45 giây, deadline dựa timeout/retry của DAG; báo tiến độ không quá 60 giây im lặng. Ghi task states, try_number, start/end và đọc log tăng dần bằng continuation token. Khi lỗi, thu log task fail cùng upstream liên quan; không chạy tay downstream để biến full flow thành PASS.
- Với failure/timeout testcase, chỉ dùng hook/cơ chế đã được Dev cung cấp và giới hạn testing. Xác minh downstream chưa chạy khi upstream fail theo expected; không coi mọi failed task là lỗi test khi failure chính là điều kiện cần kiểm.

## Verify và kết thúc

1. Kiểm log xác nhận business dateRun, PI scope, image, dryRun thực tế và runtime job IDs; task xanh nhưng thoát vì DONE/không xử lý input không phải bằng chứng test mới.
2. Mobile: so latest sáu giá/sáu `*_old`, source, version, sold/GMV và variant nguyên vẹn. Detect: so sửa `last_total_sold`, delta_sold, GMV, buffFrom/readjustable và lock/abnormal khi case yêu cầu. Calculate: so PIW/PIM sold, GMV, weighted sell, averages, discount, abnormal với oracle độc lập. Solr: đúng doc ID/kỳ/fields, chờ sync hữu hạn. Không dùng oracle tính lại theo actual để đạt PASS.
3. Chỉ kết luận những checkpoint có evidence. BA chưa chốt NC vẫn NEEDS-CONFIRMATION dù toàn DAG success; `verify_ch.py` chỉ cover history, không cover Detect/Calculate/Solr.
4. Lưu `airflow/request.json`, `dag-before.json`, `run.json`, `task-instances.json`, logs theo task/attempt đã che secret, snapshots đầu ra, assertions và `cleanup.json`. `execution-config.json` thêm `execution_mode=airflow_full`, DAG/run ID, dateRun thực tế, status/checkpoint riêng, config thay đổi/khôi phục, thời gian/build/hash và tài nguyên còn lại. Khi ghi kết quả, cột actual nêu bước fail/skip/blocked cùng lý do, không chỉ trạng thái DAG.
5. Khi run còn queued/running/retrying, giữ seed để task không đọc dữ liệu đang bị xóa; tiếp tục theo dõi trong deadline. Hết deadline báo run ID và data còn giữ; không tự cleanup đầu vào của run còn hoạt động.
6. Khi các bước cần thiết đã kết thúc và evidence đủ, cleanup exact QA IDs/markers ở MySQL/CH và report/Solr docs owned đã tạo; snapshot ownership trước delete, không xóa doc dùng chung. Chờ CH mutations mọi replica và verify Distributed=0. Nếu quyền cleanup downstream thiếu, ghi rõ dữ liệu còn lại thay vì báo cleanup PASS. Khôi phục mọi Variables/gate đã đổi, tránh ghi đè thay đổi đồng thời của người khác.

## Ví dụ gọi skill

- `$execute-testcases chạy case 55 của task 9432 full flow Airflow và kiểm Solr`
- `$execute-testcases chạy case 92 của task 9432` → Mobile hai lượt theo expected; không cần chạy DAG để kiểm contract history này.

Hiện MCP chỉ xác minh read-only DAG/tasks/runs thành công; chưa có evidence trigger/full run hoặc contract conf/dateRun/scope của DAG. Phải xác minh các gate trên ở execution đầu tiên; việc thêm reference này không có nghĩa full flow đã được thử thành công.
