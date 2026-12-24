# Chọn agent và model khi bàn giao QC

Đề xuất thử nghiệm ngày 21/12/2026. Phân vai theo [routing](../config/skill-routing.yaml). Model cụ thể là ứng viên để đo ở [Roadmap, mục 4.4](../docs/ROADMAP.md#model). Router chỉ đề xuất ID đã xác minh đúng cấp. Chưa có số đo chứng minh mức tiết kiệm.

## Bảng phân công

AG là Antigravity, CX là Codex, CC là Claude Code Team. Cột dự phòng áp dụng khi chuyển agent ở mức thông thường. Nếu gặp rủi ro trong cột cuối, giữ mức High khi chuyển.

| Bước | Bắt đầu | Dự phòng | Khi cần phân tích sâu hơn |
|---|---|---|---|
| 1 · Rà yêu cầu | AG Neon Low trích AC, Medium đối chiếu | CX Astra Medium | BA và Dev mâu thuẫn → AG Sonnet High, ghi Need Confirm cho quyết định còn thiếu |
| 2 · Kế hoạch và chiến lược | CC Sonnet Medium | AG Neon Medium | Nhiều dịch vụ hoặc phạm vi release chưa rõ → AG Opus High |
| 3 · Viết TC | AG Neon Medium | CX Astra Medium | Giá WS/MS hoặc chuyển trạng thái phức tạp → AG Sonnet High |
| 3b · Review TC | Script kiểm cấu trúc, AG Neon Medium ở phiên độc lập | CX Astra Medium | Sai expected hoặc thiếu AC trọng yếu → AG Sonnet High |
| 4 · Dữ liệu | CX Astra Medium, script kiểm fixture | AG Neon Medium | Lịch sử hiệu lực hoặc mapping nhiều DB → CX Astra High |
| 5a · Backend | Script đối soát, CX Astra Medium phân tích sai lệch | AG Neon Medium | Lệch giá, version hoặc chưa rõ tác động ghi → CX Astra High, đọc lại trước khi thử tiếp |
| 5b · UI | AG Neon Medium | CX Astra Medium có browser | UI mâu thuẫn bằng chứng nghiệp vụ → AG Sonnet High |
| 6 · Bug Jira | Script kiểm trường, CX Astra Low soạn nháp | AG Neon Low | Nâng Medium khi khó tái hiện, High khi chưa rõ ảnh hưởng hoặc nguyên nhân phức tạp |
| 7 · Báo cáo | Script tính số, AG Neon Medium đánh giá | CX Astra Medium | Bug Critical, thiếu coverage luồng chính hoặc quyết định release rủi ro → AG Opus High |

Nhập ticket và chọn bước dùng script trước, AG Neon Low khi cần mapping nguồn, CX Astra Low dự phòng. Retest lọc và so sánh bằng script, chỉ giao các case được chọn theo 5a hoặc 5b.

## Khi đổi model hoặc agent

1. Dùng script cho phép tính, lọc, kiểm schema và loại trùng. Chỉ gửi phần sai lệch, AC liên quan và đường dẫn bằng chứng. Nếu có rủi ro trọng yếu, dùng High ngay cho phần đó.
2. Nếu thiếu dữ liệu, quyền, build hoặc quyết định nghiệp vụ, ghi blocker. Nếu đủ dữ liệu nhưng còn bỏ sót assertion sau một lượt đối chiếu, chuyển riêng phần đó sang High. Trên AG nếu Neon không khả dụng, thử Sonnet cùng mức. Nếu Claude trên AG không khả dụng, dùng Neon High cho phần rủi ro khi đủ năng lực. Dừng nếu không có bằng chứng mới.
3. Theo [quota đã dùng](../config/quota-policy.yaml), dưới 50% giữ agent, 50–<75% tách phần đơn giản, 75–<90% cân nhắc chuyển nếu tiết kiệm hơn đọc lại, 90–<100% chuyển việc thường và giữ hạn mức cho phần quan trọng, 100% chuyển hoặc chờ reset. Chưa có số đo thì không đoán. Kiểm tra quota có dùng chung trước khi đổi. Chỉ chọn dự phòng đủ quyền, công cụ và cấp model. Không tự mở Claude Code ngoài bước 2.
4. Khi bàn giao, ghi phiên bản nguồn, ID đã xử lý, phần còn lại, lý do đổi và link evidence vào HANDOFF. Ghi token, thời gian và lượt sửa theo [usage](usage.md). So sánh tổng chi phí đến khi đạt trên cùng mẫu.
5. Chọn model lúc mở phiên, `scripts/brief.py` in sẵn gợi ý theo bảng trên. Đổi model giữa phiên thường làm mất cache nên phải đọc lại cả phiên. Khi cần đổi, làm xong phần đang dở, cập nhật HANDOFF rồi mở phiên mới.

## Chọn trong Orca

Router đọc `orca` trong [skill-routing.yaml](../config/skill-routing.yaml). Profile xác định bước cần chạy. L1, L2, L3 lần lượt dùng low, medium, high. L0 chỉ chạy script. `orca_candidate` là cờ ứng viên cho agent được chọn, có thể xuất hiện khi `model_id` vẫn null. Tuân theo trạng thái và [quy trình mở worker](../skills/qc-pipeline/SKILL.md).

Ví dụ bước 2 thông thường dùng `--agent claude --model claude-sonnet-5-5 --effort medium`. Với AG Neon Medium, Orca dùng `--agent antigravity --model gemini-4-neon --effort medium`. Hậu tố effort trong danh sách dưới đây dành cho CLI agy.

## ID để chọn trong CLI

- AG dùng `gemini-4-neon-low`, `gemini-4-neon-medium`, `gemini-4-neon-high`, `claude-sonnet-5-5-low`, `claude-sonnet-5-5-medium`, `claude-sonnet-5-5-high`, `claude-opus-5-5-high`. Đã đối chiếu danh sách agy models ngày 21/12.
- CX dùng `gpt-6.3-astra` với effort low, medium hoặc high. CC dùng `claude-sonnet-5-5` với effort medium. Theo [danh mục cục bộ](../config/models.yaml), cần xác minh khả dụng trong phiên.
