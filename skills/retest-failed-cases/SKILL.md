---
name: retest-failed-cases
description: Retest FAIL hoặc BLOCKED của run cũ trên build mới, lọc case và so sánh kết quả backend hoặc UI.
---

Đọc AGENTS.md, HANDOFF và source-index của ticket. Chốt run gốc, build đích, testing/staging, nhánh và bộ lọc. Mỗi nhánh một run mới riêng. Giữ nguyên run gốc.

## 1. Chốt danh sách

Run gốc đã có `runs/<RUN>/results.csv` thì dùng thẳng, không gõ lại case. Từ `work/<TICKET>` chạy

```bash
python3 ../../skills/retest-failed-cases/scripts/retest.py plan --base R1-ui --run R2-ui --branch 5b --build B2
```

Script lấy kết quả mới nhất của từng ID/role/variant, mặc định lọc FAIL và BLOCKED. Thêm `--status REVIEW` để chạy lại cả case chưa kết luận. Có thể lặp --case-id, --status, --priority, --role, --variant theo giá trị chính xác. In `[]` thì dừng. Báo trùng chưa phân giải thì đối soát trước.

Run gốc chỉ có trên Sheet hoặc file cũ thì chuẩn hóa thành mảng JSON rồi truyền file ngay sau `plan`, ví dụ

```json
[{"case_id":"A","role":"admin","variant":"v1","priority":"High","branch":"5b","run_id":"R1","build":"B1","status":"FAIL","expected":"Hiện giá"}]
```

## 2. Chạy lại

Đọc runs/R2-ui/plan.json. Với BLOCKED xác minh điều kiện mở chặn, còn vướng thì giữ BLOCKED và ghi lý do. So expected hiện hành với bản gốc, nếu chưa chốt ghi Need Confirm. Kiểm điều kiện từ gốc repo bằng `route-task.py --mode retest --step 5b --run R1-ui --build B2`, router tự đọc `runs/R1-ui/results.csv`.

Chỉ chạy case trong plan theo execute-testcases cho 5a hoặc test-ui cho 5b. Backend cần runbook và MCP đúng flow, UI cần URL, browser và phiên đúng role. Trình preview và chờ xác nhận trước thao tác ghi ngoài.

Ghi kết quả bằng `scripts/record-results.py` theo mục Ghi kết quả của hai skill trên, hoặc `scripts/import-results.py` nếu chạy bằng bộ test tự động, với `--run R2-ui`. Thêm `--cases <FILE_TC>` bản hiện hành để phát hiện expected đã đổi, thiếu expected ở một trong hai run thì chỉ xếp vào cần đối soát. Script báo biến thể khác run gốc thì chạy lại đúng biến thể đó. Run gốc không ghi biến thể thì chỉ thêm `--variant ""` khi đã xác nhận là cùng biến thể. Bằng chứng phải nằm trong lượt mới, script từ chối file của run cũ và case ngoài plan.

## 3. So sánh và dừng

```bash
python3 ../../skills/retest-failed-cases/scripts/retest.py compare --run R2-ui
```

Script in số case hết lỗi, còn lỗi, bị chặn, chưa chạy và cần đối soát. Chỉ nhóm hết lỗi được kết luận đã sửa, và chỉ cho các case đó trên build mới. Không tự đóng Jira. Chép dòng cho HANDOFF do script in ra, cập nhật usage và dừng.
