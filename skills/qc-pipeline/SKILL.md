---
name: qc-pipeline
description: Điều phối QC qua chat cho ticket mới, tiếp tục HANDOFF, chỉ làm một bước, một khoảng bước hoặc retest. Dùng khi người dùng muốn chạy pipeline QC.
---

Chỉ dùng Claude Code cho test plan và chiến lược ở bước 2. Antigravity có thể dùng model Claude ở mọi bước được giao. Ưu tiên Gemini trên Antigravity cho yêu cầu, TC, review độc lập, UI và báo cáo. Codex phụ trách dữ liệu, backend và bug.

Đọc AGENTS.md ở gốc repo. Xác định ticket, phạm vi và điểm dừng từ yêu cầu mới nhất. Nếu chưa có workspace, dùng scripts/new-ticket.sh với ticket mới hoặc import-existing-ticket cho nguồn có sẵn. Đọc HANDOFF hiện hành và context/source-index.json. Xác minh đúng revision, quyền và mapping. Hỏi phần còn thiếu nếu không suy ra được.

Chạy python3 scripts/route-task.py --ticket QA-1 với mã thật và cờ sau.

| Ý định | Cờ | Điểm dừng |
|---|---|---|
| Pipeline mới đầy đủ | --mode full | 7 hoặc --end-step được giao |
| Làm tiếp việc dở | --mode resume | Bước HANDOFF ghi hoặc tới --end-step yêu cầu |
| Chỉ làm một phần | --mode standalone --step 7 | Bước đã chọn hoặc --end-step |
| Kiểm lại run cũ | --mode retest --step 5b --run R1 --build B2 | So sánh run mới từng nhánh 5a/5b |

Ưu tiên giới hạn cụ thể hơn từ khóa chung. Chỉ report dùng 7, chỉ backend 5a, chỉ UI 5b, chỉ bug 6. Không rõ điểm bắt đầu thì hỏi. Truyền --source, --case-id, --priority, --status, --environment và --input theo dữ liệu đã xác minh. Xem --help cho cờ quyền. Không tự xác nhận build hay MCP.

Trả kế hoạch ngắn gồm chế độ, bước làm và bỏ qua, nguồn, bộ lọc, blocker, agent chính/dự phòng, tier và model đã xác minh. Với SCRIPT_ONLY dùng script, NEED_CONFIRM hỏi quyết định, BLOCKED nêu điều kiện mở, NEEDS_VERIFICATION kiểm model trước khi đề xuất cụ thể. Nếu chỉ hỏi kế hoạch thì dừng.

Khi được giao thực hiện, đọc skill trong config/step-dependencies.yaml từng bước, retest dùng retest-failed-cases. Kiểm lại router sau mỗi đầu ra. Chỉ làm phần đủ điều kiện, không tự gọi CLI agent khác. Trước ghi ngoài trình preview và chờ xác nhận. Cập nhật HANDOFF và usage từng lượt. Dừng đúng phạm vi kể cả khi bước sau đủ dữ liệu. Nếu cần chuyển phiên, soạn prompt ghi ticket, bước, nguồn và phiên bản, đầu ra cần lưu, blocker và điểm dừng.
