# Kế hoạch setup và vận hành QC Agents

[D1 và D2 đã triển khai](docs/qc-daily-workflow.md) · Xem bảng đầu ngày bằng `python3 scripts/today.py`. Chọn Lite, Standard hoặc Full khi tạo ticket. D3–D7 còn trong kế hoạch.

Cập nhật 21/12/2026 · Claude Code, Codex, Antigravity

**Đã triển khai 6.11–6.17.** 6.18–6.19 đang chờ dữ liệu đo thực. Xem [kết quả đánh giá](benchmarks/phase-2.6/benchmark-report.md).

- [STATUS.md](STATUS.md) theo dõi tiến độ, bằng chứng và checklist nghiệm thu.
- [Thiết kế điều phối](docs/routing-design.md) mô tả thay đổi cho từng bước 2.8a–d, 6.4–6.19 và cách kiểm thử.
- [AGENTS.md](AGENTS.md) là quy tắc đang áp dụng cho cả ba agent.

## 1. Thứ tự triển khai

Giữ mã phase cũ để tra cứu. Làm theo thứ tự trong bảng.

| Ưu tiên | Công việc | Khi nào chuyển tiếp |
|---|---|---|
| 1 · 2.8a | Xử lý log hỏng, bổ sung lệnh ghi tối giản, kiểm thử dữ liệu thiếu | Router cảnh báo đúng, thông tin quota thiếu không làm dừng đề xuất |
| 2 · 2.8b | Kiểm tra runbook backend theo flow, cập nhật skill và router | Có test cho 9432 và ticket khác, cả trường hợp đủ và thiếu điều kiện |
| 3 · 2.8c | Cập nhật quy tắc bàn giao, review và xác nhận ghi | Phiên mới tìm được bản hiện hành và bằng chứng của từng thao tác |
| 4 · 2.8d | Khôi phục hồ sơ CHSOLD-35, giao Claude Code tổng hợp bước 7 | Đối soát được báo cáo chỉ từ workspace và nguồn đã dẫn |
| 5 · 2.7 đã làm | 6.11 đầu vào, 6.12 nhập ticket, 6.13 chạy riêng bước, 6.14 report-only | Dùng được 5a, 5b, 7 với nguồn có sẵn; report từ kết quả cũ |
| 6 · 2.7 đã triển khai | 6.15 retest, 6.16 điều phối qua chat | Run cũ được giữ; bốn chế độ dừng đúng phạm vi |
| 7 · 2.6 | 6.17 chốt bộ mẫu; 6.18–6.19 đo và hiệu chỉnh sau khi có số liệu thực | Có kết quả đo, chất lượng và chi phí đến khi đạt |

Dùng [qc-pipeline](skills/qc-pipeline/SKILL.md) để chọn chế độ qua chat và [retest-failed-cases](skills/retest-failed-cases/SKILL.md) để kiểm lại run cũ.

## 2. Phân vai

Xem [bảng model và điều kiện chuyển dự phòng theo bước QC](docs/qc-model-matrix.md).

| Agent | Phân công mặc định hiện tại | Hướng dẫn |
|---|---|---|
| Antigravity | Ưu tiên Gemini, có thể dùng Claude để rà yêu cầu, viết TC, review độc lập, UI và báo cáo | GEMINI.md liên kết tới AGENTS.md |
| Claude Code | Chỉ lập TP và chiến lược | CLAUDE.md nhập AGENTS.md |
| Codex | Test data, backend, bug | AGENTS.md |

Đề xuất ở 2.8c là để agent đủ quyền đang có context phù hợp làm tiếp. Riêng review chéo cần phiên độc lập. Đánh giá lại vai trò review ở 6.18 với cùng chế độ CLI và cùng phạm vi.

## 3. Cấu trúc repo

| Đường dẫn | Mục đích |
|---|---|
| [skills/](skills/) | Nguồn chung của 12 skill |
| [config/](config/) | Danh mục model, phân công skill và quota |
| [rules/](rules/) | Điều phối, context, đo usage |
| [mcp/](mcp/) | Cấu hình tham khảo đã lọc |
| [scripts/](scripts/) và [tests/](tests/) | Công cụ vận hành và kiểm thử |
| [templates/ticket/](templates/ticket/) | Mẫu workspace |
| `work/<TICKET>/` | Dữ liệu local ngoài Git, gồm HANDOFF, kết quả, evidence và usage |
| [benchmarks/](benchmarks/) và [benchmark-report.md](benchmark-report.md) | Bộ mẫu và kết quả đo |
| [docs/](docs/) | Thiết kế kỹ thuật |

## 4. Phase 0 · Chuẩn bị máy

Mở thư mục gốc trong từng tab Terminal. Dùng Python 3.10 trở lên và PyYAML hoặc Ruby cho router.

