# QC Engineer Skills

Bộ skill, quy tắc và script giúp QC làm việc cùng ba agent Claude Code, Codex và Antigravity, từ lúc đọc yêu cầu tới lúc ra báo cáo test. Ba agent dùng chung một nguồn trong repo này. Hồ sơ của từng ticket nằm trong `work/` trên máy, không đưa lên Git.

```text
rà yêu cầu → test plan → test case → review → dữ liệu test → chạy backend, UI → log bug → báo cáo
```

Mỗi bước là một skill và chạy trong một phiên riêng. Bạn chọn bước, mở phiên và duyệt mọi thao tác ghi ra Jira, Sheet hay DB.

| Agent | Việc mặc định |
|---|---|
| Antigravity | Rà yêu cầu, viết test case, review, chạy UI, báo cáo |
| Claude Code | Test plan và chiến lược |
| Codex | Dữ liệu test, chạy backend, log bug |

## Cài trên máy mới

Cần macOS hoặc Linux, Python 3.10 trở lên, PyYAML hoặc Ruby, và ba agent đã đăng nhập.

```bash
git clone git@github.com:tranthanhlam10/qc-engineer-skills.git ~/Auto-project/qc-engineer-skills
cd ~/Auto-project/qc-engineer-skills
bash scripts/sync.sh --dry-run            # xem trước thay đổi
bash scripts/sync.sh                      # đưa 12 skill vào ba agent
bash scripts/sync.sh --check              # cần báo 36/36
python3 -m unittest discover -s tests     # kiểm script chạy đúng
```

Jira, Google Sheets, Confluence và DB cần cấu hình MCP trên từng agent. Xem [MCP và tài khoản](docs/ARCHITECTURE.md#mcp).

## Chạy hằng ngày

Mở Terminal tại thư mục repo để agent đọc đúng quy tắc.

| Khi nào | Làm gì |
|---|---|
| Đầu ngày | `python3 scripts/today.py` để xem việc làm ngay, việc đang chờ và việc cần retest |
| Có ticket mới | Tạo hồ sơ theo một trong ba mức ở bảng dưới |
| Bắt đầu một bước | `python3 scripts/brief.py QA-103 --step 5b \| pbcopy`, rồi mở phiên mới và dán vào. Terminal gợi ý agent và model nên chọn |
| Agent làm xong | Xem kết quả và kiểm việc tiếp theo trong `work/QA-103/HANDOFF.md` |
| Cuối tuần | `python3 scripts/session-usage.py --days 7` để xem phiên nào tốn token nhất |

| Mức | Chọn khi | Lệnh tạo hồ sơ |
|---|---|---|
| Lite | Kiểm một bug nhỏ, cách tái hiện và expected đã rõ | `bash scripts/new-ticket.sh QA-101 --profile lite --branch 5b`, dùng `5a` cho backend |
| Standard | Feature ít rủi ro, chiến lược đã rõ | `bash scripts/new-ticket.sh QA-102 --profile standard` |
| Full | Giá, phân quyền, migration, nhiều dịch vụ hoặc release quan trọng | `bash scripts/new-ticket.sh QA-103 --profile full` |

## Giao việc qua chat

| Nhu cầu | Câu mẫu |
|---|---|
| Xem việc hôm nay | Hôm nay mình làm gì, việc nào đang chờ BA hoặc Dev? |
| Làm tiếp | Đọc HANDOFF của QA-103 và làm tiếp bước còn dở. |
| Kiểm một bug UI | QA-101, chỉ verify lỗi UI trên staging build B2, role User. Expected theo AC-01. Ghi kết quả kèm bằng chứng rồi dừng sau 5b. |
| Ticket đã có tài liệu | QA-102, tiếp nhận test case từ [Sheet, tab] và kết quả [lượt chạy]. Kiểm phiên bản nguồn rồi cho mình biết bước nào đủ dữ liệu. |
| Chỉ chạy backend | QA-103, chỉ làm 5a trên testing với case High ở [Sheet, tab]. Dry run trước và dừng để mình duyệt thao tác ghi. |
| Retest | QA-103, chỉ retest FAIL và BLOCKED từ [lượt gốc] trên [build mới]. Giữ kết quả cũ. |
| Chỉ báo cáo | QA-103, chỉ làm bước 7 từ [lượt chạy]. Không chạy lại test, không tạo bug. |

Agent tự ghi kết quả, so retest và lập báo cáo bằng script, bạn không phải gõ lại bảng nào. Xem [lệnh và luật chấm](docs/ARCHITECTURE.md#ket-qua).

<a id="data"></a>
Dữ liệu test của ticket nằm trong `work/<TICKET>/03-data/`. Xem [cách ghi và dọn dữ liệu](docs/ARCHITECTURE.md#data).

## Điều cần nhớ

- Chỉ chạy trên testing hoặc staging, dùng dữ liệu tổng hợp.
- Agent phải cho xem trước và chờ bạn duyệt trước mỗi lần ghi ra ngoài.
- PASS phải có file bằng chứng và trả lời đủ từng ý của expected.
- Mỗi bước một phiên mới. Phiên càng dài càng tốn token.

## Tài liệu

| Tài liệu | Có gì |
|---|---|
| [Kiến trúc](docs/ARCHITECTURE.md) | Cấu trúc repo, các rule, 12 skill, cách chọn model, cách ghi kết quả, MCP |
| [Roadmap](docs/ROADMAP.md) | Việc đã làm, việc sắp làm và khi nào tính là xong |
| [Review](docs/review/README.md) | Các lần review bộ skill và cách thêm lần mới |
| [AGENTS.md](AGENTS.md) | Quy tắc cả ba agent tự đọc khi mở phiên |
