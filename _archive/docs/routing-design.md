> **Bản lưu ngày 24/12/2026, không còn cập nhật.** Nội dung hiện hành ở `docs/ARCHITECTURE.md`. Link bên dưới theo cấu trúc cũ.

# Thiết kế điều phối QC Agents

[Hướng dẫn setup](../QC-AGENT-SETUP-PLAN.md) · [Tiến độ và tiêu chí nghiệm thu](../STATUS.md)

Giữ mã phase và số bước cũ để tra cứu. Thứ tự triển khai theo STATUS. Phần 2.5 bên dưới mô tả bản đã thử ngày 16/12. Khi gặp khác biệt, dùng trạng thái mới nhất trong STATUS.

## Phase 2.8 · Sửa lỗi vận hành và bàn giao

**Đề xuất ngày 18/12/2026.** Ca tái hiện là CHSOLD-35. Dùng bản sao tạm đã lọc dữ liệu khi viết test. Không chạy lại job chỉ để phục hồi hồ sơ.

### 2.8a · Tách lỗi đo lường khỏi điều phối

- Trong [usage-report.py](../scripts/usage-report.py), tách đọc từng dòng và kiểm schema khỏi tổng hợp. Giữ báo cáo kiểm tra nghiêm ngặt để phát hiện sai số. Cho [route-task.py](../scripts/route-task.py) đọc theo chế độ chịu được lỗi dữ liệu. Cảnh báo kèm số dòng và lý do, tránh in nội dung thô.
- Với dòng sai, giữ số liệu hợp lệ để đối soát. Hạn mức bị ảnh hưởng về unknown, nếu không xác định được agent thì áp dụng cho cả ticket. Không suy ra quota còn trống. Giữ chặn khi có bằng chứng hợp lệ quota đã cạn chưa reset. Không che lỗi cấu hình, quyền hoặc runbook.
- Dùng `--append-min` dùng chung validator với `--append`. Nhận ticket, task, run, bước, skill, agent và kết quả. Tự ghi thời gian có múi giờ, provider chưa rõ là unknown, số đo chưa có là null. Cho phép bổ sung số đo có nguồn. Không tự bịa thời gian cho log cũ. Dòng cũ được giữ tại chỗ. Router bỏ qua khi đề xuất. Nếu cần báo cáo nghiêm ngặt, sao lưu và đối chiếu dòng cũ trước khi sửa.
- Kiểm thử JSON hỏng, dòng sáu trường, log trộn, run trùng, mã trùng khác nội dung, quota cạn, số 0 và null. Lệnh ghi tối giản phải tạo dòng đọc lại được bằng báo cáo và router.

### 2.8b · Chọn hợp đồng backend theo flow

Thay điều kiện so mã ticket bằng kiểm tra `work/<TICKET>/backend-runbook.md` hoặc tham chiếu runbook dùng chung đã xác minh. Đồng bộ router, [skill backend](../skills/execute-testcases/SKILL.md), [điều kiện skill](../config/skill-routing.yaml) và tài liệu. Giữ 9432 làm mẫu hồi quy với giới hạn testing riêng.

Kiểm tra nội dung runbook gồm phiên bản, môi trường, flow, case, expected, dữ liệu sở hữu, MCP và quyền, dry run, tác động ghi, đối soát và cleanup. File rỗng hoặc sai phạm vi phải báo thiếu. Phân tích đầu ra offline có thể tiếp tục độc lập. Router chỉ đề xuất. Chạy thật vẫn cần xác nhận theo mục 11.

### 2.8c · Làm rõ trách nhiệm bàn giao

Cập nhật AGENTS.md, template HANDOFF và hướng dẫn ghi log cùng lúc. Mỗi lượt cập nhật hàng tiến độ, phiên bản đầu ra, người thực hiện, kết quả, điểm chờ và bước tiếp. Ưu tiên lưu trong workspace. Nếu nằm ngoài repo, ghi đường dẫn tuyệt đối, phiên bản và khả năng truy cập từ phiên mới. Chỉ ghi hoàn thành khi có bằng chứng.

Ưu tiên agent đang có context đúng phiên bản và đủ quyền. Review chéo dùng phiên độc lập, đọc AC và bản cần review trước khi xem nhận xét cũ. Ghi người viết và phiên review. Thiếu bằng chứng thì để chưa xác minh. Không bắt buộc đổi hãng model.

