---
name: retest-failed-cases
description: Retest FAIL hoặc BLOCKED của run cũ trên build mới, lọc case và so sánh kết quả backend hoặc UI.
---

Đọc AGENTS.md, HANDOFF và source-index của ticket. Chốt run gốc, build đích, testing/staging, nhánh và bộ lọc. Xác minh revision, chọn kết quả cuối có bằng chứng thời gian cho từng ID/role/variant. Nếu trùng chưa phân giải, dừng để đối soát. Tách nhánh thành run mới riêng. Chuẩn hóa snapshot JSON dạng mảng, ví dụ

```json
[{"case_id":"A","role":"admin","variant":"v1","priority":"High","branch":"5b","run_id":"R1","build":"B1","status":"FAIL","expected":"Hiện giá"}]
```

Từ work/<TICKET> chạy

```bash
python3 ../../skills/retest-failed-cases/scripts/retest.py plan original.json --base R1 --run R2-ui --branch 5b --build B2
```

Có thể lặp --case-id, --status, --priority, --role, --variant theo giá trị chính xác. [] thì dừng. Đọc runs/R2-ui/plan.json. Với BLOCKED xác minh điều kiện mở chặn, còn vướng thì giữ BLOCKED và ghi reason. So expected hiện hành với bản gốc, nếu chưa chốt ghi Need Confirm.

Kiểm tra route-task.py từ gốc với --mode retest --step 5b --run R1 --build B2 và cùng nguồn, ID, trạng thái, quyền phù hợp. Chỉ chạy phần giao đúng plan theo execute-testcases cho 5a hoặc test-ui cho 5b. Backend cần runbook và MCP đúng flow, UI cần URL, browser và phiên đúng role. Trình preview và chờ xác nhận trước thao tác ghi ngoài. Giữ nguyên run gốc.

Lưu bằng chứng trong runs/R2-ui/evidence và results.json trong run mới theo schema trên với build, run_id mới, expected hiện tại, evidence trỏ tới bằng chứng đã kiểm tra. Chạy từ thư mục ticket

```bash
python3 ../../skills/retest-failed-cases/scripts/retest.py compare runs/R2-ui/results.json --run R2-ui
```

Đọc comparison.json, tách BLOCKED, NOT RUN và expected đổi hoặc thiếu khỏi kết luận đã sửa. Cập nhật HANDOFF, usage và dừng.
