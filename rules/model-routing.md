# Chọn agent và model cho công việc QC

Áp dụng cho từng phần việc có thể kiểm chứng riêng. Người dùng chọn và khởi chạy agent. Quy tắc này chỉ đưa ra đề xuất. Tuân thủ [AGENTS.md](../AGENTS.md) và [chính sách quota](../config/quota-policy.yaml). Model cụ thể cho từng bước nằm ở [bảng phân công](model-matrix.md).

## 1. Kiểm tra điều kiện trước khi xét model

Đọc mục tiếp tục, tiến độ và nhật ký liên quan trong `work/<TICKET>/HANDOFF.md`. Nếu là ticket mới, dùng [mẫu bàn giao](../templates/ticket/HANDOFF.md). Ghi bước, thao tác, kết quả cần đạt, nguồn AC, phiên bản file, môi trường, build, vai trò và quyền cần dùng. Kiểm tra file tồn tại. Nếu yêu cầu khác bước hiện hành, ghi rõ đây là lượt rà lại hay công việc mới.

| Điều kiện | Quyết định |
|---|---|
| Chưa rõ lần ghi trước thành công hay chưa | Không thử ghi lại hoặc chuyển cho agent khác ghi lại. Đối chiếu ID, trạng thái và bằng chứng bằng MCP chỉ đọc. Nếu chưa xác minh được, ghi `BLOCKED`. |
| Cần ghi bên ngoài | Chỉ trên testing/staging theo phạm vi cho phép. Trình bày bản xem trước, đích, thay đổi và tác động. Chờ xác nhận riêng cho thao tác đó. Có thể soạn nháp cục bộ. |
| Thiếu quyết định nghiệp vụ | Ghi `Need Confirm` kèm câu hỏi, nguồn mâu thuẫn, người quyết định và TC bị ảnh hưởng. Đánh dấu ⛔ cho phần phụ thuộc. |
| Thiếu build, quyền, dữ liệu, công cụ hoặc phiên đúng vai trò | Loại ứng viên thiếu điều kiện. Nếu không còn ứng viên, ghi `BLOCKED`, người hỗ trợ và điều kiện mở lại. Không dùng agent khác để vượt quyền. |

Chỉ dùng MCP đã cấu hình cho Jira, Sheets, Confluence và DB. Đối chiếu [danh mục](../config/models.yaml) với phiên thực tế. Có tên MCP chưa chứng minh quyền. UI cần browser và phiên đăng nhập đúng vai trò. Backend cần đúng môi trường, MCP và hợp đồng chạy của flow. Giữ riêng các nhánh độc lập, ví dụ vẫn kiểm cấu trúc CSV khi nhánh UI bị chặn.

## 2. Chọn cấp cho từng phần

Tách phép kiểm có đáp án xác định trước. Với phần cần phán đoán, xét rủi ro L3 trước khi cân nhắc L1 hay L2.

| Cấp | Dấu hiệu | Đầu ra để kiểm tra |
|---|---|---|
| L0 | Có thuật toán và tiêu chí cố định | Script trả số dòng, ID trùng, trường thiếu hoặc sai schema. Agent và model để `null`. |
| L3 | Có thể chấm sai luồng chính, tác động nhiều bản ghi, sai giá hoặc quyết định release | Đối chiếu từng nhánh với AC và bằng chứng, nêu tác động và phần chưa thể kết luận. |
| L1 | Chép, trích hoặc tóm tắt nội dung rõ ràng | Đối chiếu lại ID, giá trị và nguồn, không suy diễn. |
| L2 | Phải kết hợp nhiều điều kiện, thiết kế TC hoặc phân tích luồng thông thường | Có mapping AC → TC, expected quan sát được và case biên. |

L0 chỉ bao gồm phần script độc lập. Ghi token riêng nếu LLM đọc kết quả hoặc gọi MCP. L3 có thể phân tích mâu thuẫn nhưng không thay BA quyết định.

## 3. Chọn trong số ứng viên đủ điều kiện