Trước khi ghi ra ngoài, lưu tham chiếu preview, thời điểm và phạm vi xác nhận. Sau ghi, lưu kết quả đọc lại. Không hồi tố xác nhận từ việc đã ghi thành công.

### 2.8d · Nghiệm thu bằng CHSOLD-35

1. Đối chiếu nhật ký với CHSOLD-v9 trong Downloads và outputs. Kiểm phiên bản trước khi nhập. Liên kết đúng artefact cho 1, 3, 3b, 4, 5a. Xác minh bước 2 đã có TP, được bỏ qua hay còn thiếu. Không suy diễn từ file mẫu.
2. Đối soát các lần chạy theo TC, run, build và nguồn. Tách kết quả mock, fixture và dịch vụ thật. Kiểm bằng chứng ghi Sheet dòng 22–40. Nếu thiếu xác nhận gốc, ghi rõ khoảng trống, không tự ghi lại Sheet.
3. Mở phiên Claude Code mới, chỉ cung cấp mã ticket và yêu cầu bước 7. Dùng template báo cáo hiện có. Phiên nhận phải tìm đúng nguồn, thống kê không trùng, chỉ ra blocker và lưu báo cáo có thể truy vết. Thiếu nguồn thì ghi thiếu, không tự chạy lại.
4. So báo cáo với artefact gốc. Chỉ đóng 2.8 khi phiên nhận tiếp tục được mà không cần lịch sử chat và kiểm thử hồi quy đạt.

## Phase 2.5 – Chọn model và tối ưu token

**Đã chạy benchmark vòng 1 · 16/12/2026. Chưa đạt điều kiện sang Phase 3.** Sau khi có HANDOFF.md, người nhận cần biết nên dùng agent nào, model nào và đọc những file nào để tiếp tục. Phase 2.5 đưa ra đề xuất có lý do. Người dùng chọn và khởi chạy agent. Phase 3 mới tự động gọi CLI.

**Mục tiêu** là giảm tổng token và thời gian trên mỗi đầu việc được QC chấp nhận, đồng thời giữ chất lượng nghiệp vụ. Tính cả chi phí đọc lại context, review, sửa sai và chuyển agent.

### 6.4. Kiểm kê model và công cụ

**Kết quả ngày 16/12/2026** trong [config/models.yaml](../config/models.yaml)

| Agent | ID theo agent | Nguồn và cách đếm |
|---|---:|---|
| Codex | 9 | Cache cục bộ, chỉ lấy `visibility=list`. Xem thời điểm lấy cache ở `cache_at`. |
| Claude Code | 13 | Lệnh điều khiển `initialize` trả 14 lựa chọn. Gộp theo `resolvedModel` vì `default` và `sonnet` cùng trỏ tới `claude-sonnet-5-5`. |
| Antigravity | 20 | `agy models` liệt kê các biến thể suy luận thành ID riêng. |

Claude Code có 3 ID đã lưu `configured_effort`. Trường `efforts` ghi các mức CLI công bố theo từng ID. Haiku 4.5 chưa có thông tin này nên giữ `unknown`. Chưa chạy smoke test, xác minh quyền MCP hay phân cấp năng lực.

**Kiểm kê lại khi đổi tài khoản hoặc cập nhật CLI**

Chạy [scripts/discover-models.py](../scripts/discover-models.py) từ gốc repo với Python 3, Ruby và các CLI đã đăng nhập. Xem danh sách ID thêm, bỏ trước khi lưu.

```bash
python3 scripts/discover-models.py
python3 scripts/discover-models.py --write
```

Script chỉ cập nhật danh mục model và `models_checked_on` khi cả ba nguồn trả về danh sách hợp lệ. Giữ kết quả benchmark của ID còn tồn tại. Khi đổi tài khoản, kiểm tra lại quyền, MCP, phiên bản CLI và `checked_on` riêng. Kiểm tra lại cả smoke test nếu quyền sử dụng thay đổi.

Cập nhật `config/models.yaml` theo từng tài khoản Codex, Claude Code và Antigravity. Với mỗi model, ghi ID thực tế, mức suy luận hỗ trợ, nhóm năng lực, cách chọn qua CLI hoặc giao diện, ngày kiểm tra và nguồn xác minh. Ghi riêng MCP, browser, quyền truy cập và giới hạn môi trường của agent. Phân biệt model được liệt kê với model đã chạy thử. Đánh dấu `unknown` nếu chưa xác minh.

