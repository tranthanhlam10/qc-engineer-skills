---
name: generate-qa-signoff-report
description: Lập báo cáo QA riêng từ kết quả test đã có (Sheet, CSV hoặc file), đối soát retest, trạng thái và bug; không chạy lại test.
---

# Báo cáo QA độc lập · bước 7

## Nhận nguồn

1. Đọc `work/<TICKET>/HANDOFF.md`, `context/source-index.json` nếu có và yêu cầu hiện tại. Chốt ticket, tập case trong scope, run, môi trường, build, thời điểm nguồn và bộ lọc. Chỉ lấy bản nguồn đã xác minh. Có thể gọi `route-task.py --ticket <TICKET> --step 7 --mode standalone --source <ID> --run <RUN_ID>` để kiểm đầu vào; router chỉ đề xuất, không lập báo cáo.
2. Run đã ghi bằng `record-results.py` hoặc `import-results.py` có sẵn `work/<TICKET>/runs/<RUN>/results.csv`. Dùng thẳng, không đọc file thô và không gõ lại. Nguồn chỉ có trên Google Sheet thì đọc qua MCP đúng spreadsheet, tab, range và run, lưu **bản sao cục bộ** thành CSV gồm `case_id,role,variant,run_id,status` và tùy chọn `branch,environment,build,executed_at,expected,actual,evidence`, rồi truyền bằng `--results`. Không ghi ngược Sheet. File Markdown không có dữ liệu từng case đủ rõ thì ghi thiếu nguồn, không suy ra số lượng từ phần tóm tắt.
3. Chọn phạm vi bằng `--scope`. Dùng thẳng file TC `.md` hoặc `.csv` đang hiện hành, TC nằm trên Sheet thì dùng `report-input/test-cases.csv` đã lưu ở bước 5. Khi case cần đạt cả backend và UI, dùng `scope.csv` gồm `case_id,role,variant,branch` với branch là `5a 5b`. Không lấy số dòng kết quả làm mẫu số. Không xác định được scope thì bỏ `--scope`, báo cáo ghi mẫu số `N/A`.
4. Nếu có Jira/JQL, đọc bug qua MCP và lập `bugs.csv` gồm `issue,severity,is_open` (`true`, `false`, hoặc rỗng). Không đọc được hoặc không đối soát được thì ghi số bug mở chưa xác minh, không ghi 0. Chỉ dùng `--bug-means-fail` khi nguồn ngoài đã xác nhận `BUG` là FAIL.

## Lập và review báo cáo

Chạy từ gốc repo. Lặp `--run` để gộp backend, UI và retest:

```bash
python3 skills/generate-qa-signoff-report/scripts/build_report.py --ticket <TICKET> \
  --run R1-api --run R1-ui --run R2-ui --build B2 --scope work/<TICKET>/02-test-cases.md
```

Script ghi `04-results.md` hoặc bản `-v2`, `-v3` kế tiếp, kèm file `.csv` cùng tên để truy từng kết luận về run, build, expected và bằng chứng. Cách tính:

- PASS không có bằng chứng mở được, hoặc expected đã đổi sau khi chạy, thì vào nhóm chưa kết luận. FAIL thiếu bằng chứng vẫn là FAIL và được nêu riêng.
- Case có cả 5a và 5b chỉ PASS khi cả hai PASS trên mọi biến thể đã chạy. Scope để trống biến thể được hiểu là mọi biến thể đã chạy.
- Kết quả ở build hoặc môi trường khác đích, hay không ghi build, môi trường, không tính là đạt. Nguồn từ Sheet thì chỉ điền hai cột này khi đã xác minh. Một nhánh có nhiều môi trường thì chọn bằng `--environment`. Retest 5/5 chỉ kết luận cho 5 case đó. Chỉ thêm `--reuse "B1=lý do"` khi **người dùng** đã đánh giá phạm vi thay đổi và đồng ý dùng lại kết quả của B1.
- Trùng dòng mà không biết dòng nào mới hơn thì script dừng, cần xác minh nguồn.

Đọc phần Case cần theo dõi và các cảnh báo. Mở bằng chứng của mọi case FAIL và ít nhất ba case PASS ưu tiên cao, đối chiếu actual với expected trong file `.csv`. Đối chiếu bug mở, coverage gap và release criteria. Chỉ đề xuất Go/No-Go khi đủ tiêu chí và bằng chứng; còn thiếu thì kết luận **Chưa đủ căn cứ** và chỉ rõ phần thiếu. Bản sinh tự động là bản nháp chưa đủ căn cứ để sign-off.

Lưu báo cáo vào `work/<TICKET>/04-results.md` hoặc phiên bản kế tiếp. Cập nhật hàng bước 7, kết luận và nhật ký `HANDOFF.md`: nguồn, run/build, file đầu ra, giới hạn, việc tiếp theo. Giữ link phiên bản cũ. Ghi usage theo `rules/usage.md`. Trong luồng report-only, không chạy test, tạo bug, cập nhật Sheet/Jira hay gửi báo cáo ra ngoài.
