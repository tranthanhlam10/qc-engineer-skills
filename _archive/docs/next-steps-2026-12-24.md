> **Bản lưu ngày 24/12/2026, không còn cập nhật.** Nội dung hiện hành ở `docs/ROADMAP.md`. Link bên dưới theo cấu trúc cũ.

# Định hướng bộ QC Skills theo sáu tiêu chí

Ngày 24/12/2026. Phạm vi chỉ gồm repo này. Tiến độ chính thức vẫn theo [STATUS.md](../STATUS.md).

**Việc đáng làm nhất là mỗi bước QC dùng một phiên mới.** Trong 7 ngày qua, ba phiên dài nhất chiếm 79% của 311 triệu token input, vì mỗi lượt gọi phải đọc lại cả phiên. Tách mỗi bước ra một phiên ước tính giảm khoảng 60% token input. Phần lớn là cache, nên quota thực tế có thể giảm ít hơn. Số đo lấy bằng [session-usage.py](../scripts/session-usage.py).

## 1. Sáu tiêu chí

| Tiêu chí | Đã có trong QC Skills | Làm tiếp |
|---|---|---|
| Chạy nhanh | Lite và Standard bỏ bớt bước. Backend 5a và UI 5b tách riêng | Chạy 5a và 5b cùng lúc ở hai phiên, mỗi phiên mở bằng `brief.py` |
| Model đúng vai trò | [Bảng phân công](qc-model-matrix.md), `brief.py` nhắc agent và model lúc mở phiên | Đo theo mục 6.18 rồi chốt bảng. Hiện 75% token dùng model ngoài bảng |
| Token tối ưu | Quy tắc mỗi bước một phiên mới trong [AGENTS.md](../AGENTS.md) | Đo lại sau một tuần bằng `session-usage.py` |
| Dùng script khi có thể | Script cho bảng đầu ngày, chọn bước, mở phiên, ghi và nhập kết quả, retest và báo cáo. Báo cáo nhận thẳng file TC | Rà các bước còn phải gõ tay khi nghiệm thu trên ticket thật |
| Dễ mở rộng | Bước, model, đầu vào và luật phân loại lỗi nằm trong file riêng | Xem mục 4 |
| Công cụ test hiện đại | Nhập được kết quả dạng Allure và JUnit XML | Thêm theo từng skill, xem mục 3 |

## 2. Làm tiếp, theo thứ tự