| Cấp | Cách xử lý | Ví dụ QC |
|---|---|---|
| L0 | Script độc lập, không gọi LLM | Đếm dòng, kiểm ID, so schema, xuất CSV |
| L1 | Model nhẹ | Trích thông tin đã rõ, tóm tắt log đã lọc |
| L2 | Model cân bằng | Thiết kế TC, tạo fixture, đọc flow và đối chiếu AC |
| L3 | Model suy luận mạnh | Xử lý mâu thuẫn BA–Dev, logic tính giá, rủi ro dữ liệu và kết luận khó |

L0 là phương thức thực thi. Nếu agent đọc đầu ra script hoặc gọi MCP qua LLM, tính token của lượt đó. Xếp model theo kết quả thử tại mục 6.10, tránh suy đoán từ tên hoặc gói thuê bao.

### 6.5. Quy tắc chọn agent và model

Đã bổ sung [quy tắc chọn agent và model](../rules/model-routing.md) và kiểm tra offline ngày 16/12/2026. Mục 5 trong file ghi kết quả kiểm ID, mô phỏng chuyển L3 và các trường hợp phải dừng. Với mỗi đầu việc, áp dụng theo thứ tự sau.

1. Đọc trạng thái, vướng mắc và đường dẫn phiên bản hiện hành trong `HANDOFF.md`. Xác định thao tác, dữ liệu, quyền và công cụ bắt buộc. Loại các agent thiếu điều kiện. Nếu không có lựa chọn phù hợp, ghi rõ phần bị chặn và việc độc lập vẫn có thể làm.
2. Dùng L0 cho phần có đáp án xác định. Chọn cấp thấp nhất đã đạt chất lượng cho phần còn lại. Dùng L3 ngay nếu sai sót có thể làm chấm sai luồng chính, ảnh hưởng nhiều bản ghi hoặc dẫn đến quyết định release sai.
3. Trong các lựa chọn đủ năng lực, ưu tiên agent đã có context phù hợp, sau đó xét quota ở mục 10 và chi phí bàn giao. Không tự chuyển sang agent khác để vượt giới hạn quyền.
4. Nếu kết quả thiếu căn cứ, chỉ chuyển phần lệch kèm nguồn liên quan lên cấp cao hơn. Nếu thiếu quyết định BA, thiếu build hoặc quyền, ghi `Need Confirm` hoặc `BLOCKED`. Dừng thử lại khi không có thêm bằng chứng. Khi chưa rõ thao tác ghi trước đó đã thành công hay chưa, kiểm tra trạng thái trước khi giao tiếp.
5. Lưu lý do chọn và kết quả thực tế vào nhật ký. Mọi thao tác ghi bên ngoài vẫn áp dụng quy tắc tại mục 11.

### 6.6. Ánh xạ 8 skill QC

Đã đối chiếu [config/skill-routing.yaml](../config/skill-routing.yaml) với 8 skill và danh mục agent ngày 16/12/2026. Áp dụng [quy tắc 6.5](../rules/model-routing.md) cho từng công đoạn. Giữ `model_id: null` đến khi có bằng chứng benchmark ở 6.10.

Đã kiểm tra cấu hình cho bốn tình huống. Kiểm cấu trúc bằng script dùng L0. Tính giá WS/MS cần L3. Codex chỉ dự phòng UI khi đủ điều kiện, thiếu build hoặc quyền ở cả hai agent thì ghi `BLOCKED`. Khi chưa rõ kết quả ghi, phải xác minh bằng thao tác đọc trước khi thử lại. Đây là kiểm tra tĩnh, chưa chạy bộ điều phối 6.9.

| Skill | Agent chính → dự phòng | Cấp mặc định | Khi cần L3 |
|---|---|---|---|
| `review-requirements` | Antigravity → Codex | L1 trích nguồn, L2 đối chiếu | Quyết định BA mâu thuẫn với đặc tả Dev |
| `write-test-plan` | Claude Code → Antigravity | L2 | Nhiều dịch vụ, ranh giới release chưa rõ |
| `write-test-cases` | Antigravity → Codex | L2 | Tính giá WS/MS, chuyển trạng thái phức tạp |
| `review-test-artifacts` | Antigravity → Codex | L0 kiểm cấu trúc, L2 review | Expected sai hoặc bỏ sót AC trọng yếu |
| `test-data-generator` | Codex → Antigravity | L2 sinh, L0 kiểm | Lịch sử hiệu lực, mapping nhiều DB |
| `execute-testcases` | Codex → Antigravity | L0 đối soát, L2 phân tích | Sai giá, sai phiên bản, chưa rõ tác động ghi |
| `test-ui` | Antigravity → Codex | L2 | Kết quả UI và bằng chứng nghiệp vụ mâu thuẫn |
| `generate-jira-bugs` | Codex → Antigravity | L0 kiểm trường, L1 soạn | Chưa rõ ảnh hưởng hoặc nguyên nhân phức tạp |
| `generate-qa-signoff-report` | Antigravity → Codex | L0 đối soát, L2 báo cáo | Bug nghiêm trọng hoặc thiếu coverage trọng yếu |

