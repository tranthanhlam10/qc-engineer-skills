---
name: generate-qa-signoff-report
description: Lập báo cáo QA riêng từ kết quả test đã có (Sheet, CSV hoặc file), đối soát retest, trạng thái và bug; không chạy lại test.
---

# Báo cáo QA độc lập · bước 7

## Nhận nguồn

1. Đọc `work/<TICKET>/HANDOFF.md`, `context/source-index.json` nếu có và yêu cầu hiện tại. Chốt ticket, tập case trong scope, run, môi trường, build, thời điểm nguồn và bộ lọc. Chỉ lấy bản nguồn đã xác minh. Có thể gọi `route-task.py --ticket <TICKET> --step 7 --mode standalone --source <ID> --run <RUN_ID>` để kiểm đầu vào; router chỉ đề xuất, không lập báo cáo.
2. Đọc execution từ Google Sheet qua MCP, CSV hoặc file kết quả. Sheet cần đúng spreadsheet, tab, range và run; xuất hoặc chuẩn hóa **bản sao cục bộ** thành CSV. Không ghi ngược Sheet. Nếu file Markdown không có dữ liệu từng case đủ rõ, ghi thiếu nguồn; không suy ra số lượng từ phần tóm tắt. Với dữ liệu nhạy cảm, chỉ lưu ID, trạng thái và đường dẫn bằng chứng cần thiết.
3. Chuẩn hóa hai file CSV UTF-8: `scope.csv` gồm `case_id,role,variant` (mỗi bộ là một case trong phạm vi); `results.csv` gồm `case_id,role,variant,run_id,status` và tùy chọn `build,executed_at,evidence,source`. Các cột `role` và `variant` để trống nếu thực sự không áp dụng. Cần một dòng scope cho mỗi bộ case/role/variant; không lấy riêng số dòng kết quả làm mẫu số. Nếu không xác định được scope, có thể bỏ `--scope`, báo cáo sẽ ghi mẫu số `N/A` và nêu coverage gap. Nếu nhiều run, chọn đúng `--run`. Kết quả retest cùng run và cùng case phải có `executed_at` ISO 8601 để chọn dòng mới nhất; nếu không phân giải được, dừng và yêu cầu xác minh. Không gộp kết quả của hai run. Trường `build` không khớp với `--build` làm dừng báo cáo; trường thiếu phải ghi chưa xác minh.
4. `PASS`, `FAIL`, `BLOCKED`, `NOT RUN` là các trạng thái chuẩn. Trạng thái khác vào nhóm chưa kết luận. Chỉ dùng `--bug-means-fail` khi nguồn đã xác nhận `BUG` là kết quả FAIL. Lưu mapping và phiên bản nguồn trong báo cáo. Nếu có Jira/JQL, đọc bug qua MCP và lập `bugs.csv` gồm `issue,severity,is_open` (`true`, `false`, hoặc rỗng). Không có quyền đọc hoặc không đối soát được bộ lọc Jira thì ghi số bug mở chưa xác minh, không ghi 0.

## Lập và review báo cáo

Chạy từ gốc repo:

```bash
python3 skills/generate-qa-signoff-report/scripts/build_report.py \
  --ticket <TICKET> --scope work/<TICKET>/report-input/scope.csv \
  --results work/<TICKET>/report-input/results.csv --run <RUN_ID> \
  --environment testing --build <BUILD> \
  --output work/<TICKET>/04-results.md
```

Thêm `--bugs <PATH>` khi đã đối soát Jira; chỉ thêm `--bug-means-fail` khi mapping nguồn đã xác nhận. Script từ chối ghi đè file có sẵn; chọn tên phiên bản kế tiếp, ví dụ `04-results-v2.md`. Xem `--help` cho các tùy chọn. Script chỉ đọc CSV và ghi Markdown cục bộ.

Kiểm tra bằng tay số case trong scope và các dòng trùng/retest. Pass rate = `PASS / (PASS + FAIL)`; execution rate = `(PASS + FAIL) / tổng case trong scope`. BLOCKED, NOT RUN, chưa kết luận và case thiếu kết quả giữ riêng; mẫu số 0 hoặc chưa biết là `N/A`. Không tính BUG thành FAIL nếu thiếu mapping. Đối chiếu bug mở theo severity, coverage gap, case lỗi, bằng chứng và release criteria. Chỉ đưa đề xuất Go/No-Go khi đủ tiêu chí và bằng chứng; còn thiếu thì kết luận **Chưa đủ căn cứ** và chỉ rõ phần thiếu. Bản sinh tự động mặc định là bản nháp chưa đủ căn cứ để sign-off.

Lưu báo cáo vào `work/<TICKET>/04-results.md` hoặc phiên bản kế tiếp. Cập nhật hàng bước 7, kết luận và nhật ký `HANDOFF.md`: nguồn, run/build, file đầu ra, giới hạn, việc tiếp theo. Giữ link phiên bản cũ. Ghi usage theo `rules/usage.md`. Trong luồng report-only, không chạy test, tạo bug, cập nhật Sheet/Jira hay gửi báo cáo ra ngoài.
