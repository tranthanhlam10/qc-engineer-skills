# Quy tắc chung cho QC Engineer

Trả lời và viết tài liệu bằng tiếng Việt, ngắn gọn, dễ hiểu. Giữ nguyên tên kỹ thuật và mã định danh cần đối chiếu.

## Môi trường và công cụ

- Chỉ thao tác trên **testing** hoặc **staging**. Không truy cập hay thao tác trên production. Nếu chưa xác định được môi trường, làm phần độc lập và nêu thông tin còn thiếu.
- Chỉ dùng MCP đã cấu hình để đọc hoặc ghi Jira, Google Sheets, Confluence và cơ sở dữ liệu. Nếu thiếu công cụ hoặc quyền, báo rõ bước bị chặn.
- Dùng dữ liệu kiểm thử tổng hợp. Loại thông tin đăng nhập và dữ liệu khách hàng khỏi file bàn giao.

## Kiểm tra MCP khi nhận bước

- Trước khi dùng MCP chưa kiểm trong phiên này, chạy từ gốc repo `python3 scripts/mcp-doctor.py --agent codex --server jira --ticket QA-101` với agent, server và ID thật của bước. Agent gồm codex, antigravity, claude_code. Có thể lặp --server. Với google_sheets thêm --sheet ID, confluence thêm --page ID. Bỏ qua bước này nếu vừa đọc đúng đối tượng thành công. Không quét cả staging khi chỉ cần testing.
- READ_OK xác nhận lệnh đọc cơ bản qua cấu hình local. TOOL_ONLY chỉ xác nhận có công cụ. Vẫn phải kiểm đúng đối tượng trong phiên trước khi xác nhận router. Nếu doctor lỗi, ưu tiên kết quả đọc trực tiếp bằng MCP phiên hiện tại và báo rõ chênh lệch. Không lấy lỗi server không liên quan làm lý do chặn bước.

- Chỉ kiểm nguồn cần dùng cho bước này. Khi router báo chưa xác minh, agent thực thi tự thử đọc trong phiên hiện tại trước khi hỏi người dùng. Dùng đúng issue, pageId, tab và vùng Sheet hoặc bảng theo runbook. Tận dụng lần đọc đầu vào vừa thành công để tránh gọi lại.
- Sau khi đọc thành công các nguồn cần thiết trên server đó, truyền `--verified-mcp AGENT=SERVER` khi chạy lại router. Đổi agent, phiên, môi trường hoặc nguồn thì kiểm lại phần thay đổi. Quyền đọc và xác nhận ghi là hai việc riêng.
- Thiếu tool trong phiên thì kiểm plugin và cấu hình đã nạp. Với ImportError, Transport closed hoặc timeout, kiểm khởi động và kết nối trước. Với 401 kiểm đăng nhập, với 403 kiểm tài khoản và quyền trên đúng đối tượng. Với 404 kiểm ID và khả năng tài nguyên bị ẩn. Chỉ yêu cầu cấp quyền khi có căn cứ.
- Nếu bị chặn, ghi agent, server, tài nguyên, thao tác và lỗi đã ẩn thông tin nhạy cảm trong HANDOFF. Tiếp tục phần độc lập hoặc chuyển sang agent được phép đã kiểm được cùng nguồn.

## Ghi ra hệ thống ngoài

- Trước mọi thao tác ghi ra hệ thống ngoài, **trình bày bản xem trước và chờ người dùng xác nhận**. Quy tắc này áp dụng cả khi skill mô tả bước ghi tự động.
- Nêu hệ thống, môi trường, đối tượng, phạm vi và thay đổi dự kiến. Ví dụ gồm tạo hoặc sửa Jira, cập nhật Sheet hay Wiki, seed hoặc cleanup DB và kích hoạt Airflow.
- Chỉ thực hiện đúng phạm vi đã xác nhận. Nếu đổi đích hoặc mở rộng phạm vi, trình bày phần thay đổi để xác nhận. Xác nhận tạo bug Jira không bao gồm ghi lại kết quả lên Sheet.
- Sau khi ghi, kiểm tra kết quả và lưu bằng chứng. Nếu chưa rõ thao tác đã thành công hay chưa, kiểm tra trạng thái trước khi thử lại.

## Bàn giao công việc theo ticket