Chỉ dùng Claude Code cho test plan và chiến lược ở bước 2. Antigravity có thể dùng model Claude ở mọi bước được giao. Ưu tiên Gemini trên Antigravity cho yêu cầu, TC, review độc lập, UI và báo cáo. Codex phụ trách dữ liệu, backend và bug.

Kiểm tra lại công cụ trước mỗi lần chuyển. Với UI cần trình duyệt và phiên đúng vai trò. Với backend cần đúng MCP và hợp đồng chạy của flow. Khi review chéo, ưu tiên phiên độc lập với người viết.

### 6.7. Chọn context vừa đủ

Đã bổ sung [quy tắc chọn context](../rules/context-policy.md) cho 8 skill và báo cáo cuối. Ngày 16/12/2026 đã đối chiếu 5 liên kết của YNMPECA-9513 và kiểm tra SHA-256 trên bản sao tạm của TC v2. Phát hiện được thay đổi nội dung dù giữ nguyên tên file. Bắt đầu từ phần “Tiếp tục từ đây”, hàng tiến độ liên quan và lần bàn giao gần nhất. Ưu tiên liên kết phiên bản hiện hành, kể cả khi tên khác file mẫu.

| Công việc | Đọc trước | Mở rộng khi cần |
|---|---|---|
| Rà yêu cầu | Ticket, AC, phạm vi và quyết định | Phiên bản FRD, technical spec, lịch sử sửa đổi |
| Viết TP/TC | Context, rule đã chốt, TP hiện hành nếu có | Đoạn nguồn liên quan đến từng nhánh |
| Review độc lập | AC gốc và TP/TC đang dùng | Quyết định BA, ghi chú review cũ sau lượt độc lập |
| Tạo data, chạy test | TC được chọn, fixture, expected, runbook | Schema, query và log theo ID hoặc thời gian |
| Log bug và báo cáo | Expected, actual, evidence, tập case đã chạy | Nguồn gốc của sai lệch và rủi ro chưa giải quyết |

Khi tài liệu dài hoặc dùng lại nhiều lần, tạo theo nhu cầu trong `work/<TICKET>/context/` các file `source-index.json`, `business-rules.md`, `technical-flow.md`, `decisions.md` và `glossary.md`. Chỉ mục ghi nguồn, phiên bản, mục và rule liên quan. Khi nguồn thay đổi, kiểm lại phần bị ảnh hưởng trước khi dùng bản tóm tắt.

### 6.8. Đo token và quota

Đã bổ sung [chính sách quota](../config/quota-policy.yaml) theo mục 10, nhật ký cục bộ `work/<TICKET>/usage-log.jsonl` và [script báo cáo](../scripts/usage-report.py). Xem [cách ghi và đọc số đo](../rules/usage.md). Báo cáo dùng số liệu được nhập, chưa tự lấy quota từ tài khoản. Mỗi lượt ghi thời gian, mã lượt và bước, skill, agent, model đề xuất và thực tế, cấp suy luận, token vào/ra/cache nếu có, thời lượng, kết quả QC, lý do chuyển và nguồn số đo quota.

- Dùng `null` khi chưa có số đo. Ghi rõ cửa sổ quota, thời điểm đo và thời điểm reset nếu biết. Không quy đổi phần trăm quota thành token.
- Gộp theo mã công việc, loại lượt trùng và tính cả lượt thất bại. Tách số liệu theo nhà cung cấp khi cách đếm khác nhau. Không cộng cache hai lần.
- Chỉ lưu metadata đã lọc. Để log ngoài Git, không ghi prompt, token đăng nhập hoặc dữ liệu khách hàng.

### 6.9. Script đề xuất cách chạy