1. **Nghiệm thu trên việc thật.** Chạy một bug Lite, một feature Standard và một lượt retest theo danh sách ở STATUS.md. Đây là cách trực tiếp nhất để biết sáu tiêu chí có tốt lên không.
2. **D3, hỏi trước khi ghi.** Viết quy tắc và bộ thử trong repo này, chi tiết ở mục 5. Phần sửa cấu hình của từng agent chỉ làm khi bạn xác nhận.
3. **D4, một mẫu kết quả chung.** Đã làm xong phần script ngày 24/12. Backend, UI và retest ghi chung `results.csv`, PASS phải kèm bằng chứng, báo cáo lấy thẳng từ đó. Xem [cách dùng](RUN-WORKFLOW.md#ket-qua). Còn nghiệm thu trên ticket thật.
4. **6.18, chốt model.** So từng cặp model trên năm mẫu đã khóa ở [benchmark 2.6](../benchmarks/phase-2.6/benchmark-report.md).
5. **D5, D6 và skill mới.** Chọn theo nhu cầu, công cụ gợi ý ở mục 3.

## 3. Công cụ test hiện đại, gắn vào skill nào

| Skill | Công cụ | Bắt đầu khi |
|---|---|---|
| `test-ui`, đang có | [Aria snapshot](https://playwright.dev/docs/aria-snapshots) của Playwright. Lưu vùng giao diện dạng chữ để so với expected, giảm PASS giả | Mẫu kết quả chung đã sẵn sàng, làm khi nghiệm thu UI |
| `generate-automation-tests`, trong [lộ trình](../QC-SKILLS-ROADMAP.md) | [Test agents](https://playwright.dev/docs/test-agents) của Playwright | Bạn chọn repo đích |
| `test-api`, trong lộ trình | [Schemathesis](https://schemathesis.readthedocs.io/en/stable/reference/cli/) | Có file OpenAPI và endpoint testing |
| `test-performance-smoke`, trong lộ trình | [k6](https://grafana.com/docs/k6/latest/results-output/end-of-test/custom-summary/) | Có ngưỡng và môi trường được phép tải |
| Đo model 6.18 | [promptfoo](https://www.promptfoo.dev/docs/guides/evaluate-coding-agents/) | Khi làm 6.18 |

Đây mới là đề xuất dựa trên tài liệu của từng công cụ, chưa chạy thử trong QC Skills.

## 4. Muốn mở rộng thì sửa ở đâu

| Muốn thêm | Sửa |
|---|---|
| Skill | Một thư mục trong `skills/`, rồi chạy `bash scripts/sync.sh` |
| Model cho từng bước | [Bảng phân công](qc-model-matrix.md), `brief.py` đọc trực tiếp từ đây |
| Bước của pipeline | `STEPS` trong `route-task.py` và [step-dependencies.yaml](../config/step-dependencies.yaml) |
| Luật phân loại lỗi | [failure-rules.yaml](../config/failure-rules.yaml) |
| Agent vào bảng đo token | Một hàm đọc và một dòng `SOURCES` trong `session-usage.py` |
| Định dạng kết quả test | Một hàm đọc và một dòng `READERS` trong `import-results.py` |
| Cột hoặc luật của mẫu kết quả chung | `qc_results.py`, các script ghi, retest và báo cáo dùng chung file này |

## 5. Chi tiết D3

| Agent | Hiện trạng ngày 24/12 | Dự kiến |
|---|---|---|
| Codex | Ba công cụ ghi Confluence (tạo trang, sửa mục, tải file lên) và công cụ ghi Google Sheets của connector Google Drive đã đổi sang `prompt`, hỏi lại ở mỗi lần gọi. MCP khác để mặc định `auto`, hỏi hay không tùy khai báo của từng công cụ | Đặt `default_tools_approval_mode = "writes"` cho từng MCP. Công cụ nào không khai báo chỉ đọc thì phải hỏi, kể cả công cụ thêm sau này |
| Claude Code | Chưa có luật quyền nào cho công cụ ghi | Thêm luật `ask` |
| Antigravity | Chưa có hook kiểm soát ghi | Thêm hook trả về `force_ask`. Hook lỗi hoặc quá giờ thì công cụ vẫn chạy, nên DB vẫn cần quyền chỉ đọc |

Ba đường ghi không nhận ra được bằng tên công cụ nên phải xử lý riêng: `execute_sql` của MySQL testing dùng cho cả đọc và ghi, script tạo bug Jira chạy qua lệnh shell, và thao tác bấm trong trình duyệt.

**Xong khi** thử bằng công cụ giả lập trên cả ba agent: đọc vẫn chạy, ghi phải hỏi, đổi đích phải hỏi lại, quá giờ thì kiểm tra trước khi thử lại.

Codex chạy ở chế độ toàn quyền không hỏi thì các mức duyệt trên không có tác dụng.

Căn cứ: Codex [cấu hình MCP](https://learn.chatgpt.com/docs/extend/mcp.md?surface=cli) và [mã nguồn bản 0.179.0](https://github.com/openai/codex/blob/rust-v0.179.0/codex-rs/core/src/mcp_tool_call.rs) · Claude Code [chế độ quyền](https://code.claude.com/docs/en/permission-modes.md) · Antigravity [hook](https://antigravity.google/docs/hooks/)

## 6. Cần bạn quyết định

Phần còn lại của D3 đều sửa cấu hình agent nên cần bạn xác nhận từng phần:

1. Codex: đặt `writes` cho các MCP còn lại.
2. Claude Code: thêm luật `ask` cho công cụ ghi.
3. Antigravity: thêm hook hỏi trước khi ghi.
