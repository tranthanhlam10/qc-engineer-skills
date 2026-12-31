---
name: qc-pipeline
description: Tổng hợp hôm nay làm gì, việc pending và Need Confirm, verify bug nhanh, chọn Lite/Standard/Full. Điều phối QC qua chat cho ticket mới, tiếp tục HANDOFF, chỉ làm một bước, một khoảng bước hoặc retest. Dùng khi người dùng muốn chạy pipeline QC.
---

## Đầu ngày

Khi hỏi hôm nay làm gì, ticket đang chờ, cần retest hoặc follow-up BA/Dev, chạy `python3 scripts/today.py --json` từ repo. Tóm tắt theo nhóm, P0 và hạn, dẫn file nguồn. Nêu cảnh báo, phân biệt dữ liệu local với trạng thái Jira. Chỉ xem thì dừng tại đây.

## Chọn mức QC

Chọn theo rủi ro và giới hạn người dùng, độc lập với --mode. Dùng --profile khi tạo ticket. Ticket đã có thì giữ dữ liệu, đọc Mức QC trong HANDOFF. Chỉ hỏi nếu thiếu thông tin ảnh hưởng quyết định.

- Lite cho bug cô lập có cách tái hiện và expected rõ, rủi ro thấp. Tạo bằng `bash scripts/new-ticket.sh QA-1 --profile lite --branch 5b` hoặc 5a. Một agent kiểm lỗi gốc và biên gần nhất có liên quan. Khi tự làm trong phiên hiện tại, có thể bỏ qua router nếu tự kiểm đủ hợp đồng 5a/5b trong config/step-dependencies.yaml. Chỉ chạy phần được giao theo test-ui hoặc execute-testcases. Thiếu URL/build UI, phiên đúng role, runbook hoặc MCP bắt buộc của nhánh thì BLOCKED. Chưa rõ expected thì Need Confirm. Ghi kết quả bằng `python3 scripts/record-results.py`, chép dòng cho HANDOFF do script in ra, cập nhật việc tiếp theo và dùng usage-report.py --append-min với metadata đã có. Không tự tạo bug hoặc báo cáo.
- Standard cho feature phạm vi rõ, chiến lược đã biết và rủi ro thấp. Dùng --profile standard --mode full để bỏ TP và review riêng. Nếu cần riêng một trong hai thì chỉ định --step 2 hoặc --step 3b, cập nhật hàng ➖ khi nhận việc.
- Full cho thay đổi giá, trần theo role, phân quyền, migration, nhiều dịch vụ, ảnh hưởng diện rộng hoặc release quan trọng kể cả patch nhỏ. Dùng --profile full. Nếu phát hiện rủi ro khi đang verify, giữ evidence, ghi nhu cầu review và dừng ở phạm vi được giao. Khi mở rộng Lite, bổ sung phần thiếu từ mẫu Full, giữ lịch sử và sửa Mức QC. Yêu cầu chỉ report luôn dừng tại 7.

Khi kết thúc cập nhật bảng Việc trong ngày theo từng nhánh, giữ nhánh song song, ghi DONE khi khép việc và đồng bộ dòng Việc tiếp theo. Bước còn ⛔ ở bảng Tiến độ vẫn hiện là đang chờ dù dòng đã ghi DONE.

## Phân công

Chỉ dùng Claude Code cho test plan và chiến lược ở bước 2. Antigravity có thể dùng model Claude ở mọi bước được giao. Ưu tiên Gemini trên Antigravity cho yêu cầu, TC, review độc lập, UI và báo cáo. Codex phụ trách dữ liệu, backend và bug.

Đọc AGENTS.md ở gốc repo. Xác định ticket, phạm vi và điểm dừng từ yêu cầu mới nhất. Nếu chưa có workspace, dùng scripts/new-ticket.sh với ticket mới hoặc import-existing-ticket cho nguồn có sẵn. Đọc HANDOFF hiện hành và context/source-index.json. Xác minh đúng revision, quyền và mapping. Hỏi phần còn thiếu nếu không suy ra được.