Đã triển khai [scripts/route-task.py](../scripts/route-task.py) và [kiểm thử điều phối](../tests/test_route_task.py). Chạy từ gốc repo bằng Python 3.10+ trên macOS/Linux với PyYAML hoặc Ruby. Script chỉ đọc file cục bộ và in JSON. Lệnh sau đề xuất cách viết lại TC trong hồ sơ YNMPECA-9513.

```bash
python3 scripts/route-task.py --ticket YNMPECA-9513 --skill write-test-cases --complexity high
```

Ví dụ đầu ra khi chưa xác minh model cụ thể trên máy.

```yaml
status: NEEDS_VERIFICATION
recommended_agent: antigravity
model_tier: L3
model_id: null
reason: "Agent chính theo skill. Độ phức tạp cao → L3."
fallback_agent: codex
context_files:
  - HANDOFF.md
  - requirements-01/00-context.md
  - requirements-01/00-need-confirm.csv
  - 01-test-plan-v2.md
  - 02-test-cases-v2.md
  - acceptance/sources.md
missing: ["Xác minh model L3 khả dụng và đạt benchmark trước khi chạy."]
```

Đường dẫn tính từ thư mục ticket. Kiểm tra file có thật và báo rõ nếu tác vụ yêu cầu khác bước hiện tại. Với YNMPECA-9513, bước 5b thiếu build và quyền đăng nhập phải trả về `BLOCKED` dù còn nhiều quota. Script chỉ đề xuất, không tự gọi agent hay ghi vào các hệ thống ngoài.

**Cách kiểm tra đề xuất**

```bash
# UI bị chặn trong HANDOFF của 9513
python3 scripts/route-task.py --ticket YNMPECA-9513 --skill test-ui

# Mô phỏng Antigravity hết quota, Codex đã dùng 40%
python3 scripts/route-task.py --ticket YNMPECA-9513 --skill write-test-cases --complexity high --quota antigravity=100 --quota codex=40

# Kiểm tra cấu trúc độc lập
python3 scripts/route-task.py --ticket YNMPECA-9513 --skill review-test-artifacts --stage check_structure
```

- Xem tên công đoạn `--stage` và mã `--risk` trong [skill-routing.yaml](../config/skill-routing.yaml). Rủi ro chỉ định hoặc `--complexity high` yêu cầu L3. Không tự suy ra nghiệp vụ từ nội dung ticket.
- Script đọc quota trong usage-log của ticket. `--quota AGENT=PERCENT` thay số liệu của agent cho lần đề xuất này. Nếu có nhiều cửa sổ, nhập từng cửa sổ và dùng mức đã dùng cao nhất. Xác minh độ mới và hạn mức dùng chung trước khi chuyển.
- Dùng `--exclude AGENT` để loại phiên không khả dụng. Khai báo từng MCP cần dùng bằng `--require-mcp SERVER`. Chỉ thêm `--verified-mcp AGENT=SERVER` khi đã kiểm tra quyền thực tế. Backend cần MCP theo flow. Khi chạy UI, chỉ thêm `--environment testing` hoặc `--environment staging`, `--build-ready` và `--browser AGENT` khi đã xác minh build và phiên đúng vai trò. Các cờ không xóa trạng thái ⛔ trong HANDOFF.
- `BLOCKED` yêu cầu xem missing và excluded. `SCRIPT_ONLY` dành cho L0. `NEEDS_VERIFICATION` chỉ đề xuất agent và cấp. `RECOMMENDED` có ID khi danh mục ghi đúng tier và smoke_test là `passed`. Đọc warnings và checks trước khi quyết định. Mọi trạng thái đều không tự thực thi.

### 6.10. Benchmark và quyết định chuyển Phase 3

Xem [báo cáo benchmark vòng 1](../benchmark-report.md). Hai cách cùng đạt 2/3 mẫu. Cần bổ sung kiểm routing 9508 và đo lại trước khi áp dụng rộng. Chạy cùng đầu vào và phiên bản nguồn ở hai chế độ, một lượt theo cách hiện tại và một lượt theo đề xuất. Dùng phiên mới cho mỗi lượt và cùng đáp án QC để đối chiếu.

