# Kiến trúc bộ QC Skills

Cập nhật 24/12/2026 · [README](../README.md) · [Roadmap](ROADMAP.md) · [Review](review/README.md)

Tài liệu này giải thích repo gồm những phần nào, một ticket đi qua các phần đó ra sao và vì sao làm như vậy. Cách chạy hằng ngày nằm ở README. Việc đã làm và sắp làm nằm ở Roadmap.

[1. Bức tranh chung](#tong-quan) · [2. Thư mục](#thu-muc) · [3. Một ticket đi thế nào](#luong) · [4. Các rule](#rules) · [5. 12 skill](#skills) · [6. Chọn agent và model](#router) · [7. Kết quả và bằng chứng](#ket-qua) · [8. Script và cấu hình](#script) · [9. MCP và tài khoản](#mcp) · [10. Muốn mở rộng](#mo-rong) · [11. Kiểm tra repo](#kiem-tra) · [12. Giới hạn](#gioi-han)

<a id="tong-quan"></a>
## 1. Bức tranh chung

Repo là nguồn chung cho ba agent. **Skill** dạy agent cách làm từng bước QC. **Rule** quy định điều được phép làm, cách chọn tài liệu và chọn model. **Script** làm phần có đáp án cố định như đếm, so sánh, tổng hợp. Bạn chọn bước, mở phiên và duyệt mọi thao tác ghi ra ngoài.

```text
                 Bạn giao việc, mở phiên, duyệt thao tác ghi
                                      │
          ┌───────────────────────────┼───────────────────────────┐
     Antigravity                 Claude Code                    Codex
  yêu cầu, test case,             test plan,               dữ liệu test,
  review, UI, báo cáo             chiến lược               backend, bug
          └───────────────────────────┼───────────────────────────┘
                                      │ cùng đọc
         ┌─────────────────┬──────────┴──────┬─────────────────┐
     AGENTS.md           rules/           skills/          scripts/
   quy tắc chung      chọn nguồn,        cách làm       việc có đáp án
                      chọn model         từng bước          cố định
         └─────────────────┴──────────┬──────┴─────────────────┘
                                      │
                    work/<TICKET>/ trên máy, ngoài Git
              HANDOFF, test case, dữ liệu, kết quả, báo cáo
                                      │ qua MCP, muốn ghi phải duyệt
            Jira · Confluence · Google Sheets · DB · Airflow
```

| Cách làm | Vì sao |
|---|---|
| Skill viết một lần, ba agent dùng chung qua liên kết | Sửa một chỗ là cả ba agent nhận, không bị lệch bản |
| Mỗi bước một phiên mới, bàn giao bằng HANDOFF | Mỗi lượt gọi model phải đọc lại cả phiên. Đo 7 ngày tới sáng 24/12/2026, ba phiên dài nhất chiếm 79% token |
| Việc có đáp án cố định thì dùng script | Không tốn token và lần nào cũng ra cùng kết quả |
| PASS phải có file bằng chứng và trả lời đủ từng ý | Ở SHDIY-9680, bộ test tự động từng chấm PASS năm case dù chỉ kiểm một phần expected |
| Router chỉ đề xuất, không tự gọi agent | Chưa đủ số đo để tin vào việc tự chuyển agent |
| Ghi ra ngoài phải xem trước và chờ duyệt | Jira, Sheet và DB là dữ liệu chung, ghi sai khó thu hồi |
| Hồ sơ ticket nằm ngoài Git | Hồ sơ có thông tin dự án, repo thì được đưa lên remote |

<a id="thu-muc"></a>
## 2. Thư mục

| Đường dẫn | Chứa gì |
|---|---|
| [AGENTS.md](../AGENTS.md) | Quy tắc chung, cả ba agent tự đọc khi mở phiên. `CLAUDE.md` nhập file này, `GEMINI.md` là liên kết tới file này |
| [skills/](../skills/) | 12 skill, mỗi skill một thư mục có `SKILL.md` |
| [rules/](../rules/) | Quy tắc chi tiết, agent chỉ mở khi cần |
| [scripts/](../scripts/) | Script dùng chung cho mọi bước |
| [config/](../config/) | Danh mục model, phân công skill, đầu vào từng bước, ngưỡng quota, luật phân loại lỗi |
| [templates/](../templates/) | Mẫu hồ sơ ticket và mẫu Lite |
| [tests/](../tests/) | Test của script, chạy trên dữ liệu giả |
| [benchmarks/](../benchmarks/) | Bộ mẫu để so model, kèm đáp án và cách đo |
| [mcp/](../mcp/) | Danh sách server đã bỏ thông tin đăng nhập |
| `docs/` | Kiến trúc, roadmap và các lần review |
| [_archive/](../_archive/) | Bản lưu skill, plugin và tài liệu cũ, không còn cập nhật |
| `work/<TICKET>/` | Hồ sơ từng ticket trên máy, ngoài Git |

<a id="luong"></a>
## 3. Một ticket đi thế nào

### Chín bước

| Bước | Skill | Agent chính → dự phòng | Phải có trước | Đầu ra trong hồ sơ ticket |
|---|---|---|---|---|
| 1 · Rà yêu cầu | review-requirements | Antigravity → Codex | Ticket hoặc spec, phạm vi | `00-context.md`, `00-need-confirm.csv` |
| 2 · Test plan | write-test-plan | Claude Code → Antigravity | Yêu cầu, phạm vi, rule đã chốt | `01-test-plan.md` |
| 3 · Test case | write-test-cases | Antigravity → Codex | AC, rule nghiệp vụ | `02-test-cases.md` hoặc Google Sheet |
| 3b · Review test case | review-test-artifacts | Antigravity → Codex, phiên độc lập | Test plan hoặc test case, AC | `02-review.md`, `02-findings.csv`, `02-coverage.csv` |
| 4 · Dữ liệu test | test-data-generator | Codex → Antigravity | Test case, schema, quy ước dữ liệu | `03-data/` |
| 5a · Chạy backend | execute-testcases | Codex → Antigravity | Test case, expected, dữ liệu, môi trường, runbook, MCP đúng luồng | `runs/<RUN>/`, `04-results-backend.md` |
| 5b · Chạy UI | test-ui | Antigravity → Codex | Test case, expected, dữ liệu, URL và build, trình duyệt, tài khoản đúng role | `runs/<RUN>/`, `04-results-ui.md` |
| 6 · Log bug | generate-jira-bugs | Codex → Antigravity | Actual, expected, bằng chứng, task Jira cùng project | `05-bugs.md` |
| 7 · Báo cáo | generate-qa-signoff-report | Antigravity → Codex | Phạm vi, lượt chạy và kết quả | `04-results.md` kèm `.csv` |

Bước 5a và 5b độc lập, bên này bị chặn thì bên kia vẫn chạy. Đầu vào bắt buộc của từng bước khai báo trong [step-dependencies.yaml](../config/step-dependencies.yaml). File còn là mẫu trống thì tính là chưa có.

Ba skill nằm ngoài chín bước. `qc-pipeline` điều phối và `import-existing-ticket` nhận ticket đang làm dở, cả hai mặc định dùng Antigravity. `retest-failed-cases` kiểm lại lượt cũ, dùng agent của 5a hoặc 5b.

Làm nhiều ticket thì chạy so le để không agent nào phải chờ. Ví dụ Claude Code lập test plan cho ticket A trong lúc Codex chạy backend ticket B và Antigravity đọc yêu cầu ticket C.

### Mức Lite, Standard, Full

Mức quyết định **làm kỹ tới đâu**. Chọn theo rủi ro, không theo số dòng code thay đổi.

| Mức | Dùng khi | Các bước | Đầu ra tối thiểu |
|---|---|---|---|
| Lite | Bug riêng lẻ, biết cách tái hiện, expected rõ | Một nhánh 5a hoặc 5b | Kết quả trong `runs/` và một dòng tổng hợp ở HANDOFF |
| Standard | Feature phạm vi rõ, ít phụ thuộc, chiến lược đã biết | Bỏ bước 2 và 3b, vẫn làm riêng được khi cần | AC nối với test case, kết quả và phần còn thiếu |
| Full | Giá, giới hạn theo role, phân quyền, migration, nhiều dịch vụ, release quan trọng | Đủ chín bước | Kế hoạch, review độc lập, bằng chứng từng nhánh, rủi ro và đề xuất release |

Đang làm Lite hoặc Standard mà thấy rủi ro cao thì giữ bằng chứng, ghi mức mới cùng lý do vào HANDOFF rồi bổ sung phần còn thiếu.

### Bốn chế độ chạy

Chế độ quyết định **làm phần nào**, dùng được với mọi mức.

| Chế độ | Dùng khi | Dừng ở |
|---|---|---|
| `full` | Ticket mới, đi từ đầu | Bước 7 hoặc bước bạn chọn |
| `resume` | Làm tiếp việc dở | Bước ghi ở dòng Việc tiếp theo trong HANDOFF |
| `standalone` | Chỉ làm một bước hoặc một khoảng bước | Bước cuối đã chọn, không tự làm tiếp |
| `retest` | Kiểm lại case FAIL, BLOCKED trên build mới | Bảng so sánh trước và sau |

<a id="ho-so"></a>
### Hồ sơ ticket

```text
work/QA-103/
├── HANDOFF.md                  sổ bàn giao, luôn đọc đầu tiên
├── 00-context.md               phạm vi, AC, quyết định đã chốt
├── 00-need-confirm.csv         câu hỏi chờ BA hoặc Dev
├── 01-test-plan.md
├── 02-test-cases.md            hoặc link Google Sheet và tab
├── 02-review.md                kèm 02-findings.csv, 02-coverage.csv
├── 03-data/                    dữ liệu test, cách kiểm và dọn
├── runs/<RUN>/results.csv      kết quả từng case, kèm evidence/
├── 04-results-backend.md       bảng đọc nhanh, script tự sinh
├── 04-results-ui.md            bảng đọc nhanh, script tự sinh
├── 04-results.md và .csv       báo cáo tổng hợp
├── 05-bugs.md
├── context/source-index.json   nguồn ngoài đã đọc, kèm phiên bản
└── usage-log.jsonl             token, thời gian từng lượt
```

Lite chỉ có HANDOFF, bảng kết quả và log usage. `scripts/new-ticket.sh` không ghi đè hồ sơ đã có. Mỗi lượt rà yêu cầu hoặc review test case lưu ở thư mục riêng như `review-01/`, HANDOFF dẫn tới bản đang dùng.

HANDOFF có bốn phần chính. **Tiếp tục từ đây** cho biết việc kế tiếp và điểm đang chờ. **Việc trong ngày** nuôi bảng đầu ngày. **Tiến độ** dẫn tới đúng phiên bản đầu ra của từng bước. **Nhật ký** ghi từng lượt, chỉ thêm, không sửa mục cũ. Cần sửa đầu ra của agent khác thì lưu phiên bản mới và ghi lý do.

<a id="viec-trong-ngay"></a>
### Bảng đầu ngày

`scripts/today.py` chỉ đọc file trên máy, không hỏi Jira. Việc mới chỉ có trên Jira hoặc Sheet thì chưa hiện ra.

| Ghi trong Việc trong ngày | Nghĩa |
|---|---|
| READY | Làm được ngay |
| WAIT | Đang chờ người hoặc điều kiện |
| RETEST | Đã sẵn sàng kiểm lại |
| CHECK | Cần rà lại vì thiếu hoặc mâu thuẫn thông tin |
| DONE | Đã xong, ẩn khỏi bảng |

- Mỗi nhánh một dòng, ngày theo `YYYY-MM-DD`, P0 dành cho việc chặn release.
- Bước còn ⛔ ở bảng Tiến độ vẫn hiện là đang chờ dù dòng đã ghi DONE.
- Câu hỏi trong `00-need-confirm.csv` chỉ ẩn khi Status là Resolved hoặc Cancelled và có đủ câu trả lời, người xác nhận, nguồn quyết định. Câu cũ thiếu trạng thái được xếp vào nhóm cần rà soát.

<a id="data"></a>
### Dữ liệu test

Mỗi lần tạo dữ liệu dùng một thư mục riêng theo phiên bản trong `03-data/`, và mỗi case một dòng trong `03-data/README.md`.

| TC ID | TD ID | Môi trường | Input và ID thuộc lượt chạy | Expected | Setup, verify, cleanup | Trạng thái |
|---|---|---|---|---|---|---|
| TC_LIMIT_001 | TD_001 | testing | Danh sách ID tổng hợp của R1 | Theo AC giới hạn | Kiểm số lượng, không trùng, dọn đúng ID của R1 | Đã chuẩn bị |

Tách expected khỏi dữ liệu đưa vào hệ thống. Ghi rõ dữ liệu mới chuẩn bị, đã seed, đã xác minh hay đã dọn. Chỉ dọn đúng ID của lượt chạy. `work/TEST-DATA.md` tra các bộ dữ liệu đang có trên máy.

<a id="rules"></a>
## 4. Các rule

| File | Đọc khi nào | Quy định gì |
|---|---|---|
| [AGENTS.md](../AGENTS.md) | Mọi phiên, tự nạp | Môi trường, ghi ra ngoài, bàn giao, phân vai, ghi kết quả |
| [context-policy.md](../rules/context-policy.md) | Khi nhận việc | Chọn đúng phiên bản tài liệu, đọc tới đâu thì dừng, kiểm lại nguồn trước khi dùng bản tóm tắt |
| [model-routing.md](../rules/model-routing.md) | Khi chọn agent, model | Kiểm điều kiện, chọn cấp, xử lý khi kết quả chưa đạt |
| [model-matrix.md](../rules/model-matrix.md) | Khi mở phiên, `brief.py` đọc và in gợi ý | Model cụ thể từng bước, dự phòng, khi nào cần model mạnh hơn |
| [usage.md](../rules/usage.md) | Khi kết thúc lượt | Cách ghi token, thời gian và quota |

### An toàn

- Chỉ thao tác trên testing hoặc staging, qua MCP đã cấu hình, với dữ liệu tổng hợp.
- Trước mỗi lần ghi ra Jira, Sheet, Wiki, DB hay Airflow, agent phải nêu đích, phạm vi, thay đổi rồi chờ duyệt. Đổi đích hoặc mở rộng phạm vi thì phải duyệt lại. Duyệt tạo bug không gồm ghi ngược lên Sheet.
- Ghi xong phải đọc lại. Chưa rõ lần ghi trước đã thành công chưa thì kiểm trạng thái trước, không ghi lại.
- Không đưa thông tin đăng nhập hay dữ liệu khách hàng vào hồ sơ, log usage hoặc tài liệu.

Phần lớn quy tắc này đang dựa vào việc agent tuân thủ. Chặn bằng cấu hình là việc [D3 trong roadmap](ROADMAP.md#d3).

### Chọn tài liệu để đọc

Bắt đầu từ HANDOFF, đi theo link ở hàng tiến độ của đúng bước. Tên file, số phiên bản lớn nhất hay ngày sửa không đủ để kết luận bản nào hiện hành. Đọc tới khi đủ đầu vào, expected, ngoại lệ và cách kiểm thì dừng. Bản tóm tắt chỉ dùng lại khi nguồn chưa đổi, kiểm bằng SHA-256 với file và bằng phiên bản với Jira, Wiki. Sheet không có phiên bản thì đọc lại đúng vùng để so.

<a id="skills"></a>
## 5. 12 skill

| Skill | Việc chính | Cần nhớ | Đi kèm |
|---|---|---|---|
| [qc-pipeline](../skills/qc-pipeline/SKILL.md) | Cho biết hôm nay làm gì, chọn mức và chế độ, kiểm điều kiện, soạn bản bàn giao | Không tự gọi agent khác, dừng đúng bước được giao | Script chung ở mục 8 |
| [import-existing-ticket](../skills/import-existing-ticket/SKILL.md) | Nhận ticket làm dở từ Jira, Wiki, Sheet hoặc file, ghi nguồn kèm phiên bản | Chỉ ghi nguồn đã đọc thật. Hai nguồn mâu thuẫn thì báo, không tự chọn | `scripts/import-ticket-source.py` |
| [review-requirements](../skills/review-requirements/SKILL.md) | Tách từng rule, xếp vào đã chốt, mâu thuẫn, thiếu hoặc ngoài phạm vi, rồi lập câu hỏi cho BA và Dev | Chỉ đọc. Không viết test case, không đánh giá release | `report.py` sinh `00-context.md`, `00-need-confirm.csv` |
| [write-test-plan](../skills/write-test-plan/SKILL.md) | Viết test plan bảy phần từ tài liệu BA, Dev và Jira | BA quyết định hành vi đúng, tài liệu Dev cho biết cách quan sát. Mâu thuẫn thì ghi Need Confirm | Chuẩn test plan trong `references/` |
| [write-test-cases](../skills/write-test-cases/SKILL.md) | Viết test case bảy cột, ít case nhất mà vẫn đủ phủ | Mỗi điều cần kiểm là một ý riêng trong expected để script đếm được. Ghi Sheet thì giữ nguyên các cột kết quả | Chuẩn test case trong `references/` |
| [review-test-artifacts](../skills/review-test-artifacts/SKILL.md) | Đối chiếu test plan, test case với AC. Tìm expected sai, thiếu biên, case trùng | Dùng phiên khác với người viết. Đọc AC trước, nhận xét cũ sau. Chỉ kết luận về thiết kế | `audit.py` kiểm cấu trúc, `report.py` sinh file review |
| [test-data-generator](../skills/test-data-generator/SKILL.md) | Sinh dữ liệu tổng hợp vừa đủ cho từng case, kèm cách đưa vào, kiểm và dọn | Mặc định chỉ sinh file. Đọc schema qua MCP, không tự seed | `validate_dataset.py`, tài liệu trong `references/` |
| [execute-testcases](../skills/execute-testcases/SKILL.md) | Chạy case backend theo runbook, gồm chốt expected, kiểm trước, seed, chạy thử, chạy thật, đối soát và dọn | Có sẵn luồng của YNMPECA-9432. Ticket khác cần runbook riêng theo [cách khai báo](../skills/execute-testcases/references/runbook-format.md) | `job_name.py`, `verify_ch.py` |
| [test-ui](../skills/test-ui/SKILL.md) | Chạy case trên trình duyệt, kiểm đủ từng ý của expected | Chỉ ghi Sheet sau khi được duyệt. UI đúng chưa chứng minh backend đúng | Trình duyệt của từng agent |
| [generate-jira-bugs](../skills/generate-jira-bugs/SKILL.md) | Dựng bản xem trước và tạo bug từ Sheet, file hoặc chat | Phải có task Jira cùng project. Chỉ tạo sau khi duyệt số lượng, project và task | Bộ xử lý Python, có kiểm trùng và test riêng |
| [generate-qa-signoff-report](../skills/generate-qa-signoff-report/SKILL.md) | Gộp các lượt chạy thành một báo cáo | Không chạy lại test, không tạo bug. Thiếu căn cứ thì không đề xuất Go | `build_report.py` |
| [retest-failed-cases](../skills/retest-failed-cases/SKILL.md) | Chọn case cần chạy lại trên build mới, so trước và sau | Giữ nguyên lượt gốc. Chỉ kết luận đã sửa cho case đã chạy | `retest.py` |

Skill là liên kết tới thư mục trong repo nên sửa `SKILL.md` là có hiệu lực ngay ở phiên mới của cả ba agent.

<a id="router"></a>
## 6. Chọn agent và model

Router [route-task.py](../scripts/route-task.py) chỉ đọc file trên máy và in đề xuất. Nó xét theo thứ tự điều kiện, cấp model, rồi mới tới quota.

**Điều kiện.** Thiếu quyết định nghiệp vụ thì hỏi người phụ trách. Thiếu build, quyền, dữ liệu hay trình duyệt thì dừng phần đó, làm phần độc lập. Không đổi agent để vượt quyền.

**Cấp.** Dùng cấp thấp nhất làm được việc, trừ khi có rủi ro.

| Cấp | Dùng cho | Ví dụ |
|---|---|---|
| L0 | Việc có đáp án cố định, chạy script, không gọi model | Đếm dòng, kiểm ID trùng, so schema |
| L1 | Trích hoặc tóm tắt nội dung đã rõ | Soạn nháp bug, tóm tắt log đã lọc |
| L2 | Kết hợp nhiều điều kiện | Viết test case, tạo dữ liệu, phân tích sai lệch |
| L3 | Sai là chấm nhầm luồng chính, ảnh hưởng nhiều bản ghi hoặc quyết định release | BA và Dev mâu thuẫn, tính giá, sai phiên bản dữ liệu |

Mỗi skill có thêm dấu hiệu lên L3 riêng, khai báo ở `escalate_if_any` trong [skill-routing.yaml](../config/skill-routing.yaml). Khi kết quả chưa đạt, chỉ chuyển phần sai lên cấp cao hơn, không làm lại cả bước.

**Quota.** Lấy mức đã dùng cao nhất trong các cửa sổ, theo [quota-policy.yaml](../config/quota-policy.yaml).

| Đã dùng | Cách xử lý |
|---|---|
| Dưới 50% | Chọn theo chuyên môn và công cụ |
| 50% đến dưới 75% | Tách thêm phần làm được bằng L0, L1 |
| 75% đến dưới 90% | Cân nhắc agent dự phòng, tính cả công đọc lại |
| 90% đến dưới 100% | Để dành cho việc cần đúng model hoặc công cụ đó |
| 100% | Ghi HANDOFF, chuyển agent đủ điều kiện hoặc chờ reset |
| Chưa có số đo | Chọn theo năng lực, không đoán quota |

Không hạ cấp việc rủi ro cao để tiết kiệm quota.

### Router trả về gì

| Trạng thái | Nghĩa | Làm gì tiếp |
|---|---|---|
| `BLOCKED` | Thiếu đầu vào, quyền, build hoặc agent | Xem `missing` và `excluded` |
| `NEED_CONFIRM` | Thiếu quyết định nghiệp vụ, hoặc Lite, Standard gặp rủi ro cao | Hỏi người phụ trách |
| `SCRIPT_ONLY` | Việc có đáp án cố định | Chạy script |
| `NEEDS_VERIFICATION` | Đủ điều kiện, chưa có model nào được đo ở cấp này | Chọn model theo [bảng phân công](../rules/model-matrix.md) |
| `RECOMMENDED` | Có model đã đo đúng cấp | Dùng model được nêu |

Danh mục hiện chưa có model nào được đo, nên khi đủ điều kiện router trả `NEEDS_VERIFICATION`. Đây không phải kết quả test. Việc đo model nằm ở [Roadmap](ROADMAP.md#model).

```bash
# Làm tiếp bước ghi trong HANDOFF
python3 scripts/route-task.py --ticket QA-103 --mode resume

# Chỉ lập báo cáo từ một lượt chạy
python3 scripts/route-task.py --ticket QA-103 --mode standalone --step 7 --run R1-ui

# UI, chỉ thêm cờ sau khi đã kiểm build, trình duyệt và tài khoản
python3 scripts/route-task.py --ticket QA-101 --mode resume --environment staging --build B2 --build-ready --browser antigravity --input cases=TC-01 --input expected=AC-01 --input test_data=existing

# Backend, khai báo từng MCP đã kiểm quyền
python3 scripts/route-task.py --ticket QA-103 --step 5a --environment testing --verified-mcp codex=mysql_testing --verified-mcp codex=clickhouse_testing --input test_data=fixture-v2

# Thử tình huống Antigravity hết quota
python3 scripts/route-task.py --ticket QA-103 --skill write-test-cases --quota antigravity=100 --quota codex=40
```

Bước 5a cần `work/<TICKET>/backend-runbook.md` đủ mục và khớp môi trường. Bước 3b cần `--input independent_review_session=verified`. Quota lấy từ `usage-log.jsonl` của ticket, hoặc nhập bằng `--quota`. `--source` chọn nguồn đã nhận bằng `import-existing-ticket`. Các cờ lọc case như `--case-id`, `--priority`, `--status` lặp lại được. Xem đủ cờ bằng `--help`.

<a id="ket-qua"></a>
## 7. Kết quả và bằng chứng

Backend, UI, Lite và retest ghi chung một mẫu `work/<TICKET>/runs/<RUN>/results.csv`. Mỗi lượt chạy là một nhánh trên một build. Agent chạy các lệnh dưới, bạn không phải gõ lại bảng nào.

```text
agent tự chạy     ── record-results.py ──┐
                                         ├──► runs/<RUN>/results.csv ──► 04-results-backend.md, 04-results-ui.md
bộ test tự động   ── import-results.py ──┘             │
                                                       ├──► retest.py plan ──► chạy lại ──► retest.py compare
                                                       └──► build_report.py ──► 04-results.md và .csv
```

File chỉ thêm dòng nên giữ được lịch sử chấm lại. Dòng mới nhất của mỗi bộ case, role, biến thể là kết quả hiện hành.

| Trạng thái | Nghĩa |
|---|---|
| `PASS` | Đã thấy đủ từng ý của expected, có file bằng chứng |
| `FAIL` | Kết quả khác expected, có file bằng chứng |
| `BLOCKED` | Không chạy được vì môi trường, quyền, dữ liệu hoặc tài khoản |
| `NOT RUN` | Chưa chạy hoặc ngoài phạm vi |
| `REVIEW` | Đã chạy nhưng chưa đủ căn cứ kết luận |

### Lệnh

| Việc | Lệnh |
|---|---|
| Agent tự chạy, ghi kết quả | `python3 scripts/record-results.py --ticket QA-103 --run R1-ui --branch 5b --env staging --build B1 --cases work/QA-103/02-test-cases.md` |
| Nhập từ bộ test tự động (Allure, JUnit XML) | `python3 scripts/import-results.py --ticket QA-103 --run R1-api --branch 5a --env testing --build B1 --cases work/QA-103/02-test-cases.md --input <nguồn>` |
| Chọn case retest, chạy trong `work/QA-103` | `python3 ../../skills/retest-failed-cases/scripts/retest.py plan --base R1-ui --run R2-ui --branch 5b --build B2` |
| So kết quả retest, chạy trong `work/QA-103` | `python3 ../../skills/retest-failed-cases/scripts/retest.py compare --run R2-ui` |
| Lập báo cáo | `python3 skills/generate-qa-signoff-report/scripts/build_report.py --ticket QA-103 --run R1-api --run R1-ui --run R2-ui --build B2 --scope work/QA-103/02-test-cases.md` |

`record-results.py` nhận mỗi case một dòng JSON, ví dụ:

```bash
python3 scripts/record-results.py --ticket QA-103 --run R1-ui --branch 5b --env staging --build B1 --cases work/QA-103/02-test-cases.md <<'KETQUA'
{"case_id":"TC-01","status":"PASS","actual":"Danh sách hiện 20 dòng; tổng ghi 1.250","evidence":"runs/R1-ui/evidence/TC-01.png"}
{"case_id":"TC-02","status":"FAIL","actual":"Bấm Lưu báo lỗi 500","evidence":"runs/R1-ui/evidence/TC-02.png"}
{"case_id":["TC-04","TC-05"],"status":"BLOCKED","actual":"Chưa có tài khoản Head"}
KETQUA
```

Case không chạy được vẫn cần một dòng `BLOCKED` kèm lý do, nếu không báo cáo tính là thiếu kết quả. Test case nằm trên Google Sheet thì agent lưu một lần thành `work/QA-103/report-input/test-cases.csv` gồm `case_id,priority,expected`, rồi dùng file đó cho `--cases` và `--scope`.

### Luật chống PASS giả

| Tình huống | Script làm gì |
|---|---|
| PASS hoặc FAIL không có file bằng chứng, file trống, hoặc lấy chính file báo cáo làm bằng chứng | Không ghi, in lý do |
| Expected có ba ý nhưng actual chỉ trả lời một | Không ghi PASS. Bổ sung ý còn thiếu hoặc ghi `REVIEW` |
| Actual chung chung như "OK", "đúng" | Không ghi |
| Bộ test tự động PASS nhưng không có assertion, ít assertion hơn số ý của expected, hoặc nguồn không ghi số assertion | Chuyển thành `REVIEW`. Đã rà bộ test kiểm đủ expected thì nhập kèm `--reviewed` |
| Backend FAIL, UI PASS cùng một case | Báo cáo tính là FAIL |
| Kết quả trên build cũ | Chưa kết luận, trừ khi bạn đồng ý dùng lại bằng `--reuse "B1=lý do"` |
| Kết quả không ghi build hoặc môi trường, trong khi báo cáo hỏi về một build hay môi trường cụ thể | Chưa kết luận |
| Kết quả ở testing, báo cáo cho staging | Không tính. Một nhánh có nhiều môi trường thì phải chọn bằng `--environment` |
| Lỗi trên Firefox, retest chỉ chạy Chromium | Không nhận kết quả đó, case gốc vẫn là chưa chạy lại |
| Retest thiếu expected ở lượt gốc hoặc lượt mới | Xếp vào cần đối soát, không tính là hết lỗi |

Script đếm số ý theo chỗ xuống dòng hoặc dấu `;` trong expected. Bằng chứng nằm ngoài ticket được chép vào `runs/<RUN>/evidence/`, trừ file trên 20 MB, video và trace của bộ test tự động.

Với bộ test tự động, chỉ lỗi khớp luật lỗi sản phẩm giữ `FAIL`. Lỗi môi trường, lỗi test và lỗi chưa rõ chuyển thành `REVIEW` để người xem lại. Luật nằm ở [failure-rules.yaml](../config/failure-rules.yaml).

Biến thể lấy từ tham số của test, ví dụ `Project=firefox`, kể cả khi lượt đó chỉ chạy một trình duyệt. Tham số đổi sau mỗi lần chạy thì khai báo ở `ignore_parameters` trong cùng file. Nguồn không ghi trình duyệt, hoặc lượt gốc lấy từ Sheet không ghi biến thể, thì đặt bằng `--variant`. Nhiều test dùng chung một mã case được đánh số `#1`, `#2`.

### Báo cáo tính thế nào

- Pass rate = PASS / (PASS + FAIL). Execution rate = (PASS + FAIL) / tổng case trong phạm vi. Không xác định được phạm vi thì ghi N/A.
- Case cần cả backend và UI chỉ PASS khi cả hai PASS. UI chạy nhiều trình duyệt thì mọi trình duyệt đều phải PASS.
- Retest 5/5 chỉ kết luận cho năm case đó, không thành PASS của cả release.
- Expected đã đổi sau khi chạy, hoặc PASS không mở được bằng chứng, thì vào nhóm chưa kết luận.
- File `.csv` cùng tên nối từng kết luận với lượt chạy, build, expected và bằng chứng.

Bản sinh ra là bản nháp. Go hoặc No-Go vẫn do người có trách nhiệm quyết định.

<a id="script"></a>
## 8. Script và cấu hình

| Script | Làm gì | Ghi vào đâu |
|---|---|---|
| [today.py](../scripts/today.py) | Bảng đầu ngày từ HANDOFF và Need Confirm. Thêm `--json` để lấy dữ liệu có cấu trúc | Không ghi |
| [new-ticket.sh](../scripts/new-ticket.sh) | Tạo hồ sơ ticket theo mức | `work/<TICKET>/` mới |
| [brief.py](../scripts/brief.py) | Soạn câu mở phiên mới cho một bước, gợi ý agent và model | Không ghi |
| [route-task.py](../scripts/route-task.py) | Kiểm điều kiện, đề xuất agent và cấp model | Không ghi |
| [import-ticket-source.py](../scripts/import-ticket-source.py) | Ghi nhận nguồn ngoài đã đọc | `context/source-index.json`, HANDOFF |
| [record-results.py](../scripts/record-results.py) | Ghi kết quả agent tự chạy | `runs/<RUN>/`, bảng đọc nhanh |
| [import-results.py](../scripts/import-results.py) | Nhập kết quả Allure, JUnit XML | `runs/<RUN>/`, bảng đọc nhanh |
| [qc_results.py](../scripts/qc_results.py) | Định nghĩa mẫu kết quả, các script trên dùng chung | Không chạy riêng |
| [session-usage.py](../scripts/session-usage.py) | Đo token theo phiên của ba agent, cảnh báo phiên quá dài | Không ghi. Chỉ lấy số token, model, thời điểm và mã ticket |
| [usage-report.py](../scripts/usage-report.py) | Ghi và tổng hợp số đo từng lượt | `usage-log.jsonl` |
| [discover-models.py](../scripts/discover-models.py) | Kiểm kê model đang có trên máy. Chạy lại khi đổi tài khoản hoặc cập nhật CLI | `config/models.yaml` khi thêm `--write` |
| [sync.sh](../scripts/sync.sh) | Liên kết skill vào ba agent | Thư mục skill của agent, sao lưu bản trùng tên |

| Cấu hình | Dùng để |
|---|---|
| [skill-routing.yaml](../config/skill-routing.yaml) | Agent chính, dự phòng, cấp và dấu hiệu rủi ro của từng skill |
| [step-dependencies.yaml](../config/step-dependencies.yaml) | Đầu vào bắt buộc, quyền và đầu ra của từng bước |
| [models.yaml](../config/models.yaml) | Model và MCP có trên từng agent |
| [quota-policy.yaml](../config/quota-policy.yaml) | Ngưỡng quota |
| [failure-rules.yaml](../config/failure-rules.yaml) | Luật phân loại lỗi của bộ test tự động và tham số không tính vào biến thể |

**Hai cách đo token.** `session-usage.py` đọc file phiên trên máy nên có số ngay, nhưng chỉ theo phiên. `usage-report.py` ghi theo ticket, bước và lượt chạy, nhưng agent phải tự nhập số. Số chưa đo để `null`, không ghi 0. Quy ước nằm ở [usage.md](../rules/usage.md).

<a id="mcp"></a>
## 9. MCP và tài khoản

### Đưa skill vào ba agent

`bash scripts/sync.sh --check` cần báo 36/36, tức 12 skill trên ba agent. Nếu thiếu, xem trước bằng `--dry-run` rồi chạy `bash scripts/sync.sh`. Bản trùng tên được lưu ở `~/.qc-engineer-skills-backups/`, skill cá nhân khác giữ nguyên. Thêm skill hoặc chuyển chỗ repo thì chạy lại. Khi đổi máy, sao lưu cấu hình riêng của ba agent trước khi đồng bộ.

Nơi cài là `~/.claude/skills/`, `~/.codex/skills/` và `~/.gemini/config/plugins/qc-engineer-skills/skills/`.

### Server và nơi cấu hình

| Nhóm | Server | Dùng để |
|---|---|---|
| Nghiệp vụ | `jira`, `confluence`, `google-sheets` (Codex đặt tên `google_sheets`) | Đọc issue, Wiki, test case |
| Testing | `clickhouse_testing`, `mongodb_testing`, `mysql_testing`, `airflow_testing` | Kiểm schema, dữ liệu và job theo runbook |
| Staging, dữ liệu | `clickhouse_staging`, `redis_identity_staging`, `redis_topicpost_staging`, `redis_ecishops_staging` | Đối soát truy vấn và key |
| Staging, tìm kiếm | `solr_master_staging`, `solr_topic_staging`, `solr_eci_staging` | Kiểm chỉ mục |

| Agent | Số server QC | File cấu hình |
|---|---:|---|
| Codex | 14 | `~/.codex/config.toml` |
| Claude Code | 14 | `~/.claude.json` |
| Antigravity | 15, có thêm `clickhouse` chung, phải kiểm môi trường trước khi dùng | `~/.gemini/config/mcp_config.json` và `mcp_config.json` trong plugin QC |

Số liệu theo [danh sách server](../mcp/servers.redacted.json) và [lần kiểm kê 21/12/2026](review/2026-12-21-mcp-va-quyen.md). Báo Connected chưa có nghĩa là đủ quyền trên mọi project, bảng hay môi trường. Kiểm quyền đúng đối tượng trước khi dùng.

### Tài khoản

- Thông tin đăng nhập nằm trong cấu hình trên máy, ngoài Git. Antigravity đọc Confluence qua wrapper lấy cấu hình của Codex. Đổi token Codex xong thì mở lại phiên Antigravity và Claude Code.
- Server DB, Redis, Solr và Airflow dùng script khởi chạy cùng file secret trên máy, nên đổi máy thì phải cấu hình lại.

### Kiểm tra kết nối MCP

Chạy `python3 scripts/mcp-doctor.py` từ gốc repo với Python 3.11 trở lên để kiểm 14 MCP QC của ba cấu hình local. Lệnh khởi động các server stdio đã cấu hình, gọi tools/list và thao tác đọc cơ bản. Không in dữ liệu trả về. Không đo quyền ghi hoặc trạng thái plugin của ứng dụng đang mở.

```bash
python3 scripts/mcp-doctor.py --agent antigravity --server jira --ticket QA-101
python3 scripts/mcp-doctor.py --agent codex --server mysql_testing --server airflow_testing
```

Với Wiki và Sheets truyền --page và --sheet theo ID. Thiếu ID tương ứng hoặc thiếu --ticket cho Jira thì chỉ kiểm công cụ (TOOL_ONLY). Mã thoát 1 nếu có lỗi. AUTH cần kiểm đăng nhập, DENIED cần đối chiếu quyền, TIMEOUT cần kiểm kết nối, KUBE_LOOKUP và POD_ERROR cần kiểm đường tới cluster và pod. Đọc đúng tài nguyên trong agent trước khi xác nhận quyền với router.
- `generate-jira-bugs` có đường chạy CLI riêng, dùng file `.env` trên máy và đã được Git bỏ qua.
- `codex mcp list` có thể in ra thông tin nhạy cảm. Chỉ chạy khi cần, không dán vào ticket hay báo cáo.

### Khi gặp lỗi

| Triệu chứng | Kiểm tra |
|---|---|
| Phiên không thấy skill | Chạy `sync.sh --check`, rồi mở phiên mới trong đúng repo |
| Antigravity báo không có quyền Wiki | Mở phiên mới, đọc đúng `pageId` bằng MCP `confluence`. Phân biệt công cụ không có với lỗi 401, 403 của riêng trang đó |
| `agy mcp list` thiếu server DB | Lệnh này chỉ hiện cấu hình chung. 11 server DB, Airflow nằm trong plugin QC |
| Đọc được Sheet nhưng không sửa được dropdown | Kiểm quyền chỉnh sửa và khả năng xử lý validation của MCP |
| DB đã kết nối nhưng truy vấn lỗi | Kiểm đúng tên server, môi trường, quyền trên bảng và runbook |

<a id="mo-rong"></a>
## 10. Muốn mở rộng thì sửa ở đâu

| Muốn thêm hoặc đổi | Sửa |
|---|---|
| Skill | Thêm thư mục trong `skills/`, rồi chạy `bash scripts/sync.sh` |
| Bước của pipeline | `STEPS` trong `route-task.py`, [step-dependencies.yaml](../config/step-dependencies.yaml), [skill-routing.yaml](../config/skill-routing.yaml) và mẫu [HANDOFF](../templates/ticket/HANDOFF.md) |
| Model cho từng bước | [model-matrix.md](../rules/model-matrix.md), `brief.py` đọc trực tiếp từ bảng này |
| Luồng backend của ticket mới | `work/<TICKET>/backend-runbook.md` theo [cách khai báo](../skills/execute-testcases/references/runbook-format.md) |
| Luật phân loại lỗi | [failure-rules.yaml](../config/failure-rules.yaml) |
| Định dạng kết quả test | Một hàm đọc và một dòng `READERS` trong `import-results.py` |
| Cột hoặc luật chấm kết quả | `qc_results.py`, các script ghi, retest, báo cáo dùng chung |
| Agent trong bảng đo token | Một hàm đọc và một dòng `SOURCES` trong `session-usage.py` |
| Tài liệu | Cập nhật file này, [Roadmap](ROADMAP.md) hoặc thêm một lần [review](review/README.md). Không tạo tài liệu mới ở gốc repo |

<a id="kiem-tra"></a>
## 11. Kiểm tra repo

```bash
bash scripts/sync.sh --check
python3 -m unittest discover -s tests
python3 -m unittest discover -s skills/generate-jira-bugs/tests
```

Sửa script, cấu hình hoặc mẫu thì chạy hai lệnh đầu. `generate-jira-bugs`, `review-requirements` và `review-test-artifacts` có test riêng, sửa skill nào thì chạy thêm test của skill đó như lệnh cuối. Test chạy trên dữ liệu giả trong thư mục tạm, chỉ xác nhận logic của script. Quyền MCP, trình duyệt, build và dữ liệu sản phẩm phải kiểm trong phiên thật.

<a id="gioi-han"></a>
## 12. Giới hạn hiện tại

- Bảng model là đề xuất, chưa có số đo chứng minh model nào rẻ hơn mà vẫn đạt.
- Script chỉ kiểm file bằng chứng có thật. Nội dung ảnh và log vẫn cần người xem.
- Test case dồn nhiều điều kiểm vào một câu thì script đếm thành một ý.
- `execute-testcases` mới có sẵn luồng của YNMPECA-9432.
- Phần ghi kết quả chung, retest và báo cáo chưa chạy trong phiên agent thật.
- `write-test-plan` và `write-test-cases` mặc định lưu file vào thư mục tài liệu riêng trên máy, chưa theo hồ sơ ticket. Nên nêu nơi lưu khi giao việc.
- Hồ sơ ticket chỉ nằm trên một máy, chưa có bản sao lưu.