Khi cần định tuyến, chạy python3 scripts/route-task.py --ticket QA-1 với mã thật và cờ sau.

| Ý định | Cờ | Điểm dừng |
|---|---|---|
| Pipeline mới đầy đủ | --mode full | 7 hoặc --end-step được giao |
| Làm tiếp việc dở | --mode resume | Bước HANDOFF ghi hoặc tới --end-step yêu cầu |
| Chỉ làm một phần | --mode standalone --step 7 | Bước đã chọn hoặc --end-step |
| Kiểm lại run cũ | --mode retest --step 5b --run R1 --build B2 | So sánh run mới từng nhánh 5a/5b |

Ưu tiên giới hạn cụ thể hơn từ khóa chung. Chỉ report dùng 7, chỉ backend 5a, chỉ UI 5b, chỉ bug 6. Không rõ điểm bắt đầu thì hỏi. Truyền --source, --case-id, --priority, --status, --environment và --input theo dữ liệu đã xác minh. Xem --help cho cờ quyền. Không tự xác nhận build hay MCP.

Trả kế hoạch ngắn gồm chế độ, bước làm và bỏ qua, nguồn, bộ lọc, blocker, agent chính/dự phòng, tier và model đã xác minh. Với SCRIPT_ONLY dùng script, NEED_CONFIRM hỏi quyết định, BLOCKED nêu điều kiện mở, NEEDS_VERIFICATION kiểm model trước khi đề xuất cụ thể. Nếu chỉ hỏi kế hoạch thì dừng.

## Mở worker Orca khi người dùng giao điều phối

- Trước khi mở từng worker, kể cả Lite, chạy router đúng profile, bước, stage, rủi ro và điều kiện thực tế. Dùng `orca_candidate` của bước đó. Khi đổi agent, chạy lại với `--exclude` cho agent không khả dụng. Gợi ý mặc định trên stderr của brief chỉ để tham khảo.
- Đối chiếu ID và effort với `orca agent models --agent <id> --json` trên máy chạy. Chỉ mở khi `RECOMMENDED` và đủ cả ba cờ. Thiếu mapping, chưa xác minh hoặc không khớp thì dừng và nêu phần thiếu. Danh mục Orca chỉ chứng minh có lựa chọn đó, benchmark vẫn cần kiểm riêng.
- Codex (`orca_surface=terminal`) dùng CLI, kể cả khi dự phòng. Mở phiên mới bằng `orca agent launch --worktree current --surface terminal <ba cờ orca_candidate> --json` trong workspace được giao, chưa gửi prompt. Kiểm tra `outcome.kind=terminal`, đúng agent, workspace và CLI sẵn sàng. Sau đó dùng `orca orchestration worker-start --terminal <outcome.handle>` cùng thông tin giao việc. Không lặp lại `--agent`, `--model`, `--effort` hoặc `--worktree` khi dùng handle. Nếu thiếu handle, CLI hoặc MCP cần thiết thì dừng và báo, không tự chuyển sang Chat.
- Các agent còn lại dùng `orca orchestration worker-start` với nguyên ba cờ của `orca_candidate` và thông tin giao việc.
- Kiểm tra model và effort thực tế khi mở phiên, ghi riêng với đề xuất trong HANDOFF. Nếu lệch, dừng trước khi làm QC.

## Thực hiện

Khi được giao thực hiện, đọc skill trong config/step-dependencies.yaml từng bước, retest dùng retest-failed-cases. Kiểm lại router sau mỗi đầu ra. Chỉ làm phần đủ điều kiện, không tự gọi CLI agent khác. Trước ghi ngoài trình preview và chờ xác nhận. Cập nhật HANDOFF và usage từng lượt. Dừng đúng phạm vi kể cả khi bước sau đủ dữ liệu. Khi sang bước khác hoặc chuyển agent, cập nhật HANDOFF rồi chạy `python3 scripts/brief.py <TICKET> --step <BƯỚC>` từ gốc repo và đưa nguyên đầu ra để người dùng dán vào phiên mới. Không tự soạn lại prompt.