1. Áp dụng phân công của người dùng và yêu cầu review độc lập. Chỉ dùng Claude Code cho test plan và chiến lược ở bước 2. Antigravity có thể dùng model Claude ở mọi bước được giao. Ưu tiên Gemini trên Antigravity cho yêu cầu, TC, review độc lập, UI và báo cáo. Codex phụ trách dữ liệu, backend và bug. Với review chéo, ưu tiên phiên độc lập với người viết.
2. Dùng cấp thấp nhất đạt tiêu chí cho loại việc đó theo [benchmark](../docs/review/2026-12-16-benchmark-model.md). Đối chiếu ID, mức suy luận hỗ trợ và quyền chạy thực tế. Khi chưa có bằng chứng, đề xuất cấp mục tiêu, giữ `model_id: null` và ghi điều cần xác minh trong `missing`. Không gán cấp theo tên model. Chỉ chọn dự phòng đã qua cùng điều kiện.
3. Mở phiên mới cho mỗi bước bằng `scripts/brief.py`. Chỉ dùng tiếp phiên cũ khi cùng ticket, cùng bước và vừa làm xong. Xét quota **đã dùng** theo cửa sổ hạn chế nhất, rồi so chi phí đọc lại và bàn giao. Nếu ngang nhau, dùng phân vai mặc định. Kiểm tra quota dùng chung trước khi đổi. Không giảm cấp công việc rủi ro cao.

| Quota đã dùng | Cách xử lý |
|---|---|
| Dưới 50% | Ưu tiên chuyên môn và context phù hợp. |
| 50% đến dưới 75% | Tách thêm phần kiểm được bằng L0 hoặc L1. |
| 75% đến dưới 90% | So chi phí chuyển với việc giữ phiên hiện tại. |
| 90% đến dưới 100% | Dành phần còn lại cho việc quan trọng cần đúng công cụ hoặc model. |
| 100% | Lưu tiến độ, chọn dự phòng đủ điều kiện còn quota hoặc chờ reset. |
| `unknown` | Dựa trên năng lực, quyền và context. Không giả định còn quota. |

## 4. Khi kết quả chưa đạt

So với tiêu chí đầu ra. Nếu đủ nguồn nhưng phân tích sai, chỉ chuyển ID bị lệch, expected, kết quả hiện tại, đoạn nguồn và câu hỏi cụ thể lên cấp cao hơn. Chuyển thẳng L3 khi phát hiện rủi ro trọng yếu. Nếu thiếu bằng chứng, dừng phần phụ thuộc theo mục 1. Không lặp lại cùng yêu cầu khi không có bằng chứng mới. Khi đã ở L3 mà vẫn chưa thể kết luận, chuyển câu hỏi cho người phụ trách.

Thêm vào nhật ký HANDOFF theo mẫu hiện hành. Ghi riêng đề xuất và thực tế, gồm agent, cấp, ID và effort nếu có, lý do, quota, file nguồn, kết quả, phần còn thiếu, người xử lý và bước tiếp. Giữ phiên bản cũ. Đọc lại HANDOFF trước khi cập nhật nếu chạy song song.

## 5. Nghiệm thu offline ngày 16/12/2026

Đây là kiểm tra thủ công quy tắc, chưa chạy router hoặc benchmark model.

| Tình huống và nguồn | Quyết định đã đối chiếu |
|---|---|
| Kiểm ID trong [findings của 9513](../work/YNMPECA-9513/review-01/02-findings.csv) | L0. Đọc bằng Python CSV với UTF-8 BOM, 2 dòng, F1 và F2, không rỗng, không trùng. Chỉ kết luận về ID. |
| Mô phỏng từ mẫu benchmark 08-F01 Mobile Price. Khi review L2, bản gộp bỏ assertion phân biệt xử lý lại với thoát sớm khi DONE. | L3 vì có thể chấm sai luồng chính. Chuyển riêng hai nhánh, assertion trước và sau gộp cùng nguồn điều kiện DONE. Đề xuất Codex review độc lập nếu không phải người viết. Giữ model_id null chờ benchmark. Nếu chưa có quy tắc DONE, hỏi BA và dừng kết luận. |
| [9513 bước 5b](../work/YNMPECA-9513/HANDOFF.md) chỉ có kết quả offline | `BLOCKED`. Thiếu build testing/staging và hai tài khoản vai trò. Chờ người dùng cung cấp, chưa chọn model, không chạy lại hoặc ghi PASS/FAIL. Vẫn kiểm được CSV. |
| Mô phỏng tạo bug bị timeout | Giữ bản nháp, tra cứu issue qua Jira MCP trước khi thử lại. Nếu chưa xác định được kết quả, giữ `BLOCKED` kể cả khi agent dự phòng còn quota. |
