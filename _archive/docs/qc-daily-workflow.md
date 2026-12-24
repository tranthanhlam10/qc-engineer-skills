> **Bản lưu ngày 24/12/2026, không còn cập nhật.** Nội dung hiện hành ở `docs/ROADMAP.md`. Link bên dưới theo cấu trúc cũ.

# Đề xuất cải tiến công việc QC hằng ngày

D1 và D2 đã triển khai cục bộ ngày 21/12/2026, D4 ngày 24/12/2026. D3, D5, D6 và D7 là đề xuất. Giữ mã 6.18–6.19 cho benchmark và quyết định routing.

## Dùng ngay

Từ thư mục gốc, chạy `python3 scripts/today.py` để xem bảng Markdown hoặc thêm `--json` để lấy dữ liệu cấu trúc. Có thể chat “Hôm nay mình làm gì, việc nào đang chờ BA hoặc Dev?”. Script chỉ đọc work/, dùng giờ Việt Nam và không truy vấn Jira. Cập nhật mặc định là thời gian sửa file khi chưa ghi ngày riêng.

Trong HANDOFF, cập nhật bảng Việc trong ngày và dòng Việc tiếp theo. Một dòng cho mỗi bước hoặc nhánh, ví dụ

| Bước | Trạng thái | Ưu tiên | Agent | Chờ ai | Hạn | Cập nhật | Việc tiếp theo |
|---|---|---|---|---|---|---|---|
| 5a | WAIT | P0 | Codex | Dev | 2026-12-22 | 2026-12-21 | Chờ build sửa lỗi |
| 5b | READY | P1 | Antigravity | | 2026-12-23 | 2026-12-21 | Kiểm tra giao diện |

Dùng RETEST khi đã sẵn sàng kiểm lại, CHECK nếu cần rà soát, DONE để ẩn việc đã xong. Giữ trạng thái tiến độ nhất quán, ⛔ còn ở bảng tiến độ sẽ tiếp tục báo chờ. Với ticket cũ, script đọc Việc tiếp theo, hàng ⛔ và ưu tiên CSV được dẫn ở bước 1. Không có link thì tìm 00-need-confirm.csv trong ticket. Câu hỏi chưa có Status hoặc Answered vào nhóm rà soát. Resolved và Cancelled chỉ ẩn khi có Answer, Confirmed By và Decision Source. Ngày dùng YYYY-MM-DD.

### Tạo ticket mới

Các ví dụ độc lập dưới đây tạo workspace cục bộ. Thay mã bằng ticket thật. Không tạo lại workspace đã có.

```bash
bash scripts/new-ticket.sh QA-101 --profile lite --branch 5b
bash scripts/new-ticket.sh QA-102 --profile standard
bash scripts/new-ticket.sh QA-103 --profile full
```

Lite tạo HANDOFF và log usage. Chọn 5a cho backend, 5b cho UI. Khi cần kiểm điều kiện chạy `python3 scripts/route-task.py --ticket QA-101 --mode resume` kèm đầu vào đã xác minh. Standard dùng `python3 scripts/route-task.py --ticket QA-102 --mode full` để lập danh sách bước, loại 2 và 3b khi rủi ro thấp. Dùng --step để chọn riêng, kể cả bước đã bỏ. Full là mặc định tương thích lệnh cũ. --profile điều khiển mức QC, --mode điều khiển phạm vi. Router chỉ đề xuất. Phân loại bằng nội dung chat thuộc skill qc-pipeline.

## Quyết định ưu tiên

Giảm thời gian tìm việc, ghi chép và chờ phản hồi trước khi đầu tư vào tự gọi agent. Dùng một ticket nhỏ để kiểm tra liệu QC có thể đi từ bug đã sửa đến kết luận có bằng chứng trong một phiên. Với release, kiểm tra ngược từ báo cáo đến build, từng case và bằng chứng.

| Đã có trong repo | Khoảng trống tác động tới QC |
|---|---|
| [Router](../scripts/route-task.py) đã chọn được một bước hoặc khoảng liên tiếp | Standard cần bỏ các bước xen giữa. [Tạo ticket](../scripts/new-ticket.sh) vẫn tạo cả bộ mẫu. Lite cần ghi được kết quả mà bên nhận đọc được. |
| [HANDOFF](../templates/ticket/HANDOFF.md) có việc tiếp theo dạng văn bản | Người chờ, thời hạn, nhiều nhánh song song và câu hỏi đã đóng chưa có cấu trúc thống nhất. |
| [Retest](../skills/retest-failed-cases/scripts/retest.py) xuất comparison.json theo nhánh. [Report](../skills/generate-qa-signoff-report/scripts/build_report.py) đọc CSV một run | Có nguy cơ hiểu PASS của một nhóm retest thành PASS cả release. Cần quy tắc gộp và nguồn gốc kết quả. |
| [Usage](../rules/usage.md) phân biệt 0 và null | Một dòng sai schema và một dòng hợp lệ thiếu số đo trong lần kiểm tra gần nhất. Cần liên kết lượt QC với đúng phiên và kiểm chứng số liệu. |

