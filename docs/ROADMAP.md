# Roadmap bộ QC Skills

Cập nhật 24/12/2026 · [README](../README.md) · [Kiến trúc](ARCHITECTURE.md) · [Review](review/README.md)

**Đang ở đâu.** Pipeline đã dùng được theo từng bước trên cả ba agent. Phần script cho kết quả, retest và báo cáo xong ngày 24/12, mới kiểm trên dữ liệu giả và số liệu cũ. Việc nên làm trước là **chạy thử trên ticket thật**, sau đó là chặn thao tác ghi ngoài ý muốn.

[1. Tiêu chí](#tieu-chi) · [2. Đã làm](#da-lam) · [3. Việc tiếp theo](#tiep-theo) · [4. Chi tiết từng việc](#chi-tiet) · [5. Skill còn lại](#skills) · [6. Tự động điều phối](#phase-3) · [7. Cần quyết định](#quyet-dinh) · [8. Đo hiệu quả](#hieu-qua) · [9. Cập nhật file này](#cap-nhat) · [10. Tra mã cũ](#ma-cu)

<a id="tieu-chi"></a>
## 1. Tiêu chí xếp ưu tiên

| Tiêu chí | Đã có | Còn thiếu |
|---|---|---|
| Chạy nhanh | Lite và Standard bỏ bớt bước, 5a và 5b chạy riêng | Chạy 5a, 5b cùng lúc ở hai phiên |
| Model đúng vai trò | Bảng phân công, `brief.py` nhắc agent và model lúc mở phiên | Số đo để chốt bảng. Đo sáng 24/12, 75% token dùng model ngoài bảng |
| Token tối ưu | Quy tắc mỗi bước một phiên mới | Đo lại sau một tuần áp dụng |
| Dùng script khi có thể | Bảng đầu ngày, chọn bước, mở phiên, ghi và nhập kết quả, retest, báo cáo | Tìm các bước còn phải gõ tay khi chạy ticket thật |
| Dễ mở rộng | Bước, model, đầu vào, luật phân loại lỗi nằm ở file riêng | Xem [chỗ cần sửa khi mở rộng](ARCHITECTURE.md#mo-rong) |
| Công cụ test hiện đại | Nhập được kết quả dạng Allure và JUnit XML | Thêm theo từng skill, xem [mục 5](#skills) |

<a id="da-lam"></a>
## 2. Đã làm

| Ngày | Hạng mục | Kết quả | Kiểm tới đâu |
|---|---|---|---|
| 15/12 | Repo chung cho ba agent | Skill viết một lần, liên kết vào Claude Code, Codex, Antigravity | 36/36 liên kết đúng, kiểm lại 24/12 |
| 16/12 | Hồ sơ ticket, quy tắc chọn tài liệu và model, router, đo usage | Mẫu ticket, HANDOFF, `route-task.py`, `usage-report.py` | [Benchmark vòng 1](review/2026-12-16-benchmark-model.md) mỗi cách đạt 2/3 mẫu, chưa thấy bớt token |
| 21/12 | Bàn giao giữa các phiên | Phiên mới nhận được CHSOLD-35 từ HANDOFF và lập báo cáo | Đạt phần bàn giao. Ticket đó chưa sign-off |
| 21/12 | Chạy riêng từng bước, nhận ticket cũ, báo cáo riêng, retest, điều phối qua chat | Thêm bốn skill, đủ 12 | Kiểm trên hồ sơ tạm. Retest chưa chạy trên build thật |
| 21/12 | Bảng đầu ngày và ba mức Lite, Standard, Full | `today.py`, `new-ticket.sh --profile` | Bảng đọc được ticket thật. Ba mức thử trên hồ sơ tạm |
| 21/12 | MCP cho Claude Code | Thêm 11 server DB, Airflow | [Kiểm kê MCP](review/2026-12-21-mcp-va-quyen.md). Quyền từng bảng, từng flow chưa kiểm |
| 21/12 | Bộ mẫu để so model | [Năm mẫu kèm đáp án](../benchmarks/phase-2.6/rubric.md) | Chưa đo |
| 24/12 | Bớt token | `brief.py` mở phiên mới, `session-usage.py` đo theo phiên | Đo được cả ba agent. Tỷ lệ bớt được mới là ước tính |
| 24/12 | Mẫu kết quả chung, PASS phải có bằng chứng | `record-results.py`, `import-results.py`, retest và báo cáo dùng chung một file | Số liệu cũ của SHDIY-9680 ra đúng số PASS, FAIL, BLOCKED của các case đã chạy. Chưa dùng trong phiên agent thật |
| 24/12 | Phân loại lỗi của bộ test tự động | Tách lỗi sản phẩm, lỗi test và lỗi môi trường | Kiểm trên dữ liệu giả |
| 24/12 | Codex hỏi lại trước khi ghi Confluence và Google Sheets | Đổi cấu hình trên máy | Chưa thử bằng một lần ghi thật |
| 24/12 | Gộp tài liệu | Còn README, Kiến trúc, Roadmap và thư mục review | Link và lệnh trong tài liệu đã chạy kiểm |

Test của repo đạt **53/53** ngày 24/12/2026.

<a id="tiep-theo"></a>
## 3. Việc tiếp theo

| Thứ tự | Việc | Được gì | Xong khi |
|---|---|---|---|
| 1 | [Chạy thử trên ticket thật](#chay-that) | Biết phần nào dùng được, phần nào còn vướng | Đủ các mục kiểm ở 4.1 |
| 2 | [Hỏi trước khi ghi ra ngoài](#d3) | Không ghi nhầm Jira, Sheet, DB | Trên cả ba agent, đọc vẫn chạy và ghi phải hỏi |
| 3 | [Fixture, snapshot và dọn dữ liệu](#fixture) | Mở được các case đang bị chặn, chạy lại cho cùng kết quả | Chạy hai lần liền ra cùng kết quả, không còn dữ liệu thừa |
| 4 | [Đo token theo lượt và chốt model](#model) | Chọn model bằng số đo | Bảng model có số đo cho từng bước |
| 5 | [Smoke sau deploy và chọn regression](#d5) | Chạy ít case mà vẫn đúng chỗ rủi ro | Có danh sách case cần chạy, case bỏ qua kèm lý do |
| 6 | [Review khác model và rule dùng lại](#d6) | Bớt lỗi lọt, bớt đọc lại tài liệu | Rule có nguồn, phiên bản, người xác nhận |
| 7 | [Skill mới và công cụ test hiện đại](#skills) | Tự động hóa thêm phần lặp lại | Theo từng skill ở mục 5 |

Việc 2 và 4 làm song song được trong lúc chạy việc 1.

<a id="chi-tiet"></a>
## 4. Chi tiết từng việc

<a id="chay-that"></a>
### 4.1. Chạy thử trên ticket thật

- [ ] Trước khi nghiệm thu D4, sửa và kiểm hồi quy [5 trường hợp sai kết luận](review/2026-12-24-workflow.md) về biến thể, môi trường, build, assertion JUnit và expected khi retest.

- [ ] Một bug Lite từ lúc nhận tới lúc lưu bằng chứng. Xem bảng đầu ngày sau khi đóng việc.
- [ ] Một feature Standard và một thay đổi Full về quyền hoặc giá. Kiểm các bước được bỏ và lý do.
- [ ] Agent tự ghi kết quả 5a và 5b bằng script, không gõ tay bảng nào. Mở ngẫu nhiên năm case PASS, bằng chứng phải khớp actual.
- [ ] Một lượt retest trên build mới rồi lập báo cáo. Giữ nguyên lượt gốc, tách riêng case đổi expected.
- [ ] Bàn giao qua cả ba agent. Phiên nhận tìm đúng bản mới nhất và dừng đúng bước.
- [ ] Sau một tuần, chạy lại `session-usage.py` và so với mốc sáng 24/12. Mốc là 311 triệu token input trong 7 ngày, ba phiên dài nhất chiếm 79%, model ngoài bảng chiếm 75%. Tách mỗi bước một phiên ước tính giảm khoảng 60% token input, phần lớn là cache nên quota có thể giảm ít hơn.

<a id="d3"></a>
### 4.2. Hỏi trước khi ghi ra ngoài (D3)

| Agent | Hiện nay | Dự kiến |
|---|---|---|
| Codex | Ba công cụ ghi Confluence và công cụ ghi Google Sheets của connector Google Drive đã đặt `prompt`, hỏi ở mỗi lần gọi. MCP khác để `auto`, hỏi hay không tùy từng công cụ khai báo | Đặt `default_tools_approval_mode = "writes"` cho từng MCP. Công cụ không khai báo chỉ đọc thì phải hỏi |
| Claude Code | Chưa có luật quyền cho công cụ ghi | Thêm luật `ask` |
| Antigravity | Chưa có hook kiểm soát ghi | Thêm hook trả về `force_ask`. Hook lỗi hoặc quá giờ thì công cụ vẫn chạy, nên DB vẫn cần tài khoản chỉ đọc |

Ba đường ghi không nhận ra được bằng tên công cụ nên phải xử lý riêng. Đó là `execute_sql` của MySQL testing dùng cho cả đọc và ghi, script tạo bug Jira chạy qua lệnh shell, và thao tác bấm trong trình duyệt. Codex chạy ở chế độ toàn quyền không hỏi thì các mức duyệt trên không có tác dụng.

**Xong khi** thử bằng công cụ giả lập trên cả ba agent. Đọc được phép, ghi thiếu xác nhận bị chặn, đổi đích hoặc nội dung phải duyệt lại, quá giờ thì kiểm trạng thái trước khi thử lại. Ghi rõ agent nào còn thiếu cơ chế chặn, chỗ đó ưu tiên quyền chỉ đọc.

Căn cứ gồm Codex [cấu hình MCP](https://learn.chatgpt.com/docs/extend/mcp.md?surface=cli) và [mã nguồn 0.179.0](https://github.com/openai/codex/blob/rust-v0.179.0/codex-rs/core/src/mcp_tool_call.rs), Claude Code [chế độ quyền](https://code.claude.com/docs/en/permission-modes.md), Antigravity [hook](https://antigravity.google/docs/hooks/).

<a id="fixture"></a>
### 4.3. Fixture, snapshot và dọn dữ liệu

SHDIY-9680 còn 14 case chờ fixture QA riêng và 12 case chờ runbook cùng dữ liệu tích hợp. Bộ test tự động từng bấm Save, Clear thật trên testing khi chưa có dữ liệu riêng, nên không chắc giá trị sau khi chạy có còn đúng.

- Mỗi lượt chạy có dữ liệu riêng và danh sách ID mình sở hữu.
- Chụp giá trị trước khi sửa, trả lại sau khi chạy, rồi đọc lại để xác nhận.
- Script kiểm danh sách ID, so trước và sau, liệt kê phần chưa dọn.

**Xong khi** một case sửa dữ liệu chạy hai lần liền ra cùng kết quả, và một lượt bị dừng giữa chừng vẫn dọn được.

<a id="model"></a>
### 4.4. Đo token theo lượt và chốt model (D7, 6.18, 6.19)

- [x] **6.17** · Khóa năm mẫu và đáp án.
- [ ] **D7** · Gắn số đo của phiên với ticket, việc và lượt chạy. `session-usage.py` mới đo theo phiên. Cần kiểm với số thật của từng CLI, hai ticket xen kẽ trong một phiên, chạy lại, cache, số 0 và số thiếu. Nhập lại không cộng trùng. Lượt không gắn chắc chắn thì để riêng. Báo tỷ lệ thiếu theo agent.
- [ ] **6.18** · Chạy cùng đầu vào, quyền và điều kiện CLI, mỗi lần chỉ đổi một yếu tố, lặp ít nhất hai cặp. Tính cả lượt sửa tới khi đạt. Làm theo [quy trình đo](../benchmarks/phase-2.6/benchmark-report.md). Việc này tốn quota thật nên cần bạn đồng ý trước.
- [ ] **6.19** · Chỉ đổi model ở bước có lợi ích đo được mà vẫn giữ chất lượng. Kiểm lại router, ghi quyết định vào [review](review/README.md).

Log usage hiện có bảy dòng, không dòng nào có token hay thời lượng, nên chưa đủ để so model. Danh mục model kiểm kê lần cuối 16/12, chạy lại `discover-models.py` trước khi đo.

<a id="d5"></a>
### 4.5. Smoke sau deploy và chọn regression (D5)

Bắt đầu bằng checklist smoke cho từng sản phẩm, ghi người phụ trách, môi trường, build, luồng quan trọng và điều kiện dừng. Sau đó dùng skill `impact-analysis` đọc diff, AC và phụ thuộc để chia case thành nhóm bắt buộc, nhóm mở rộng và nhóm bỏ qua kèm lý do. Thiếu diff hoặc chưa biết phụ thuộc thì ghi rõ giới hạn.

**Xong khi** thử được trên một thay đổi UI nhỏ và một thay đổi dùng chung nhiều module.

<a id="d6"></a>
### 4.6. Review khác model và rule dùng lại (D6)

- Với test case rủi ro cao, thử một model viết và model khác review ở phiên độc lập. Đo số lỗi thật tìm thêm được, nhận xét sai và thời gian sửa. Claude Code vẫn chỉ dùng cho kế hoạch và chiến lược.
- Lưu rule nghiệp vụ đã xác nhận vào `knowledge/<sản phẩm>/` kèm nguồn, phiên bản, ngày hiệu lực, người xác nhận và ví dụ biên. Spec mới khác rule cũ thì mở câu hỏi. Không biến kết luận của một ticket thành quy tắc chung khi chưa xác minh.
- Mỗi bug lọt qua review thành một mẫu hồi quy đã lọc dữ liệu cho skill liên quan.

### 4.7. Việc nhỏ nên dọn

- [ ] Cho `write-test-plan` và `write-test-cases` lưu vào `work/<TICKET>/` khi làm theo ticket. Hiện hai skill mặc định lưu ở thư mục tài liệu riêng trên máy.
- [ ] Sao lưu `work/` trên máy, có kiểm soát truy cập. Thử khôi phục một ticket trước khi áp dụng rộng. Không đưa `work/` lên remote.

<a id="skills"></a>
## 5. Skill còn lại và công cụ test hiện đại

Trong mười skill đề xuất ngày 15/12 đã có ba, gồm review yêu cầu, review test case và báo cáo QA. Bảy skill còn lại chọn theo vấn đề gặp thường xuyên nhất. Repo và skill có sẵn nên dùng lại được liệt kê ở mục 2 của [bản đề xuất gốc](../_archive/docs/QC-SKILLS-ROADMAP.md).

| Skill | Nên làm khi | Cần có trước | Công cụ gợi ý |
|---|---|---|---|
| `impact-analysis` | Deploy thường xuyên, khó chọn regression | Đúng base và head của bản release, test case nối với code | Diff của Git |
| `triage-root-cause` | Mất nhiều thời gian tìm lỗi qua nhiều dịch vụ | Log có ID liên kết giữa các dịch vụ | MCP chỉ đọc |
| `generate-automation-tests` | Muốn bớt chạy tay case lặp lại | Chốt repo đích và tài khoản test | [Test agents](https://playwright.dev/docs/test-agents) của Playwright |
| `review-automation-pr` | Đã có người hoặc agent viết automation | Diff của repo automation | Diff của Git |
| `triage-flaky-tests` | CI hay đỏ | Lịch sử nhiều lần chạy cùng commit | Trace, Allure |
| `test-api` | Cần kiểm contract và phân quyền API | File OpenAPI, endpoint testing, tài khoản theo quyền | [Schemathesis](https://schemathesis.readthedocs.io/en/stable/reference/cli/) |
| `test-performance-smoke` | Cần đo nhanh trước release | Ngưỡng và môi trường được phép thử tải | [k6](https://grafana.com/docs/k6/latest/results-output/end-of-test/custom-summary/) |

Hai công cụ không cần skill mới. [Aria snapshot](https://playwright.dev/docs/aria-snapshots) của Playwright lưu giao diện dạng chữ cho `test-ui` để so với expected. [promptfoo](https://www.promptfoo.dev/docs/guides/evaluate-coding-agents/) hỗ trợ việc đo model ở 4.4. Các công cụ này mới chọn theo tài liệu, chưa chạy thử.

### Bản đầu của từng skill

**`impact-analysis`** nhận diff, danh sách flow và test case. Trả ra bảng nối thay đổi, module, rủi ro và case cần chạy. Nghiệm thu với YNMPECA-9508, giữ được case voucher đi luồng mới và variation đi luồng cũ, không mở rộng khi chưa có bằng chứng.

**`triage-root-cause`** nhận expected, actual, build, thời điểm và ít nhất một mã tra cứu. Trả ra dòng thời gian, chặng cuối còn đúng, chặng đầu bị lệch, giả thuyết kèm bằng chứng ủng hộ và phản bác. Nghiệm thu với case 5 của YNMPECA-9432, không kết luận cả luồng đạt chỉ từ trạng thái một job.

**`generate-automation-tests`** nhận test case đã review, repo đích, fixture và cách dọn. Trả ra file test, bảng nối case với assertion và kết quả chạy. Repo đích đang nhắm tới là `qc-ui-automation`, chuyển test case tay thành kịch bản YAML. Nghiệm thu bằng một case dương và một case biên, sửa sai expected thì test phải đỏ. Làm sau fixture ở 4.3.

**`review-automation-pr`** nhận diff và test case liên quan. Trả ra lỗi theo mức ảnh hưởng, có file và dòng. Tập trung vào locator, chờ cố định, dọn dữ liệu, dữ liệu dùng chung và assertion yếu. Nghiệm thu bằng một test chỉ đếm số bản ghi mà không kiểm nội dung.

**`triage-flaky-tests`** nhận lịch sử chạy, trace và log. Trả ra tỷ lệ lỗi và phân loại sản phẩm, test, dữ liệu, hạ tầng hoặc chưa rõ. Một trace đơn lẻ chỉ đủ nêu giả thuyết. Không sửa bằng cách thêm chờ, tăng số lần thử lại hoặc bỏ assertion.

**`test-api`** nhận OpenAPI, rule nghiệp vụ và vai trò. Trả ra ma trận case, test và sai khác schema. Nghiệm thu khi bắt được phản hồi 200 nhưng sai kiểu dữ liệu, và một vai trò bị từ chối đúng spec.

**`test-performance-smoke`** nhận endpoint, mô hình tải, giới hạn và ngưỡng. Trả ra p95, p99, thông lượng, tỷ lệ lỗi và so với mốc trước. Bắt đầu với một endpoint đọc, chứng minh được lượt chạy tự dừng khi vượt điều kiện.

<a id="phase-3"></a>
## 6. Tự động điều phối và giao diện (Phase 3, 4)

Chưa mở. Hiện bạn tự mở phiên và chuyển việc giữa các agent.

- [ ] **Tự gọi agent** · Cân nhắc khi bàn giao ổn định 1–2 tuần, chất lượng không giảm, đã đo được lợi ích và việc chuyển tay vẫn tốn thời gian. Thử trước với một luồng chỉ đọc, dừng khi thiếu quyền hoặc cần xác nhận.
- [ ] **Giao diện theo dõi** · Cân nhắc khi bảng đầu ngày và Terminal không còn đủ để theo dõi nhiều phiên.

<a id="quyet-dinh"></a>
## 7. Cần bạn quyết định

| Việc | Vì sao cần hỏi |
|---|---|
| Đặt `writes` cho các MCP còn lại của Codex | Sửa cấu hình trên máy, agent sẽ hỏi nhiều hơn |
| Thêm luật `ask` cho Claude Code và hook cho Antigravity | Sửa cấu hình trên máy |
| Chạy đo model ở 6.18 | Tốn quota thật |
| Repo đích cho automation | Cần được phép đọc và sửa repo đó |

<a id="hieu-qua"></a>
## 8. Đo hiệu quả sau 1–2 tuần dùng thật

| Câu hỏi | Xem số nào |
|---|---|
| Lite có tiết kiệm thời gian không? | Phút thao tác theo loại ticket, tách riêng giờ chờ build hoặc BA. Thời gian quản lý agent quá 10% thì xem lại bước gây tốn công |
| Có sót việc không? | Số việc chặn quá hạn, câu hỏi chưa có người trả lời, ticket thiếu việc tiếp theo |
| Chất lượng có giảm không? | Tỷ lệ phải làm lại, bug mở lại, bug lọt theo mức độ. Không dùng riêng số bug tìm được để đánh giá |
| Đổi model có đáng không? | Token và thời gian tới khi đầu ra được chấp nhận, gồm cả lượt sửa và bàn giao |

Ngưỡng 10% là mức thử nghiệm.

<a id="cap-nhat"></a>
## 9. Cập nhật file này

- Xong một việc thì chuyển từ mục 3 lên mục 2, ghi ngày, kết quả và đã kiểm tới đâu. Chưa kiểm trên việc thật thì ghi rõ.
- Có ý mới thì thêm vào mục 3 hoặc 5 kèm tiêu chí xong.
- Nhận xét từ một lần review thì lưu ở [docs/review](review/README.md), rồi dẫn link từ dòng việc tương ứng.

<a id="ma-cu"></a>
## 10. Tra mã cũ

HANDOFF, cấu hình và các bản lưu còn dùng các mã này.

| Mã | Nội dung | Trạng thái |
|---|---|---|
| Phase 0–1 | Repo chung, đồng bộ skill | Xong |
| 6.1–6.3 | Mẫu ticket, HANDOFF, script tạo hồ sơ | Xong |
| 6.4–6.10 (Phase 2.5) | Danh mục model, cách chọn model và tài liệu, usage, router, benchmark vòng 1 | Xong, benchmark đạt 2/3 mẫu |
| 2.8a–2.8d | Router chịu được log hỏng, runbook theo flow, trách nhiệm bàn giao, nghiệm thu CHSOLD-35 | Xong |
| 6.11–6.16 (Phase 2.7) | Đầu vào từng bước, nhận ticket cũ, chạy riêng bước, báo cáo, retest, điều phối qua chat | Xong, còn thử retest thật |
| 6.17–6.19 (Phase 2.6) | Khóa bộ mẫu, đo model, đổi phân công | 6.17 xong |
| D1, D2 | Bảng đầu ngày, ba mức Lite, Standard, Full | Xong |
| D3 | Hỏi trước khi ghi ra ngoài | Mới làm một phần trên Codex |
| D4 | Mẫu kết quả chung và bằng chứng | Xong script, còn nghiệm thu thật |
| D5, D6 | Smoke và regression, review và rule dùng lại | Chưa làm |
| D7 | Đo token đúng lượt | Mới đo theo phiên |
| Phase 3, 4 | Tự gọi agent, giao diện | Chưa mở |

Thiết kế chi tiết của các mã này nằm trong [bản lưu tài liệu cũ](../_archive/docs/README.md).