| Mẫu | Kết quả cần giữ |
|---|---|
| 9513 · Dynamic Field | Phân biệt trần 5.000 và 10.000 theo vai trò, ghi đúng 5 case UI bị chặn |
| 08-F01 · Mobile Price | Phân biệt xử lý lại cùng dữ liệu với thoát sớm khi DONE, giữ assertion khi gộp case |
| 9508 · Voucher | Tách routing voucher và variation, chỉ rõ phần chưa đủ căn cứ để kết luận dữ liệu cuối |

Đo token và thời gian trên mỗi đầu việc được chấp nhận, số lần phải làm lại, số lần chuyển model và lỗi quan trọng bị bỏ sót. So sánh theo cùng loại công việc. Chỉ áp dụng rộng nếu không phát sinh lỗi nghiêm trọng, không giảm chất lượng và có lợi ích đo được về token hoặc thời gian. Nếu thiếu số liệu, ghi rõ phần chưa thể kết luận.

---

## Phase 2.7 Chạy từng bước theo nhu cầu

Sau khi nghiệm thu 2.8, đã triển khai 6.11–6.16. Bốn chế độ dưới đây mô tả đích thiết kế; retest và nhận diện yêu cầu qua chat chưa nghiệm thu.

| Chế độ | Khi sử dụng | Điểm dừng |
|---|---|---|
| Full Pipeline | Ticket mới, cần đi từ requirement đến báo cáo | Bước cuối đã yêu cầu hoặc khi cần xác nhận |
| Resume | Tiếp tục từ HANDOFF hiện hành | Hoàn tất phạm vi được giao |
| Standalone | Chỉ làm một bước hoặc một khoảng bước đã chỉ định | Dừng ở bước cuối đã chọn, không tự chạy bước kế tiếp |
| Retest | Kiểm lại tập case của lần chạy trước trên build đã chọn | Lưu lần chạy mới và bảng đối chiếu |

### 6.11. Khai báo đầu vào của từng bước

[Cấu hình bước QC](../config/step-dependencies.yaml) khai báo mã bước, skill, đầu vào bắt buộc, đầu vào tùy chọn, nguồn thay thế, quyền và đầu ra. Đọc `sources` như các lựa chọn thay thế. Mỗi mục trong `required` cần một nguồn hợp lệ theo `check`. Quyền trong `conditional_access` chỉ áp dụng theo nguồn hay thao tác được chọn. Bước 7 dùng skill báo cáo 6.14. Router đã đọc cấu hình từ 6.13. Kiểm tra nội dung thực tế, kể cả khi file mẫu đã tồn tại. Chỉ yêu cầu bổ sung phần còn thiếu. Phân biệt bước ngoài phạm vi với bước đã hoàn thành.

| Bước | Đầu vào tối thiểu | Đầu ra dự kiến trong thư mục ticket |
|---|---|---|
| 1 · Rà yêu cầu | Ticket hoặc spec và phạm vi | Context, AC, Need Confirm |
| 2 · Viết TP | Yêu cầu, phạm vi và rule đã chốt | Test plan |
| 3 · Viết TC | AC và business rules, TP nếu có | TC kèm expected |
| 3b · Review | TP hoặc TC hiện có và AC để đối chiếu | Findings, coverage và giới hạn review |
| 4 · Tạo data | TC, schema và hợp đồng dữ liệu | Fixture tổng hợp, hướng dẫn xác minh |
| 5a · Backend | TC, expected, dữ liệu, môi trường, runbook, MCP đúng flow | Kết quả backend và evidence theo run |
| 5b · UI | TC, expected, dữ liệu, URL/build, browser, phiên đúng role | Kết quả UI và evidence theo run |
| 6 · Bug | Actual, expected, evidence, task Jira cùng project | Bản nháp và kết quả kiểm tra trùng |
| 7 · Report | Phạm vi, run và kết quả thực thi, bug nếu có | Báo cáo Markdown kèm giới hạn dữ liệu |

### 6.12. Tiếp nhận ticket đang làm dở

Dùng [skill tiếp nhận ticket](../skills/import-existing-ticket/SKILL.md) và [CLI ghi nhận](../scripts/import-ticket-source.py). CLI nhận metadata từ stdin sau khi agent đã đọc và xác minh nguồn. Nhận mã ticket, link Jira, Wiki, Sheet kèm tab và vùng dữ liệu, hoặc file local. Dùng MCP đã cấu hình để đọc nguồn ngoài. Chỉ khởi tạo workspace khi chưa có. Ghi nguồn, phiên bản, thời điểm, mapping cột, ID case và run vào `context/source-index.json` theo mục 6.7.

