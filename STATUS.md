# Tiến độ QC Agents · 21/12/2026

[D1 và D2 đã triển khai](docs/qc-daily-workflow.md) · Xem bảng đầu ngày bằng `python3 scripts/today.py`. Chọn Lite, Standard hoặc Full khi tạo ticket. D3–D7 còn trong kế hoạch.

[Setup](QC-AGENT-SETUP-PLAN.md) · [Thiết kế và ca nghiệm thu](docs/routing-design.md)

**Đã triển khai đến 6.17.** 6.18 chờ số đo thực. 6.19 giữ routing hiện hành, chưa mở Phase 3. [Báo cáo và quy trình đo](benchmarks/phase-2.6/benchmark-report.md).

## Phân công từ 21/12/2026

Chỉ dùng Claude Code cho test plan và chiến lược ở bước 2. Antigravity có thể dùng model Claude ở mọi bước được giao. Ưu tiên Gemini trên Antigravity cho yêu cầu, TC, review độc lập, UI và báo cáo. Codex phụ trách dữ liệu, backend và bug.

## QC hằng ngày

- [x] Đồng bộ 11 MCP DB/Airflow từ Codex sang Claude Code. Antigravity đã có 11 server tương ứng. [Bảng kiểm quyền và plugin](docs/QC-MCP-ACCESS-AUDIT.md) ghi rõ phần kết nối được và quyền còn phải xác minh theo ticket.

- [x] D1 · Bảng đầu ngày, theo dõi Need Confirm và tương thích ticket cũ.
- [x] D2 · Mẫu Lite, Standard bỏ 2 và 3b khi phù hợp, Full giữ đủ bước. Đã kiểm trên workspace tạm và đọc bảng từ hai ticket local. Chưa chạy kiểm thử sản phẩm thật.
- [x] [Hướng dẫn chạy D1–D2](docs/RUN-WORKFLOW.md) gồm lệnh Terminal, câu chat, bàn giao và kiểm tra.
- [ ] D3 · Kiểm soát ghi ngoài. D7 có thể làm song song để thu số đo.

## Bằng chứng hiện tại

| Phạm vi | Kết quả | Giới hạn |
|---|---|---|
| Phase 0–1 | Đã thiết lập. Kiểm tra sync đạt 36/36 liên kết sau khi bổ sung hai skill ở 6.15–6.16. Claude và Gemini dùng chung quy tắc. | Theo rà soát của người dùng, Claude kết nối Jira, Sheets, Confluence. Quyền thực tế tùy phiên. |
| Phase 2 | Đã có template và script. Bàn giao offline từng đạt. | CHSOLD-35 có nhật ký nhưng 9 hàng tiến độ chưa cập nhật. 12 file nội dung giống mẫu khi đối chiếu, đã loại .gitkeep. |
| Phase 2.5 | Benchmark vòng 1 đạt 2/3 mẫu mỗi phương án. | Thiếu kiểm routing 9508. Chưa chứng minh tiết kiệm. Chưa mở Phase 3. |
| Hiện tại | 12 skill, 36/36 liên kết, 31/31 test đạt ngày 21/12/2026 | Kiểm thử cục bộ, chưa chạy retest thật hoặc nghiệm thu chat trên ba CLI. |

### Lỗi đã tái hiện trên CHSOLD-35

Trước khi sửa, router trả ValueError trên CHSOLD-35. Hiện lệnh trả BLOCKED vì thiếu runbook và cảnh báo dòng log sai schema. Log có sáu trường ticket, agent, task_id, run_id, tokens và quota. Thiếu trường bắt buộc theo [schema](rules/usage.md). Số đo null là chưa biết. Điều kiện 5a hiện đọc hợp đồng theo runbook. 9432 có hợp đồng mẫu được đăng ký riêng.

Nhật ký ghi đã cập nhật Sheet. Chưa tìm thấy bằng chứng xác nhận trong HANDOFF. Chưa đủ dữ liệu để kết luận về xác nhận trong chat hoặc tính độc lập của lượt review.

## Đã triển khai

- [x] Phase 0–1 · Repo chung và đồng bộ skill.
- [x] 6.1–6.3 · Mẫu ticket, HANDOFF và script tạo workspace.
- [x] Nghiệm thu bàn giao thực tế theo 2.8d.

**Phase 2.5 – Chọn model và tối ưu token**

- [x] 6.4 · Có danh sách model, công cụ và ngày xác minh cho ba agent.
- [x] 6.5 · Thử chọn L0, chuyển lên L3 và dừng đúng khi thiếu căn cứ.
- [x] 6.6 · Cả 8 skill có lựa chọn chính, dự phòng và điều kiện sử dụng.
- [x] 6.7 · Dùng đúng phiên bản theo HANDOFF.md và phát hiện nguồn đã thay đổi.
- [x] 6.8 · Báo cáo phân biệt số 0 với dữ liệu thiếu, tính cả lượt thử lại và loại bản ghi trùng.
- [x] 6.9 · Thử quota cạn, quota chưa biết, thiếu MCP, thiếu build và không có agent phù hợp.
- [x] 6.10 · Đối chiếu ba bộ mẫu với cách làm hiện tại, ghi chất lượng, thời gian, token và quyết định triển khai.