- Làm việc trong `work/<TICKET>/`. Trước khi bắt đầu, đọc `work/<TICKET>/HANDOFF.md`. Nếu đây là lượt đầu và chưa có file, tạo nhật ký trong thư mục ticket.
- Khi nhận việc, áp dụng [quy tắc chọn context](rules/context-policy.md) để chọn đúng phiên bản trong HANDOFF.md và kiểm tra nguồn trước khi dùng lại bản tóm tắt.
- Khi kết thúc hoặc bị chặn, cập nhật HANDOFF.md với thời điểm, agent, việc đã làm, kết quả, đường dẫn đầu ra, bước tiếp theo, agent đề xuất và điểm còn vướng.
- Giữ nguyên đầu ra của agent khác. Nếu cần sửa, lưu phiên bản mới và ghi lý do trong HANDOFF.md.
- Khi kết thúc mỗi lượt QC theo ticket, ghi metadata theo [hướng dẫn sử dụng token và quota](rules/usage.md). Giữ mã công việc khi thử lại, dùng mã lượt mới và để `null` cho số đo chưa có.

## Việc hằng ngày

Dùng `python3 scripts/today.py` để xem bảng đầu ngày. Theo [qc-pipeline](skills/qc-pipeline/SKILL.md) chọn Lite cho verify nhỏ, Standard khi đã rõ chiến lược và rủi ro thấp, Full cho thay đổi quan trọng. Với Lite chép dòng tổng hợp kết quả vào HANDOFF. Cập nhật một dòng mỗi nhánh ở bảng Việc trong ngày, giữ các nhánh khác và đồng bộ Việc tiếp theo. Với ticket cũ có thể bổ sung bảng từ mẫu khi nhận việc.

Mọi kết quả test nằm chung một mẫu `work/<TICKET>/runs/<RUN>/results.csv`, dùng cho retest và báo cáo. Agent tự chạy thì ghi bằng `python3 scripts/record-results.py`, bộ test tự động (Allure hoặc JUnit XML) thì nhập bằng `python3 scripts/import-results.py`. Không gõ tay bảng kết quả hay số liệu báo cáo. PASS phải trả lời đủ từng ý của expected và có file bằng chứng thật, chưa đủ thì ghi REVIEW. Đọc phần script in ra, chỉ mở file thô của case FAIL hoặc REVIEW. Chạy các script này từ gốc repo.

## Phân vai mặc định

- **Claude Code** chỉ lập test plan và chiến lược kiểm thử ở bước 2. Antigravity có thể dùng model Claude ở mọi bước được giao.
- **Codex** tạo test data, chạy testcase backend và lập bug Jira.
- **Antigravity** ưu tiên Gemini để rà yêu cầu, viết TC, review ở phiên độc lập, kiểm thử UI và tổng hợp báo cáo.

Khi được giao mở worker Orca, đọc `skills/qc-pipeline/SKILL.md` trong workspace hiện tại. Trước mỗi lần mở phiên kể cả Lite và dự phòng, kiểm tra `orca_candidate` của đúng bước từ router và truyền đủ `--agent --model --effort`. Riêng Codex dùng CLI qua `agent launch --surface terminal` rồi giao việc bằng `worker-start --terminal` theo skill. Thiếu mapping hoặc chưa xác minh thì dừng, không dùng mặc định Orca.

Dùng các skill trong `skills/`. Thực hiện theo phân công cụ thể của người dùng nếu có.

Tài liệu mô tả repo chỉ nằm ở `README.md` và `docs/`. Cập nhật file có sẵn, lần review mới thì thêm vào `docs/review/`. Không tạo tài liệu mới ở gốc repo.


## Kiểm tra trước khi bàn giao

- Cập nhật hàng tiến độ và agent thực tế sau mỗi lượt. Ghi phiên bản, đường dẫn đầu ra, người xử lý và điều kiện tiếp tục. Ưu tiên workspace ticket. Với artefact ngoài repo, ghi đường dẫn tuyệt đối và kiểm tra phiên nhận đọc được.
- Mỗi bước dùng một phiên mới, mở bằng đầu ra của `python3 scripts/brief.py <TICKET> --step <BƯỚC>`. Chỉ dùng tiếp phiên cũ khi vẫn đúng ticket, đúng bước và vừa làm xong. Cần đổi model thì mở phiên mới. Review chéo dùng phiên độc lập, lưu người viết và người review. Đọc AC và bản cần review trước nhận xét cũ.
- Ghi tham chiếu preview, thời điểm và phạm vi người dùng xác nhận trước mỗi lần ghi ngoài. Sau ghi, lưu kết quả đọc lại. Khi bằng chứng cũ thiếu, ghi chưa xác minh.