```bash
cd ~/Auto-project/qc-engineer-skills
git status --short
python3 --version
codex --version
claude --version
agy --version
```

Khi đổi máy, sao lưu cấu hình cá nhân ngoài repo trước khi đồng bộ. Đăng nhập từng CLI bằng tài khoản sử dụng cho QC.

## 5. Phase 1 · Kiểm tra skill và MCP

```bash
./scripts/sync.sh --check
python3 -m unittest discover -s tests
```

Kỳ vọng 36/36 liên kết trên máy hiện tại. Nếu sai, xem trước bằng `./scripts/sync.sh --dry-run`, kiểm tra đích và bản sao lưu rồi chạy `./scripts/sync.sh`. Chỉnh skill ở thư mục nguồn. Kiểm tra từng phiên nhận đúng 12 skill và đọc quy tắc xác nhận ghi.

Xem [hướng dẫn MCP](mcp/README.md) và [bảng kiểm tài khoản, quyền, plugin theo skill](docs/QC-MCP-ACCESS-AUDIT.md). Ba agent đã có Jira, Google Sheets, Confluence và các MCP DB/Airflow liên quan QC. Claude Code đã được đồng bộ 11 MCP từ Codex ngày 21/12/2026. Kiểm tra đúng project, tab, môi trường và quyền từng flow trước khi đọc hoặc ghi. Chạy `python3 scripts/discover-models.py` để xem thay đổi model trước khi dùng `--write`.

## 6. Phase 2 · Bàn giao theo ticket

### 6.1. Workspace

Dùng [mẫu ticket](templates/ticket/) cho ticket mới. Khi tiếp nhận ticket cũ, kiểm tra nội dung từng file vì mẫu trống cũng có thể đã tồn tại.

### 6.2. HANDOFF

Đọc phần tiếp tục, hàng tiến độ và lần bàn giao gần nhất cho đúng bước. Kiểm tra phiên bản nguồn, quyền, build và điểm chờ. Khi kết thúc, ghi kết quả và đường dẫn, người xử lý, điều kiện tiếp tục và bước kế tiếp. Tách 5a và 5b. Đọc lại trước khi ghi nếu có nhiều phiên.

### 6.3. Tạo ticket và xem đề xuất

Ví dụ cho ticket mới, thay mã trước khi chạy. Bỏ dòng tạo workspace nếu đã có ticket.

```bash
./scripts/new-ticket.sh TEST-1
python3 scripts/route-task.py --ticket TEST-1 --skill review-requirements
python3 scripts/usage-report.py --ticket TEST-1
```

Router chỉ đề xuất. Kiểm tra missing, warnings và checks trước khi chọn agent. Nếu chưa xác minh model, giữ model_id trống. Bước backend đọc hợp đồng theo runbook. Dùng `--step 7 --run RUN_ID` để đề xuất báo cáo từ kết quả đã nhập; [skill báo cáo](skills/generate-qa-signoff-report/SKILL.md) hướng dẫn chuẩn hóa CSV và tạo `04-results.md` riêng. Xem [chi tiết các bước tiếp theo](docs/routing-design.md).

## 7. Phase 3 · Tự động điều phối tùy chọn

Chỉ xem xét khi đạt điều kiện trong [STATUS](STATUS.md). Thử một luồng chỉ đọc trước, đo chi phí điều phối, giữ nhật ký và dừng khi thiếu quyền hoặc cần xác nhận.

## 8. Phase 4 · Giao diện tùy chọn

Dùng các tab Terminal trong cùng repo. Chỉ đánh giá thêm giao diện theo dõi khi số phiên song song gây khó khăn cho việc quản lý.

## 9. Quy trình làm việc hằng ngày

**Hướng dẫn chạy hiện hành cho D1–D2** nằm ở [RUN-WORKFLOW.md](docs/RUN-WORKFLOW.md). Bắt đầu ngày bằng `python3 scripts/today.py`, chọn Lite, Standard hoặc Full khi tạo ticket, rồi giao từng bước qua chat. Các ví dụ Phase 2.7 dưới đây vẫn dùng cho ticket đã có hoặc khi muốn chạy riêng một bước.

### 9.1. Cho một ticket

**Ví dụ chat cho Phase 2.7.** Hiện có thể giao việc trực tiếp theo các mẫu này. Dùng skill tiếp nhận nguồn cho ticket đã có dữ liệu. Router đã kiểm tra đầu vào theo bước. Nhận diện chế độ qua chat thuộc 6.16.

