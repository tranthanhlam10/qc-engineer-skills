> **Bản lưu ngày 24/12/2026, không còn cập nhật.** Nội dung hiện hành ở `docs/ROADMAP.md`. Link bên dưới theo cấu trúc cũ.

# QC Agents · Trạng thái pipeline và định hướng tiếp theo

Cập nhật 24/12/2026 · [Cẩm nang QC](README.md) · [Cách chạy](docs/RUN-WORKFLOW.md) · [Cấu hình MCP](mcp/README.md)

**Pipeline đang dùng được theo từng bước.** Agent đọc HANDOFF và router đề xuất cách xử lý. Bạn quyết định khi nào chuyển phiên. D1, D2 và D4 đã triển khai. D7 đã có script phần đầu. Ưu tiên tiếp theo là D3 để kiểm soát thao tác ghi và nghiệm thu D4 trên ticket thật. Xem [định hướng theo sáu tiêu chí](docs/next-steps-2026-12-24.md).

[1. Tiến độ](#progress) · [2. Việc tiếp theo](#next) · [3. Đo model và mở Phase 3](#decision) · [4. Hướng phát triển skill](#skills) · [5. Bằng chứng](#evidence)

<a id="progress"></a>
## 1. Tiến độ theo giai đoạn

| Giai đoạn | Trạng thái | Kết quả và giới hạn |
|---|---|---|
| 0–1 · Thiết lập | Đã triển khai | 12 skill trên ba agent, 36/36 liên kết đúng. Quyền MCP phụ thuộc phiên và đối tượng truy cập. |
| 2 · Workspace | Đã triển khai | Mẫu ticket, HANDOFF và lệnh tạo workspace. Hồ sơ thực tế nằm trong work/ ngoài Git. |
| 2.5 · Điều phối | Đã chạy vòng 1 | Cả hai phương án đạt 2/3 mẫu. Mẫu 9508 còn thiếu kiểm tra routing. Chưa chứng minh tiết kiệm token. |
| 2.8 · Bàn giao | Đã nghiệm thu | Phiên mới tiếp nhận CHSOLD-35 và lập báo cáo. Kết luận này chỉ xác nhận việc bàn giao. |
| 2.7 · Chạy từng bước | Đã triển khai 6.11–6.16 | Có tiếp nhận nguồn, chọn bước, report và retest. Còn nghiệm thu retest thật và hội thoại trên cả ba CLI. |
| QC hằng ngày · D1–D2 | Đã kiểm cục bộ | Bảng đầu ngày đọc hai ticket. Lite, Standard và Full đã thử trên workspace tạm. |
| Kết quả chung · D4 | Đã kiểm cục bộ | Backend, UI và retest ghi chung một mẫu, báo cáo lấy thẳng từ đó. PASS thiếu bằng chứng bị từ chối. Chưa dùng trong phiên agent thật. |
| 2.6 · Hiệu chỉnh model | Xong 6.17 | Đã chốt năm mẫu. 6.18 chờ dữ liệu và 6.19 chờ kết quả so sánh. |
| 3–4 · Tự động điều phối và giao diện | Chưa mở | Xem điều kiện quyết định ở mục 3. |

**Phân công hiện hành.** Antigravity ưu tiên Gemini, có thể dùng Claude để rà yêu cầu, viết TC, review độc lập, kiểm UI và báo cáo. Codex phụ trách dữ liệu, backend và bug. Claude Code Team chỉ lập kế hoạch và chiến lược ở bước 2. [Bảng model theo bước](docs/qc-model-matrix.md) ghi các ứng viên cần đo.

<a id="next"></a>
## 2. Việc tiếp theo và tiêu chí nghiệm thu

Thứ tự đề xuất theo nhu cầu QC hằng ngày. D3 và D7 có thể làm song song. Trong khi thu số liệu, nghiệm thu D4 và tiếp tục D5, D6. Xem [thiết kế chi tiết từng hạng mục](docs/qc-daily-workflow.md).

| Thứ tự | Việc cần làm | Khi nào đánh dấu đạt |
|---|---|---|
| 1A · D3 | Kiểm soát ghi Jira, Sheets, DB và Airflow trên từng agent | Thử bằng công cụ giả lập. Đọc được phép, ghi thiếu xác nhận bị chặn, đổi phạm vi phải duyệt lại, timeout phải kiểm tra trước khi thử lại. Ghi rõ client nào còn thiếu cơ chế chặn. |
| 1B · D7 | Gắn số đo từng phiên với ticket, task và run. Đã có [session-usage.py](scripts/session-usage.py) đo theo phiên, chưa tách theo task và run | Đối chiếu với số CLI thực, kiểm tra hai ticket xen kẽ, retry, cache, số 0 và null. Nhập lại không cộng trùng. Báo tỷ lệ thiếu theo agent. |
| 2 · D4 | Nghiệm thu [mẫu kết quả chung](docs/RUN-WORKFLOW.md#ket-qua) trên một ticket thật. Phần script đã xong gồm [ghi kết quả](scripts/record-results.py), [nhập tự động](scripts/import-results.py), retest và báo cáo | Agent tự ghi được cả 5a và 5b mà không gõ tay bảng nào. Mở ngẫu nhiên năm case PASS, bằng chứng khớp với actual. |
| 3 · D5 | Smoke sau deploy và chọn regression | Có checklist theo sản phẩm, danh sách TC cần chạy, lý do bỏ qua và rủi ro còn lại. Thử một thay đổi UI nhỏ và một thay đổi nhiều module. |
| 4 · D6 | Tái sử dụng rule nghiệp vụ và cải thiện review | Rule có nguồn, phiên bản và người xác nhận. Thử review khác model, ghi lỗi phát hiện thêm, nhận xét sai và thời gian sửa. Đưa lỗi bỏ sót vào mẫu hồi quy. |

**Nghiệm thu thực tế còn thiếu** có thể làm ngay trong các lượt QC tiếp theo.

- [ ] Chạy một bug Lite từ lúc nhận đến khi lưu evidence. Kiểm tra dashboard sau khi đóng việc.
- [ ] Chạy Standard trên feature ít rủi ro và Full trên thay đổi quyền hoặc giá. Kiểm tra bước được bỏ và lý do.
- [ ] Thử retest trên build mới và lập báo cáo từ nguồn đã xác minh. Giữ run gốc và tách riêng các case thay đổi expected.
- [ ] Thử bàn giao qua ba CLI theo đúng phân công, kiểm tra phiên nhận tìm được bản mới nhất và dừng đúng bước.

<a id="decision"></a>
## 3. Khi nào đổi model và mở Phase 3?

Hai file usage hiện có bảy dòng, không dòng nào có token hoặc thời lượng. Token theo phiên đã xem được bằng `session-usage.py` nhưng chưa tách theo bước và lượt chạy, nên chưa đủ dữ liệu để so sánh model. Mốc 1–2 tuần tính từ khi bắt đầu có số đo hợp lệ theo [quy ước usage](rules/usage.md).

- [x] **6.17** · Khóa [năm mẫu và đáp án](benchmarks/phase-2.6/rubric.md), bổ sung tiêu chí voucher và variation cho 9508. Cần chạy lại để biết kết quả.
- [ ] **6.18** · Đo lặp cùng đầu vào, quyền và điều kiện CLI. Ghi model, effort, lỗi trọng yếu, thời gian và token đến khi đạt, tính cả lượt sửa. Xem [quy trình vòng 2](benchmarks/phase-2.6/benchmark-report.md).
- [ ] **6.19** · Chỉ đổi routing ở công đoạn có lợi ích đo được và giữ chất lượng. Kiểm thử lại router, ghi quyết định cùng bằng chứng.
- [ ] **Phase 3** · Cân nhắc tự gọi CLI khi bàn giao ổn định 1–2 tuần, không giảm chất lượng, đã đo được lợi ích và chuyển việc thủ công vẫn tốn thời gian. Thử trước với một luồng chỉ đọc.
- [ ] **Phase 4** · Cân nhắc giao diện khi bảng đầu ngày và Terminal chưa đáp ứng nhu cầu theo dõi nhiều phiên.

Theo dõi thêm thời gian thao tác theo loại ticket, thời gian chờ, tỷ lệ làm lại và lỗi lọt sau release. Nếu quản lý agent chiếm hơn 10% thời gian thao tác, rà lại bước có thể rút gọn. Đây là ngưỡng thử nghiệm.

<a id="skills"></a>
## 4. Hướng phát triển skill

Trong [10 đề xuất ban đầu](QC-SKILLS-ROADMAP.md), đã có review yêu cầu, review tài liệu test và báo cáo sign-off. Chọn các skill còn lại theo vấn đề phát sinh thường xuyên.

| Nhu cầu | Skill đề xuất | Đầu ra đầu tiên |
|---|---|---|
| Deploy thường xuyên | `impact-analysis` trong D5 | Danh sách regression từ diff và AC |
| Điều tra lỗi nhiều dịch vụ | `triage-root-cause` | Đối chiếu log, dữ liệu và run để khoanh vùng nguyên nhân |
| Mở rộng automation | `generate-automation-tests`, `review-automation-pr`, `triage-flaky-tests` | Tự động hóa một flow, review diff và phân loại lỗi CI |
| Kiểm API và hiệu năng | `test-api`, `test-performance-smoke` | Kiểm contract trên mock, sau đó thử tải có ngưỡng và môi trường phù hợp |

<a id="evidence"></a>
## 5. Bằng chứng và lịch sử triển khai

Kiểm tra lại ngày 24/12/2026 đạt **53/53 test repo** và **36/36 liên kết skill**. Xem [kiểm kê MCP](docs/QC-MCP-ACCESS-AUDIT.md), [benchmark vòng 1](benchmark-report.md) và [thiết kế từng bước](docs/routing-design.md).

Mẫu kết quả chung đã thử lại trên số liệu cũ của SHDIY-9680. Với các case đã chạy, số PASS, FAIL và BLOCKED khớp bảng tổng hợp tay ở cả R1 và sau R2. 27 case bị chặn trước khi chạy không có dòng kết quả nên báo cáo tính là thiếu, từ nay các case này cũng cần ghi BLOCKED. Báo cáo chỉ ra TC-BS-008, 020 và 041 dùng chính file báo cáo làm bằng chứng. Trong 42 TC có 30 case gồm từ hai ý trở lên, gồm cả năm case từng PASS giả.

CHSOLD-35 đã có bảng tiến độ 9 bước và báo cáo bàn giao. Trước khi sửa, log cũ gây ValueError. Router hiện cảnh báo schema và chặn 5a nếu thiếu runbook. Nhật ký có ghi cập nhật Sheet nhưng chưa có bằng chứng xác nhận trong HANDOFF. Chưa đủ căn cứ kết luận về xác nhận trong chat hay tính độc lập của lượt review.

### Nền tảng và chọn model

- [x] Phase 0–1 · Repo chung và đồng bộ skill.
- [x] 6.1–6.3 · Mẫu ticket, HANDOFF và script tạo workspace.
- [x] Nghiệm thu bàn giao thực tế theo 2.8d.

**Phase 2.5 – Chọn model và tối ưu token**

- [x] 6.4 · Có danh sách model, công cụ và ngày xác minh cho ba agent.
- [x] 6.5 · Thử chọn L0, chuyển lên L3 và dừng đúng khi thiếu căn cứ.
- [x] 6.6 · 8 skill ban đầu có lựa chọn chính, dự phòng và điều kiện sử dụng.
- [x] 6.7 · Dùng đúng phiên bản theo HANDOFF.md và phát hiện nguồn đã thay đổi.
- [x] 6.8 · Báo cáo phân biệt số 0 với dữ liệu thiếu, tính cả lượt thử lại và loại bản ghi trùng.
- [x] 6.9 · Thử quota cạn, quota chưa biết, thiếu MCP, thiếu build và không có agent phù hợp.
- [x] 6.10 · Đối chiếu ba bộ mẫu với cách làm hiện tại, ghi chất lượng, thời gian, token và quyết định triển khai.

### Phase 2.8 · Nghiệm thu bàn giao

- [x] 2.8a · Log sai schema sinh cảnh báo và quota unknown. Router trả lý do nghiệp vụ. Ghi tối giản, đọc lại và loại trùng thành công.
- [x] 2.8b · Ticket khác 9432 có runbook hợp lệ và đủ quyền được đề xuất. Thiếu runbook, quyền hoặc MCP vẫn bị chặn. Hồi quy 9432 đạt.
- [x] 2.8c · AGENTS và mẫu HANDOFF ghi tiến độ, vị trí file, review độc lập, xác nhận ghi và bằng chứng đọc lại.
- [x] 2.8d · Claude tiếp nhận CHSOLD-35 ở phiên mới, lập báo cáo bước 7 từ nguồn đã đối chiếu. Ghi rõ giới hạn bằng chứng.

Bằng chứng 2.8 · 17/17 unit test đạt, CLI ghi tối giản loại trùng và giữ token 0. CHSOLD-35 trả BLOCKED cùng cảnh báo log thay cho ValueError. Phiên Claude Code mới đã trả báo cáo bước 7 tại `work/CHSOLD-35/phase-28d-claude-report.md`. Bàn giao đạt, sản phẩm chưa sign-off. HANDOFF và hồ sơ ticket nằm ngoài Git.

### Phase 2.7 · Tiếp nhận và chọn bước

- [x] 6.11 · Có [cấu hình đầu vào cho đủ 9 bước](config/step-dependencies.yaml), gồm 3b, 5a và 5b.
- [x] 6.12 · [Skill tiếp nhận ticket](skills/import-existing-ticket/SKILL.md) và CLI đã thử trên workspace tạm. Kiểm tra nhập lại, revision mâu thuẫn, phân biệt run, từ chối file mẫu và giữ nhánh cũ.
- [x] 6.13 · Chạy riêng 5a, 5b hoặc 7 với nguồn hợp lệ. Thiếu build chỉ chặn nhánh cần build.

### Phase 2.7 · Báo cáo, retest và điều phối

- [x] 6.14 · [Skill report-only](skills/generate-qa-signoff-report/SKILL.md) và script CSV đối soát case/role/biến thể, retest, BLOCKED, kết quả thiếu và mẫu số bằng 0. Không chạy test, không tạo bug.
- [x] 6.15 · [Retest](skills/retest-failed-cases/SKILL.md) lọc run gốc, lưu run mới, đối chiếu expected và trạng thái.
- [x] 6.16 · [QC pipeline](skills/qc-pipeline/SKILL.md) hướng dẫn bốn chế độ qua chat. Đã kiểm router trên workspace tạm.
