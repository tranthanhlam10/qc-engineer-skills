# Antigravity Plugin: `qc-engineer-skills`

Bản convert từ bộ QC skills & MCP của Codex sang định dạng **Antigravity Plugin** (không chỉnh sửa bất kỳ file nào của Codex).

## Vị trí cài đặt trên máy

- Plugin đang cài tại: `~/.gemini/config/plugins/qc-engineer-skills/`
- Bản sao lưu tại thư mục này: `antigravity/qc-engineer-skills/`

## Danh sách 6 skills đã convert

| Skill | Mô tả |
|---|---|
| [execute-testcases](qc-engineer-skills/skills/execute-testcases/SKILL.md) | Thực thi testcase YNMPECA-9432 trên testing bằng Mobile Job hoặc full flow Airflow qua MCP. |
| [generate-jira-bugs](qc-engineer-skills/skills/generate-jira-bugs/SKILL.md) | Preview hoặc tạo Jira bug từ Google Sheets, file hay chat; bắt buộc relate task cùng project và xác nhận trước external write. |
| [test-data-generator](qc-engineer-skills/skills/test-data-generator/SKILL.md) | Tạo test data synthetic tối thiểu, riêng từng test case từ TC/TP và BA/Dev. |
| [test-ui](qc-engineer-skills/skills/test-ui/SKILL.md) | Chạy test cases UI trên website bằng `browser` subagent, đối chiếu expected result và cập nhật Google Sheet qua MCP. |
| [write-test-cases](qc-engineer-skills/skills/write-test-cases/SKILL.md) | Viết test cases QA tiếng Việt theo template 7 cột và đồng bộ task/module vào Google Sheet Overview. |
| [write-test-plan](qc-engineer-skills/skills/write-test-plan/SKILL.md) | Viết test plan QA tiếng Việt từ Jira, Wiki, tài liệu BA/Dev, source code hoặc nội dung chat. |

*(Đã bỏ qua `hatch-pet` vì là skill riêng cho app Codex.)*

## Cấu hình MCP

- **11 MCP server testing/staging trong plugin:** `clickhouse_testing`, `mongodb_testing`, `mysql_testing`, `airflow_testing`, `redis_identity_staging`, `redis_topicpost_staging`, `redis_ecishops_staging`, `solr_master_staging`, `solr_topic_staging`, `solr_eci_staging`, `clickhouse_staging`.
- **Đã có sẵn ở global Antigravity (`~/.gemini/config/mcp_config.json`), không nhân bản:** `confluence`, `google-sheets`, `jira`.
- **Bỏ qua vì đặc thù Codex:** `computer-use`, `node_repl`.
- File `qc-engineer-skills/mcp_config.redacted.json` trong thư mục sao lưu này đã che tham số nhạy cảm; bản cài chạy thật nằm tại `~/.gemini/config/plugins/qc-engineer-skills/mcp_config.json`.