Khi nhập lại, so phiên bản và báo ID trùng hoặc mâu thuẫn trước khi tổng hợp. Giữ nguyên bản cũ và các nhánh độc lập. Ghi vào HANDOFF phần đã có bằng chứng, phần ngoài phạm vi và phần còn chờ. Không tự đánh dấu các bước trước là đạt.

### 6.13. Mở rộng route-task.py

Đã triển khai trong [route-task.py](../scripts/route-task.py). Lệnh cũ dùng riêng `--skill` giữ cách đọc HANDOFF ở 6.9. Dùng `--step` để kiểm đầu vào theo cấu hình 6.11.

```bash
python3 scripts/route-task.py --ticket QA-1 --step 7 --run RUN-02
python3 scripts/route-task.py --ticket QA-1 --step 5b --environment staging --build B2 --build-ready --browser antigravity --input test_data=fixture-v2
python3 scripts/route-task.py --ticket QA-1 --step 5a --environment testing --verified-mcp codex=mysql_testing --verified-mcp codex=clickhouse_testing --input test_data=fixture-v2
python3 scripts/route-task.py --ticket QA-1 --mode standalone --start-step 3 --end-step 4
```

- Chọn standalone, full, resume hoặc retest bằng `--mode`. Resume đọc bước từ dòng Việc tiếp theo. Khoảng bước đánh giá từng bước theo dữ liệu hiện có. Retest cần `--run` gốc và mặc định lọc FAIL, BLOCKED.
- Dùng `--source` lặp lại với ID đã nhập để giới hạn nguồn. Vai trò test_cases, execution, fixture tương ứng cases, results, test_data. Các vai trò khác dùng khóa required của bước. Với bảng TC, mapping cột sang expected nếu có. Bổ sung trường đã xác minh qua `--input key=value`. Dùng `--input independent_review_session=verified` khi đã có phiên review riêng.
- Các cờ `--case-id`, `--priority`, `--status` có thể lặp. Bộ lọc dùng records đã nhập. Build của retest là build đích. Với báo cáo, build lọc bản ghi kết quả. Thiếu metadata thì kiểm lại nguồn. Dùng `--need-confirm` kèm câu hỏi nếu cần quyết định nghiệp vụ.
- Nguồn local được kiểm SHA-256. Nguồn ngoài cần kiểm lại bằng MCP và khai báo `--verified-mcp AGENT=SERVER`. Script chỉ đọc chỉ mục, không tự mở Sheet. Đọc checks để xác minh nội dung trước khi thao tác. Báo cáo dùng Antigravity và dự phòng Codex theo phân vai bước 7.

Phạm vi gồm lựa chọn chế độ, bước bắt đầu và kết thúc, nguồn đầu vào, run, build và bộ lọc ID, priority, trạng thái. Giữ tương thích với lệnh mục 6.9. Cho phép bước 7 và nguồn đã xác minh ở 6.12 thay thế file local tương ứng. Chỉ kiểm điều kiện cho thao tác được yêu cầu. Khi chỉ lập báo cáo từ kết quả có sẵn, không yêu cầu browser, build đang chạy hoặc quyền seed.

Trả về phạm vi, dữ liệu đã nhận, phần thiếu, agent, cấp model, dự phòng, context và lý do dừng. Phân biệt thiếu quyết định nghiệp vụ với thiếu quyền hoặc build. Giữ chế độ chỉ đề xuất. Với 5a, đọc hợp đồng theo [runbook backend](backend-runbook.md). Mẫu 9432 tiếp tục dùng testing. Ticket khác cần xác minh flow trước khi chạy.

### 6.14. Đã triển khai · Tạo báo cáo QA độc lập

Đã tạo [skill](../skills/generate-qa-signoff-report/SKILL.md) và script đối soát CSV. Nhận execution từ Sheet, CSV hoặc file kết quả, kèm Jira/JQL nếu có. Chốt tập case trong scope và run trước khi đếm. Đối soát theo ID, role và biến thể, tránh cộng trùng các lần retest. Giữ riêng trạng thái chưa rõ và case thiếu kết quả.

Quy ước đề xuất cho lần triển khai đầu tiên, cần ghi rõ mẫu số trong báo cáo.