| Nhu cầu | Câu chat mẫu |
|---|---|
| Bắt đầu mới | Khởi tạo pipeline cho YNMPECA-9600, bắt đầu từ review requirement. |
| Tiếp tục | Đọc HANDOFF của YNMPECA-9600 và làm tiếp bước còn dở. |
| Chỉ backend | YNMPECA-9432, chỉ làm 5a trên testing với TC High ở [Sheet, tab]. Dry run trước và dừng để mình duyệt thao tác ghi. |
| Chỉ UI | YNMPECA-9600, chỉ chạy 5b cho TC_001–020 từ [Sheet, tab] trên [URL staging, build]. Lưu evidence local. |
| Chỉ report | YNMPECA-9600, chỉ làm bước 7 từ [Sheet, tab, run] và [JQL]. Xuất Markdown, không chạy lại test hoặc tạo bug. |
| Retest | YNMPECA-9600, chỉ retest FAIL và BLOCKED từ [run gốc] trên [build mới]. Giữ kết quả cũ. |

Với skill đã hỗ trợ, dùng router theo [mục 6.9](docs/routing-design.md) và ghi kết quả theo [hướng dẫn usage](rules/usage.md). Sơ đồ dưới đây là phân công mặc định.

```
./scripts/new-ticket.sh YNMPECA-xxxx
        │
[1] Antigravity (Gemini) ─ đọc Jira/Confluence/BA ───────────► 00-context.md
[2] Claude ─ write-test-plan ────────────────────────────────► 01-test-plan.md
[3] Antigravity ─ write-test-cases ───────────────────────────────► 02-test-cases.md (+ Sheet)
[3b] Antigravity ─ review chéo test cases (thiếu case? sai expected?)
[4] Codex ─ test-data-generator ─────────────────────────────► 03-data/
[5a] Codex ─ execute-testcases (DB/Airflow) ─┐
[5b] Antigravity ─ test-ui (browser) ────────┴─ song song ───► 04-results.md
[6] Codex ─ generate-jira-bugs: preview → BẠN XÁC NHẬN → tạo ─► 05-bugs.md
[7] Antigravity ─ review cuối, báo cáo, chốt HANDOFF ✅
```

Câu mở đầu dùng cho mọi agent:
> "Làm bước **<N>** cho ticket **<ID>**. Đọc `work/<ID>/HANDOFF.md` trước, xong thì cập nhật nhật ký."

### 9.2. Chạy nhiều ticket song song

Chạy so le để không agent nào phải chờ:

| Thời điểm | Claude | Codex | Antigravity |
|---|---|---|---|
| Sáng | Ticket A lập TP | Ticket B chạy backend | Ticket C đọc tài liệu |
| Chiều | Ticket C lập TP | Ticket B soạn bug | Ticket A viết TC |

---

## 10. Quy tắc điều phối theo quota

Các ngưỡng dưới đây là đề xuất thử nghiệm cho Phase 2.5. Đọc **phần trăm đã dùng** trong từng cửa sổ mà tài khoản cung cấp. Nếu nhiều giới hạn cùng áp dụng, chọn mức hạn chế nhất. Ghi riêng nguồn và thời điểm cập nhật.

| Quota đã dùng | Cách phân công |
|---|---|
| Dưới 50% | Ưu tiên chuyên môn, công cụ và context sẵn có |
| Từ 50% đến dưới 75% | Tăng sử dụng L0 và L1 cho phần có thể kiểm chứng |
| Từ 75% đến dưới 90% | Cân nhắc agent dự phòng đủ quyền và đủ năng lực, kể cả chi phí đọc lại |
| Từ 90% đến dưới 100% | Giữ dung lượng còn lại cho bước quan trọng cần đúng model hoặc công cụ đó |
| Hết quota | Ghi bước đã làm, bằng chứng và việc còn lại vào HANDOFF.md. Chuyển agent đủ điều kiện hoặc chờ reset |
| Chưa có số liệu | Ghi `unknown`, chọn theo năng lực và công cụ, không suy đoán quota |

Kiểm tra khả năng dùng chung hạn mức giữa các model hoặc agent trước khi chuyển. Hiệu chỉnh ngưỡng bằng dữ liệu trong [benchmark](benchmark-report.md). Không hạ cấp tác vụ rủi ro cao chỉ để tiết kiệm quota.

---

## 11. Quy tắc an toàn

- Chỉ thao tác trên testing hoặc staging. Dùng dữ liệu tổng hợp và MCP đã cấu hình.
- Lưu thông tin đăng nhập ngoài repo. Lọc dữ liệu khách hàng khỏi hồ sơ bàn giao.
- Với từng thao tác ghi ra ngoài, trình bày đích, phạm vi, thay đổi và chờ xác nhận. Quyền tạo bug không bao gồm cập nhật Sheet.
- Đọc lại sau khi ghi. Nếu chưa rõ kết quả, xác minh trước khi thử lại.

## 12. Nghiệm thu

Dùng [checklist duy nhất trong STATUS.md](STATUS.md). Ghi ngày, bằng chứng và giới hạn kiểm tra trước khi đánh dấu hoàn thành.