## Ưu tiên 1 · Phase 2.8

- [x] 2.8a · Log sai schema sinh cảnh báo và quota unknown. Router trả lý do nghiệp vụ. Ghi tối giản, đọc lại và loại trùng thành công.
- [x] 2.8b · Ticket khác 9432 có runbook hợp lệ và đủ quyền được đề xuất. Thiếu runbook, quyền hoặc MCP vẫn bị chặn. Hồi quy 9432 đạt.
- [x] 2.8c · AGENTS và mẫu HANDOFF ghi tiến độ, vị trí file, review độc lập, xác nhận ghi và bằng chứng đọc lại.
- [x] 2.8d · Claude tiếp nhận CHSOLD-35 ở phiên mới, lập báo cáo bước 7 từ nguồn đã đối chiếu. Ghi rõ giới hạn bằng chứng.

Bằng chứng 2.8 · 17/17 unit test đạt, CLI ghi tối giản loại trùng và giữ token 0. CHSOLD-35 trả BLOCKED cùng cảnh báo log thay cho ValueError. Phiên Claude Code mới đã trả báo cáo bước 7 tại `work/CHSOLD-35/phase-28d-claude-report.md`. Bàn giao đạt, sản phẩm chưa sign-off. HANDOFF và hồ sơ ticket nằm ngoài Git.

## Phase 2.7 · Đã làm

- [x] 6.11 · Có [cấu hình đầu vào cho đủ 9 bước](config/step-dependencies.yaml), gồm 3b, 5a và 5b.
- [x] 6.12 · [Skill tiếp nhận ticket](skills/import-existing-ticket/SKILL.md) và CLI đã thử trên workspace tạm. Kiểm tra nhập lại, revision mâu thuẫn, phân biệt run, từ chối file mẫu và giữ nhánh cũ.
- [x] 6.13 · Chạy riêng 5a, 5b hoặc 7 với nguồn hợp lệ. Thiếu build chỉ chặn nhánh cần build.

## Phase 2.7 · Báo cáo, retest và điều phối

- [x] 6.14 · [Skill report-only](skills/generate-qa-signoff-report/SKILL.md) và script CSV đối soát case/role/biến thể, retest, BLOCKED, kết quả thiếu và mẫu số bằng 0. Không chạy test, không tạo bug.
- [x] 6.15 · [Retest](skills/retest-failed-cases/SKILL.md) lọc run gốc, lưu run mới, đối chiếu expected và trạng thái.
- [x] 6.16 · [QC pipeline](skills/qc-pipeline/SKILL.md) hướng dẫn bốn chế độ qua chat. Đã kiểm router trên workspace tạm.

## Phase 2.6 · Chuẩn bị mẫu ngay, đo sau khi có dữ liệu thực

- [x] 6.17 · [Năm mẫu và đáp án](benchmarks/phase-2.6/rubric.md) đã khóa phiên bản.
- [ ] **6.18 · Chờ đủ mẫu và usage thực:** đo lặp theo model và effort, ghi chi phí đến khi đạt và giới hạn phép đo.
- [ ] **6.19 · Sau 6.18:** cập nhật routing theo bằng chứng và quyết định có đủ điều kiện mở Phase 3 hay chưa.

Hiện `work/CHSOLD-35/usage-log.jsonl` có 2 dòng, `work/YNMPECA-9513/usage-log.jsonl` trống. Chưa dùng các dòng này để kết luận lợi ích token hoặc chất lượng model; cần kiểm schema và thu số đo theo [hướng dẫn usage](rules/usage.md) trong các lượt QC thật. Mốc 1–2 tuần chỉ tính từ khi có dữ liệu hợp lệ.

## Quyết định sau đo

- [ ] Đủ số đo thực cho các công việc so sánh, báo tỷ lệ thiếu theo agent. Nếu vẫn toàn null, sửa thu thập trước khi đo model.
- [ ] Đánh giá lại mặc định review bằng cùng điều kiện CLI. Vòng đầu Claude nhanh hơn trên mẫu nhỏ, chưa đủ cơ sở đổi mặc định.
- [ ] Phase 3 chỉ cân nhắc khi bàn giao ổn định 1–2 tuần, không giảm chất lượng, có lợi ích đo được và chuyển việc thủ công vẫn tốn thời gian.
- [ ] Phase 4 chỉ cân nhắc nếu cần giao diện theo dõi nhiều phiên.