## Đợt 1 · Công việc hằng ngày

### D1 · Chốt dữ liệu tối thiểu và bảng đầu ngày

- Giữ HANDOFF làm nguồn bàn giao. Ghi riêng từng việc theo ticket, nhánh, trạng thái, ưu tiên, người xử lý, việc tiếp theo, hạn và thời điểm cập nhật. Phân biệt agent thực thi với BA hoặc Dev đang cần trả lời. Một ticket có thể có cả việc làm ngay và việc đang chờ.
- Bổ sung cột tùy chọn cho [Need Confirm](../templates/ticket/00-need-confirm.csv) gồm trạng thái, ngày hỏi, hạn phản hồi, câu trả lời, người xác nhận và link quyết định. Dùng ticket + ID để chống trùng. Dòng cũ thiếu trạng thái vào nhóm cần rà soát. Chỉ đóng khi có căn cứ, ghi AC và TC cần cập nhật nếu câu trả lời đổi expected.
- [scripts/today.py](../scripts/today.py) chỉ đọc local, không gọi model. Gom việc có thể làm, đang chờ, cần retest và cần rà soát. Ưu tiên blocker release rồi đến hạn gần nhất theo giờ Việt Nam. Hiện link tới nguồn và thời điểm cập nhật. Không tự suy ra trạng thái Jira từ local.
- Nghiệm thu với một ticket có 5a bị chặn và 5b chạy được, một câu đã đóng, một câu cũ thiếu trạng thái, một ticket Lite và một CSV lỗi. Các ticket khác vẫn hiển thị, file lỗi có cảnh báo, chạy hai lần không sửa nguồn.

### D2 · Giảm thủ tục theo rủi ro

Giữ Full, Resume, Standalone, Retest làm cách chọn việc. Lite, Standard, Full dưới đây chỉ quy định mức tài liệu và kiểm tra. Khi người dùng chỉ yêu cầu report, dừng ở report dù ticket lớn. Không hỏi lại loại ticket nếu phạm vi đã rõ.

| Mức | Khi dùng | Đầu ra tối thiểu |
|---|---|---|
| Lite | Bug cô lập, đã biết cách tái hiện, expected rõ, build xác định, rủi ro thấp | Một agent kiểm lại lỗi gốc và trường hợp liên quan gần nhất nếu có. Một bản ghi gồm ticket, build/môi trường, role, expected, actual, kết quả, evidence và việc tiếp. |
| Standard | Feature phạm vi rõ, ít phụ thuộc, có nhiều case | AC liên kết TC, kết quả và gap. Bỏ TP riêng khi chiến lược đã rõ. Bỏ 3b khi rủi ro thấp và không có yêu cầu review. |
| Full | Giá, quyền, migration, nhiều dịch vụ, tác động diện rộng hoặc quyết định release quan trọng | Kế hoạch, review độc lập, evidence theo nhánh, rủi ro và đề xuất release. Ghi lý do nếu bước không áp dụng. |

Lite ưu tiên một phiên, không bắt nhập lại metadata đã có. Tái sử dụng kiểm tra điều kiện 5a/5b và xác nhận ghi ngoài. Thiếu build thì BLOCKED, thiếu quyết định thì Need Confirm. Khi phát hiện ảnh hưởng rộng, giữ bằng chứng cũ và mở rộng phạm vi. Không tự chạy thêm ngoài yêu cầu.

Nghiệm thu bằng ba ví dụ. Sửa typo UI chỉ cần Lite. Thay đổi trần theo role dù chỉ sửa một dòng vẫn cần review rủi ro. Yêu cầu chỉ report không gọi browser, tạo bug hay chạy lại TC. Cả ba đều xuất hiện đúng trên bảng đầu ngày.

### D3 · Kiểm soát ghi ngoài, làm song song D1–D2

Lập bảng thao tác ghi thực tế theo từng client và MCP, gồm Jira, Sheets, DB và Airflow. Xác minh khả năng chặn của từng phiên trước khi chọn cấu hình. Kiểm tra cả công cụ đa năng có thể đọc và ghi. Không coi cấu hình riêng Claude Code là đủ cho Antigravity và Codex.

Thử với công cụ giả lập. Đọc được phép, ghi thiếu xác nhận bị chặn, đổi đích hoặc nội dung phải duyệt lại, timeout cần đọc lại trước khi thử tiếp. Lưu tham chiếu preview, xác nhận và kết quả kiểm tra. Nơi chưa có cơ chế chặn đáng tin cậy, ưu tiên quyền chỉ đọc và chuyển bản nháp cho người có quyền. Thiếu bằng chứng cũ không chứng minh đã ghi trái phép.

## Đợt 2 · Từ retest tới release

### D4 · Nối kết quả và bằng chứng

