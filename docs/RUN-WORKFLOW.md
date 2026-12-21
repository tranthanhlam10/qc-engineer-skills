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

> Dùng qc-pipeline theo Lite cho QA-101. Chỉ verify lỗi UI trên staging build B2 bằng tài khoản role User. Expected nằm ở [nguồn], case là [ID]. Kiểm lỗi gốc và một tình huống liên quan. Lưu actual, evidence và việc tiếp theo trong `work/QA-101/HANDOFF.md`. Dừng sau bước 5b.

Nếu cần xem điều kiện và agent đề xuất:

```bash
python3 scripts/route-task.py --ticket QA-101 --mode resume --environment staging --build B2 --build-ready --browser antigravity --input cases=TC-01 --input expected=AC-01 --input test_data=existing
```

Các giá trị `--build-ready`, `--browser` và `--input` phải phản ánh điều đã kiểm tra trong phiên. Kết quả `BLOCKED` cho biết nguồn hoặc quyền còn thiếu. `NEEDS_VERIFICATION` nghĩa là model cụ thể chưa được xác minh, chưa phải kết quả test. Với backend, dùng nhánh 5a, testing hoặc staging, runbook đúng flow và MCP đã xác minh. Lite ghi một lượt ngắn trong HANDOFF, không cần tạo test plan và bộ TC đầy đủ.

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

## 5. Kiểm tra bộ workflow trên máy

```bash
bash scripts/sync.sh --check
python3 -m unittest discover -s tests
python3 scripts/today.py
```

Nếu chưa thấy skill mới trong phiên agent đang mở, mở phiên mới sau khi `sync.sh --check` đạt. Chỉ số test xác nhận logic local của script. Quyền MCP, browser, build và dữ liệu sản phẩm cần xác minh trong phiên thực tế.
