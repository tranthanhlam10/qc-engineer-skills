# QC Engineer Skills · Cẩm nang làm việc

Bắt đầu ở đây khi nhận ticket, chọn skill hoặc bàn giao. Nếu đang thiết lập máy hay gặp lỗi quyền, mở [cẩm nang cấu hình và MCP](mcp/README.md).

| Bạn cần làm gì? | Mở mục |
|---|---|
| Pipeline đang ở đâu, tiếp theo làm gì? | [Tiến độ](STATUS.md#progress) · [Ưu tiên D3–D7](STATUS.md#next) · [Điều kiện mở Phase 3](STATUS.md#decision) |
| Xem việc đang chờ, chọn mức QC | [1. Đầu ngày](#dau-ngay) |
| Tạo ticket hoặc tiếp tục việc cũ | [2. Workspace và câu chat](#workspace) |
| Chọn skill và agent cho từng bước | [3. Tra cứu 12 skill](#skills) |
| Chuẩn bị và đối soát dữ liệu | [4. Test data](#data) |
| Bàn giao, retest và báo cáo | [5. Kết thúc một lượt](#handoff) |
| Xem kế hoạch, tiến độ hoặc phiên bản cũ | [6. Tài liệu dự án](#docs) |

<a id="dau-ngay"></a>
## 1. Đầu ngày

Mở Terminal tại repo để agent đọc [quy tắc chung](AGENTS.md) và dùng đúng workspace.

```bash
cd ~/Auto-project/qc-engineer-skills
python3 scripts/today.py
```

Bảng đọc HANDOFF và Need Confirm trên máy. Xem nhóm làm ngay, chờ phản hồi, retest và cần rà soát. Ưu tiên P0 và việc quá hạn. Nếu vừa có thay đổi trên Jira hoặc Sheet, yêu cầu agent đối chiếu nguồn và cập nhật hồ sơ trước.

| Mức | Khi chọn | Phạm vi mặc định |
|---|---|---|
| Lite | Verify lỗi nhỏ, cách tái hiện và expected rõ | Một nhánh backend 5a hoặc UI 5b. Ghi kết quả trong HANDOFF. |
| Standard | Feature ít rủi ro, chiến lược đã rõ | Bỏ bước 2 và 3b khi phù hợp. Có thể giao riêng từng bước. |
| Full | Giá, phân quyền, migration, nhiều dịch vụ | Đủ 9 bước, gồm kế hoạch và review độc lập. |

<a id="workspace"></a>
## 2. Workspace và câu chat

Với ticket mới, chọn **một** lệnh và thay mã mẫu. Mặc định là Full. Lệnh chỉ tạo hồ sơ trong `work/<TICKET>/`.

```bash
bash scripts/new-ticket.sh QA-101 --profile lite --branch 5b
bash scripts/new-ticket.sh QA-102 --profile standard
bash scripts/new-ticket.sh QA-103 --profile full
```

Nếu ticket đã có hồ sơ, mở HANDOFF hiện hành. Nếu mới có tài liệu bên ngoài, gửi link Jira, Wiki, Sheet kèm tab hoặc file cho agent tiếp nhận. Các mẫu chat sau dùng độc lập.

> QA-101, chỉ verify lỗi UI trên staging build B2, role User. Expected theo AC-01. Lưu actual và evidence rồi dừng sau 5b.

> QA-102, tiếp nhận TC từ [Sheet, tab] và kết quả [run]. Kiểm tra phiên bản nguồn, cho mình biết bước nào đã đủ dữ liệu.

> QA-103, đọc HANDOFF, chỉ làm bước 7 từ RUN-02. Ghi rõ phạm vi, kết quả thiếu và bug chưa xác minh.

Router đề xuất agent và liệt kê điều kiện còn thiếu. Bạn giao việc qua chat trong phiên agent đã chọn. Xem [lệnh cho từng tình huống](docs/RUN-WORKFLOW.md) và [bảng chọn model dự phòng](docs/qc-model-matrix.md).

<a id="skills"></a>
## 3. Tra cứu 12 skill

| Bước | Skill | Agent mặc định | Đầu ra cần tìm |
|---|---|---|---|
| Điều phối | [qc-pipeline](skills/qc-pipeline/SKILL.md) | Antigravity | Phạm vi, điểm dừng, đề xuất bàn giao |
| Tiếp nhận | [import-existing-ticket](skills/import-existing-ticket/SKILL.md) | Antigravity | Nguồn, phiên bản và mapping trong `context/source-index.json` |
| 1 | [review-requirements](skills/review-requirements/SKILL.md) | Antigravity | AC, rủi ro và Need Confirm |
| 2 | [write-test-plan](skills/write-test-plan/SKILL.md) | Claude Code | Chiến lược và test plan |
| 3 | [write-test-cases](skills/write-test-cases/SKILL.md) | Antigravity | TC 7 cột và module khớp OverView khi dùng Sheet |
| 3b | [review-test-artifacts](skills/review-test-artifacts/SKILL.md) | Antigravity, phiên độc lập | Findings và coverage theo AC |
| 4 | [test-data-generator](skills/test-data-generator/SKILL.md) | Codex | Dữ liệu tổng hợp và cách xác minh, dọn dữ liệu |
| 5a | [execute-testcases](skills/execute-testcases/SKILL.md) | Codex | Kết quả backend theo runbook và bằng chứng |
| 5b | [test-ui](skills/test-ui/SKILL.md) | Antigravity | Kết quả UI theo build, role và bằng chứng |
| 6 | [generate-jira-bugs](skills/generate-jira-bugs/SKILL.md) | Codex | Bản xem trước, kiểm trùng và link bug sau khi tạo |
| 7 | [generate-qa-signoff-report](skills/generate-qa-signoff-report/SKILL.md) | Antigravity | Báo cáo theo run, coverage gap và đề xuất release |
| Kiểm lại | [retest-failed-cases](skills/retest-failed-cases/SKILL.md) | Theo 5a hoặc 5b | Run mới và bảng so sánh trước, sau |

Claude Code Team chỉ dùng cho kế hoạch và chiến lược. Antigravity có thể chọn Gemini hoặc Claude. Kiểm tra [đầu vào bắt buộc](config/step-dependencies.yaml) trước khi thực thi.

<a id="data"></a>
## 4. Test data

Ở bước 4, mở [mẫu dữ liệu](templates/ticket/03-data/README.md). Tạo thư mục riêng theo phiên bản và dẫn link từ `work/<TICKET>/03-data/README.md`. Mỗi dòng nối một case với bộ dữ liệu, môi trường và ID của lượt chạy.

| TC ID | TD ID | Môi trường | Input và ID thuộc run | Expected | Setup, verify, cleanup | Trạng thái |
|---|---|---|---|---|---|---|
| TC_LIMIT_001 | TD_001 | testing | Danh sách ID tổng hợp của R1 | Theo AC giới hạn | Kiểm số lượng và tính duy nhất, dọn đúng ID của R1 nếu đã seed | Đã chuẩn bị |

Tách expected khỏi payload. Phân biệt đã chuẩn bị, đã seed, đã xác minh và đã dọn. Dùng [runbook backend](docs/backend-runbook.md) cho flow tương ứng. Tra cứu các bộ dữ liệu trên máy trong `work/TEST-DATA.md`. Hồ sơ ticket nằm ngoài Git.

<a id="handoff"></a>
## 5. Kết thúc một lượt

1. Ghi bản đầu ra hiện hành vào [HANDOFF](templates/ticket/HANDOFF.md) hoặc [mẫu Lite](templates/lite.md). Giữ link cũ trong nhật ký. Hai skill review lưu phiên bản riêng cho mỗi lượt.
2. Cập nhật **Việc trong ngày** và **Việc tiếp theo**. Dùng READY, WAIT, RETEST, CHECK hoặc DONE. Khi 5a chờ dữ liệu, ghi người hỗ trợ và điều kiện mở chặn riêng cho 5a để 5b tiếp tục.
3. Lưu ảnh, log và truy vấn đã lọc trong `evidence/`. Giữ riêng kết quả [backend](templates/ticket/04-results-backend.md) và [UI](templates/ticket/04-results-ui.md). Khi retest, so với run gốc theo ID, role và biến thể.
4. [Báo cáo tổng hợp](templates/ticket/04-results.md) cần chỉ rõ mẫu số và build. Nếu 5/5 case retest đạt, kết luận chỉ áp dụng cho 5 case đó. Ghi [usage](rules/usage.md) của lượt làm việc.
5. Khi chuyển agent, mở cùng repo và gửi lời bàn giao có điểm dừng rõ ràng.

> Đọc work/QA-103/HANDOFF.md, tiếp tục 3b trong phiên độc lập. Review đúng phiên bản TC đang được dẫn. Lưu findings, cập nhật blocker và bàn giao rồi dừng.

<a id="docs"></a>
## 6. Tài liệu dự án

- [Tiến độ và nghiệm thu](STATUS.md) · [Setup ba agent](QC-AGENT-SETUP-PLAN.md) · [Đề xuất D1–D7](docs/qc-daily-workflow.md)
- [Lộ trình skill](QC-SKILLS-ROADMAP.md) · [Thiết kế router](docs/routing-design.md) · [Quy tắc chọn nguồn](rules/context-policy.md)
- [Đồng bộ, MCP và các bản lưu Codex, Antigravity](mcp/README.md)