Đã triển khai cục bộ, xem [cách dùng](RUN-WORKFLOW.md#ket-qua). Phần dưới là thiết kế ban đầu.

Chuẩn hóa đầu ra dùng chung cho Lite, 5a, 5b, retest và report. Ghi case ID, role, variant, nhánh, run gốc, run mới, build, phiên bản expected, thời điểm và evidence. Giữ từng nhánh để điều tra. Chỉ tính một lần mỗi case/role/variant trong báo cáo chung và yêu cầu đủ các nhánh bắt buộc trước khi PASS.

- Phân biệt báo cáo riêng run và tổng hợp release. Ví dụ có 100 case, retest 5 case đều PASS thì báo 5/5 của run đó. 95 case còn lại cần đánh giá khả năng dùng lại kết quả theo build và phạm vi thay đổi.
- Expected đổi, thiếu evidence hoặc hai nguồn mâu thuẫn thì đánh dấu cần đối soát. Phân biệt lỗi còn tái hiện, hết lỗi, bị chặn và chưa chạy. Không tự đóng Jira.
- Nghiệm thu từ JSON retest đến Markdown không nhập tay lại. Có thể truy ngược từng kết luận tới nguồn. Thử cả UI PASS nhưng backend FAIL, và bug chưa xác minh trạng thái.

### D5 · Smoke sau deploy và regression theo ảnh hưởng

Khởi đầu bằng checklist smoke theo sản phẩm có owner, môi trường, build, luồng trọng yếu và điều kiện dừng. Sau đó dùng impact-analysis cho diff, AC và phụ thuộc để chọn nhóm bắt buộc, nhóm mở rộng, nhóm bỏ qua kèm lý do. Thiếu diff hoặc chưa biết phụ thuộc thì ghi giới hạn. Đầu ra là danh sách TC cho 5a/5b và rủi ro còn lại. Thử một thay đổi dùng chung nhiều module và một thay đổi giao diện cô lập.

### D6 · Review và kiến thức dùng lại

- Với TC rủi ro cao, thử Gemini viết và Sonnet trên Antigravity hoặc Codex review trong phiên độc lập. Đưa AC, TC và nguồn trước khi cho xem nhận xét cũ. Đo số lỗi thật phát hiện thêm, nhận xét sai và thời gian sửa. Claude Code Team vẫn chỉ dùng cho kế hoạch và chiến lược.
- Lưu rule đã xác nhận vào knowledge/<product>/ kèm nguồn, phiên bản, ngày hiệu lực, owner và ví dụ biên. Nếu spec mới khác rule cũ, mở Need Confirm. Mỗi bug lọt qua review tạo một mẫu hồi quy đã lọc dữ liệu cho skill liên quan. Không biến kết luận của một ticket thành quy tắc chung khi chưa xác minh.

## Đo song song từ đợt 1

### D7 · Đo thời gian và token đúng lượt

Gắn ticket, task_id, run_id với phiên và khoảng sự kiện từ lúc nhận việc. Xác minh schema thực tế trên từng CLI bằng một lượt có số đo đối chứng. Chỉ trích metadata cần thiết. Không sao chép transcript. Một phiên có nhiều ticket không được phân bổ theo thời gian đơn thuần. Để riêng lượt không gán chắc chắn.

Phân biệt số tích lũy và số từng lượt, loại sự kiện trùng, không cộng cache hai lần. Nếu chỉ có total_tokens thì giữ số tổng riêng, chưa suy ra input/output. Kiểm tra hai ticket xen kẽ, retry, reset bộ đếm, token 0, thiếu số liệu và nhập lại cùng phiên. Báo tỷ lệ lượt đo được theo agent trước khi dùng cho 6.18.

| Câu hỏi sau 1–2 tuần dùng thật | Chỉ số và quyết định |
|---|---|
| Lite có tiết kiệm thời gian không? | So trung vị phút thao tác theo loại ticket, tách giờ chờ build/BA. Nếu thời gian quản lý vượt 10% thời gian thao tác, xem lại bước gây tốn công. Đây là ngưỡng thử nghiệm. |
| Có sót việc không? | Đếm blocker quá hạn, câu hỏi không có owner và ticket thiếu việc tiếp theo. |
| Có giảm chất lượng không? | Theo dõi tỷ lệ phải làm lại, bug mở lại, bug lọt theo severity và release. Không dùng số bug tìm được đơn lẻ để đánh giá QC. |
| Đổi model có đáng không? | So token và thời gian đến khi đầu ra được chấp nhận, gồm retry và bàn giao, trên cùng bộ mẫu. Ghi tỷ lệ thiếu và tách theo nhà cung cấp. |

## Lưu trữ và phạm vi

Ưu tiên bản sao lưu cục bộ có kiểm soát truy cập cho HANDOFF, quyết định và evidence cần giữ. Thử khôi phục một ticket trước khi áp dụng rộng. Chưa đưa work/ lên remote. Chỉ cân nhắc tự gọi CLI sau khi luồng thủ công ổn định và có số đo cho thấy bàn giao vẫn tốn công.