- Pass rate = PASS / (PASS + FAIL). Chỉ quy BUG về FAIL khi mapping nguồn xác nhận.
- Execution rate = (PASS + FAIL) / tổng case trong phạm vi. Báo riêng BLOCKED và NOT RUN. Mẫu số bằng 0 hoặc chưa xác định thì hiển thị N/A.
- Ghi bug mở theo severity, coverage gap, rủi ro, bằng chứng và đề xuất Go/No-Go hoặc chưa đủ căn cứ. Thiếu quyền đọc Jira thì ghi chưa xác minh số bug.

Lưu `04-results.md` hoặc phiên bản kế tiếp và cập nhật HANDOFF. Không chạy lại TC, tạo bug hoặc gửi báo cáo ra ngoài khi chỉ yêu cầu report.

### 6.15. Đã triển khai · Retest theo lần chạy

Tạo `skills/retest-failed-cases/SKILL.md`. Chọn run gốc, build đích và bộ lọc. Mặc định đề xuất FAIL và BLOCKED, kiểm tra lại điều kiện mở chặn trước khi thực thi. Nếu không có case phù hợp, trả danh sách rỗng và dừng. Tách UI và backend, áp dụng điều kiện 5a/5b cùng quy tắc xác nhận mục 11.

Lưu kết quả và evidence vào `runs/<RUN_ID>/` mới, giữ liên kết tới run gốc. Đối chiếu trạng thái trước và sau theo ID, vai trò và biến thể. Ghi riêng case còn bị chặn và case chưa thể so do thay đổi expected.

### 6.16. Đã triển khai · Nhận yêu cầu bằng chat và nghiệm thu

Tạo `skills/qc-pipeline/SKILL.md` để nhận diện chế độ, kiểm tra workspace, đọc HANDOFF, chọn nguồn và gọi script đề xuất. Hiển thị bước sẽ làm, bước bỏ qua, blocker, agent, model nếu đã xác minh và prompt bàn giao. Nếu người dùng chỉ yêu cầu một bước, kết thúc sau khi lưu đầu ra và cập nhật HANDOFF, usage log. Không tự gọi CLI agent khác. Mọi thao tác ghi bên ngoài vẫn theo mục 11.

Kiểm thử trên workspace tạm với nguồn giả lập. Xác minh file cũ không đổi, không gọi bước ngoài phạm vi và lệnh cũ vẫn chạy. Các ví dụ chat ở mục 9 của kế hoạch setup là tiêu chí nghiệm thu.

---

## Phase 2.6 Đánh giá và chọn model

**Đã chốt bộ mẫu 6.17. Chờ số đo thực trong 1–2 tuần cho 6.18.** Dùng [kết quả vòng 1](../benchmark-report.md) làm mốc. Giữ nguyên dữ liệu gốc để đối chiếu.

### 6.17. Hoàn thiện đáp án và bộ mẫu

Bổ sung hai phép kiểm routing riêng cho voucher và variation của 9508, kèm đối chứng không đi nhầm nhánh, quy tắc fan-out và giới hạn kết luận dữ liệu cuối. Giữ kiểm tra trần theo role của 9513 và assertion PIW, DONE, version của 08-F01. Thêm mẫu report-only và retest từ 2.7. Lưu bộ mẫu đã lọc dữ liệu, phiên bản và đáp án chấm độc lập trong `benchmarks/phase-2.6/`.

### 6.18. Đo model và mức suy luận

Chỉ đo Claude Code cho lập kế hoạch và chiến lược. Chọn ứng viên L1–L3 của Codex và Antigravity theo danh mục khả dụng. So với cách hiện tại trên cùng đầu vào, phiên bản nguồn, prompt, quyền, công cụ và chế độ CLI trong từng cặp. Chỉ thay một yếu tố mỗi lần. Dùng phiên mới, lặp lại và ghi số lượt, ID thực tế, effort, lỗi, token, thời gian và chi phí sửa tới khi đạt. Tách theo nhà cung cấp, ghi rõ dữ liệu thiếu và giới hạn quota.

### 6.19. Hiệu chỉnh và quyết định triển khai

Lưu báo cáo so sánh trong `benchmarks/phase-2.6/benchmark-report.md`. Chọn mức thấp nhất đã đạt theo từng công đoạn. Chỉ cập nhật danh mục, ánh xạ và kiểm thử routing khi có bằng chứng. Giữ `model_id: null` nếu chưa đủ dữ liệu. Không suy rộng một kết quả cho mọi skill. Đánh giá lại các tiêu chí 6.10 trước khi chuyển Phase 3.
