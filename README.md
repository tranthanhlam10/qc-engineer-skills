# qc-engineer-skills

[D1 và D2 đã triển khai](docs/qc-daily-workflow.md) · Xem bảng đầu ngày bằng `python3 scripts/today.py`. Chọn Lite, Standard hoặc Full khi tạo ticket. D3–D7 còn trong kế hoạch.

**[Cách chạy workflow từ đầu đến bàn giao](docs/RUN-WORKFLOW.md)** gồm câu chat và lệnh Terminal cho Lite, Standard, Full, tiếp tục ticket và báo cáo riêng.

Nguồn chung cho 12 skill QC nằm trong `skills/`. Chỉnh sửa trực tiếp tại đây.

- [Lộ trình 10 skill QC và kế hoạch 5 ngày đầu](QC-SKILLS-ROADMAP.md)
- [Kế hoạch setup 3 agent cho QC (Claude Code, Codex, Antigravity)](QC-AGENT-SETUP-PLAN.md)
- [Thiết lập MCP cho QC](mcp/README.md)
- [Danh sách MCP theo agent](mcp/servers.redacted.json)
- [Kiểm kê tài khoản, quyền và plugin QC](docs/QC-MCP-ACCESS-AUDIT.md)

## Quy tắc dự án

Mở agent tại thư mục gốc của repo. Chỉnh quy tắc chung trong [AGENTS.md](AGENTS.md). Claude Code nhập nội dung qua `CLAUDE.md` và Antigravity dùng liên kết `GEMINI.md`. Khi mở repo khác, liên kết skill ở mục 5.2 không tự mang theo quy tắc dự án này.

## Skills dùng chung

- [review-requirements](skills/review-requirements/SKILL.md)
- [write-test-plan](skills/write-test-plan/SKILL.md)
- [write-test-cases](skills/write-test-cases/SKILL.md)
- [review-test-artifacts](skills/review-test-artifacts/SKILL.md)
- [test-data-generator](skills/test-data-generator/SKILL.md)
- [execute-testcases](skills/execute-testcases/SKILL.md)
- [test-ui](skills/test-ui/SKILL.md)
- [generate-jira-bugs](skills/generate-jira-bugs/SKILL.md)
- [import-existing-ticket](skills/import-existing-ticket/SKILL.md)
- [generate-qa-signoff-report](skills/generate-qa-signoff-report/SKILL.md)
- [retest-failed-cases](skills/retest-failed-cases/SKILL.md)
- [qc-pipeline](skills/qc-pipeline/SKILL.md)

Các bản cũ của [Codex](_archive/codex/) và [Antigravity](_archive/antigravity/) dùng để đối chiếu.

## Đồng bộ skill cho ba agent

Chạy từ thư mục gốc của repo trên macOS với Bash và Python 3.9 trở lên.

- `./scripts/sync.sh --dry-run` xem các thay đổi dự kiến.
- `./scripts/sync.sh` tạo symlink cho Claude Code, Codex và plugin Antigravity. Bản cũ cùng tên được chuyển sang `~/.qc-engineer-skills-backups/<lần chạy>/<agent>/`.
- `./scripts/sync.sh --check` kiểm tra liên kết, trả mã 1 nếu còn thay đổi cần áp dụng.

Sửa nội dung trong `skills/` sẽ cập nhật file cho cả ba agent. Khi thêm skill mới hoặc di chuyển repo, chạy lại script. Script chỉ quản lý tên có trong nguồn và giữ các skill riêng của từng agent.

## Mẫu làm việc theo ticket

Xem [hướng dẫn vận hành hiện hành](docs/RUN-WORKFLOW.md) để chọn mức QC và cách chạy mỗi ngày. Ví dụ bên dưới tạo ticket theo mức Full mặc định.

Từ thư mục gốc của repo, chạy lệnh sau với mã Jira của bạn.

```bash
./scripts/new-ticket.sh YNMPECA-9513
```

Script sao chép [mẫu ticket](templates/ticket/) vào `work/YNMPECA-9513/` và điền mã viết hoa vào [HANDOFF.md](templates/ticket/HANDOFF.md). Nếu thư mục đã tồn tại, script dừng để bạn tiếp tục từ nhật ký cũ. Lệnh chỉ tạo workspace trên máy, không gọi Jira hoặc chạy test.

Để bắt đầu, mở agent tại repo và gửi yêu cầu sau với cùng mã ticket.

> Đọc `work/YNMPECA-9513/HANDOFF.md`, thực hiện bước 1 và cập nhật nhật ký khi xong hoặc gặp vướng mắc.

Hai skill review xuất báo cáo vào thư mục mới cho mỗi lượt. Ghi link bản đang dùng trong nhật ký. Backend và UI ghi hai file riêng rồi tổng hợp vào [04-results.md](templates/ticket/04-results.md). Lưu bằng chứng đã lọc theo loại trong `evidence/screenshots/`, `evidence/logs/` hoặc `evidence/queries/`.

### Bàn giao giữa các agent

Trong [HANDOFF.md](templates/ticket/HANDOFF.md), bảng tiến độ giữ liên kết tới bản đang dùng. Nhật ký giữ lịch sử từng lượt. Khi đổi agent, mở cùng thư mục repo và gửi yêu cầu như sau, thay mã mẫu bằng mã ticket thực tế.

> Đọc `work/DEMO-1/HANDOFF.md` và tiếp tục bước 3b. Dùng bản test case được dẫn trong bảng tiến độ. Khi xong hoặc gặp vướng mắc, cập nhật hàng 3b, việc tiếp theo và thêm một mục nhật ký.

Ví dụ khi backend chờ dữ liệu còn UI đã đủ điều kiện, đánh ⛔ ở 5a, ghi rõ dữ liệu cần bổ sung và người xử lý. Giữ 5b đang chạy và bàn giao riêng kết quả UI. Việc chuyển agent do người dùng thực hiện.
