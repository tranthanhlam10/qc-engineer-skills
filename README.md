# qc-engineer-skills

Nguồn chung cho 8 skill QC nằm trong `skills/`. Chỉnh sửa trực tiếp tại đây.

- [Lộ trình 10 skill QC và kế hoạch 5 ngày đầu](QC-SKILLS-ROADMAP.md)
- [Kế hoạch setup 3 agent cho QC (Claude Code, Codex, Antigravity)](QC-AGENT-SETUP-PLAN.md)
- [Thiết lập MCP cho QC](mcp/README.md)
- [Danh sách MCP theo agent](mcp/servers.redacted.json)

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

Các bản cũ của [Codex](_archive/codex/) và [Antigravity](_archive/antigravity/) dùng để đối chiếu.

## Đồng bộ skill cho ba agent

Chạy từ thư mục gốc của repo trên macOS với Bash và Python 3.9 trở lên.

- `./scripts/sync.sh --dry-run` xem các thay đổi dự kiến.
- `./scripts/sync.sh` tạo symlink cho Claude Code, Codex và plugin Antigravity. Bản cũ cùng tên được chuyển sang `~/.qc-engineer-skills-backups/<lần chạy>/<agent>/`.
- `./scripts/sync.sh --check` kiểm tra liên kết, trả mã 1 nếu còn thay đổi cần áp dụng.

Sửa nội dung trong `skills/` sẽ cập nhật file cho cả ba agent. Khi thêm skill mới hoặc di chuyển repo, chạy lại script. Script chỉ quản lý tên có trong nguồn và giữ các skill riêng của từng agent.
