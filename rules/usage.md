# Ghi và đọc số liệu QC

Mỗi ticket có một file cục bộ `work/<TICKET>/usage-log.jsonl`, nằm ngoài Git. Ticket mới được tạo kèm file trống. Ticket cũ cần có HANDOFF.md, lần ghi đầu sẽ tạo log. Chạy từ gốc repo bằng Python 3.10+ trên macOS hoặc Linux. `usage-report.py` chỉ nhận metadata do người dùng hoặc agent cung cấp, không truy vấn tài khoản, đọc lịch sử chat hay gọi model.

## Xem báo cáo

```bash
python3 scripts/usage-report.py --ticket YNMPECA-9513
```

- `runs` là số lượt duy nhất trong ticket. `duplicates` đếm bản trùng trong đầu vào lần đọc đó. Gửi lại cùng lượt không thêm dòng. Trùng mã khác nội dung sẽ dừng.
- `groups` tách theo task, agent và nhà cung cấp. `outcomes` tính cả thất bại và thử lại. Một task có thể xuất hiện ở nhiều nhóm. Không cộng chéo các cách tính token.
- `measured_sums` chỉ cộng giá trị đo được. `null` là chưa đo, 0 là số đo bằng 0. `missing_runs` đếm số lượt thiếu từng chỉ số. Tổng token chỉ tính lượt đủ input và output. Khi còn thiếu, tổng này chỉ phản ánh một phần.
- `quota` dùng mẫu mới nhất từng cửa sổ của cùng agent và provider trong ticket, bỏ mẫu quá hạn reset hoặc ở tương lai khi chọn ngưỡng. Khi thiếu số liệu, xem `incomplete` và mốc đo trước khi dùng. Nếu không có mẫu hợp lệ, action là `unknown`. Log trống không có nhóm quota. Đây là ảnh chụp theo thời điểm, cần kiểm tra lại trước khi chuyển agent, nhất là khi đổi tài khoản hoặc không có giờ reset.
- Dùng [chính sách quota](../config/quota-policy.yaml) theo phần trăm **đã dùng** lớn nhất. Không đổi phần trăm ra token. Kiểm tra quota dùng chung, quyền và chi phí bàn giao theo [quy tắc điều phối](model-routing.md). Giữ cấp cần thiết cho việc rủi ro cao.

## Xem token theo phiên

```bash
python3 scripts/session-usage.py --days 7
python3 scripts/session-usage.py --ticket YNMPECA-9513 --json
```

`session-usage.py` đọc file phiên của Claude Code, Codex và Antigravity trên máy. Script chỉ lấy số token, model, thời điểm và mã ticket. Không in, không lưu nội dung chat và không ghi vào usage-log.

- Input đã gồm cache ở cả ba agent. Cột **Không cache** là phần model phải đọc mới.
- Phiên được gắn cho một ticket khi ít nhất 80% số dòng có mã ticket nhắc đúng ticket đó. Còn lại báo là gộp nhiều ticket.
- Cảnh báo context lớn khi trung bình trên 100k mỗi lượt gọi. Khi thấy cảnh báo, đóng phiên và mở phiên mới bằng `scripts/brief.py`.
- Số phút không tính quãng nghỉ trên 5 phút, nên chỉ là ước tính. Số liệu theo phiên, chưa tách theo bước hay lượt chạy.

## Ghi một lượt

Dùng mã nội bộ, không dán prompt, log thô, thông tin khách hàng, khóa hoặc dữ liệu đăng nhập vào bất kỳ trường nào. Ví dụ JSON giả lập dưới đây chỉ để tham khảo. Thay bằng số đo thật trước khi ghi. Không nhập ví dụ vào ticket thật.

```json
{
  "time": "2026-12-16T15:20:00+07:00",
  "task_id": "TC-01",
  "run_id": "TC-01-r2",
  "step": "3",
  "skill": "write-test-cases",
  "agent": "claude_code",
  "provider": "anthropic",
  "recommended_model": null,
  "actual_model": "claude-sonnet-5-5",
  "tier": "L2",
  "effort": "medium",
  "input_tokens": 1200,
  "output_tokens": 300,
  "cache_tokens": 400,
  "usage_source": "cli",
  "duration_ms": 8200,
  "result": "accepted",
  "switch_reason": "retry",
  "quota": [
    {"window": "5h", "used_percent": 76, "source": "usage_app", "measured_at": "2026-12-16T15:20:00+07:00", "reset_at": null}
  ]
}
```

Lưu metadata đã kiểm tra vào file ngoài repo rồi nhập một lượt.

```bash
python3 scripts/usage-report.py --ticket YNMPECA-9513 --append < /duong/dan/luot.json
```

| Trường | Quy ước |
|---|---|
| time, task_id, run_id, step, skill | Bắt buộc. ISO 8601 có múi giờ. Giữ task_id khi thử lại, đổi run_id mỗi lần chạy thực tế. Dùng chuỗi cho step. |
| agent, provider | Bắt buộc. codex, claude_code, antigravity hoặc script. Provider openai, anthropic, google, local hoặc unknown. |
| result | Bắt buộc. accepted, failed, blocked, rework hoặc pending là kết quả công việc QC. Một lượt phát hiện bug đúng vẫn có thể được chấp nhận. |
| recommended_model, actual_model, tier, effort | ID đề xuất và ID đã chạy, cấp L0–L3 và mức suy luận thực tế. Để null khi chưa biết. |
| input_tokens, cache_tokens, output_tokens | Input **đã gồm** cache. Cache là phần con, không cộng lần nữa. Nếu nguồn tách riêng, chỉ gộp thành input khi biết rõ các thành phần không trùng. Không rõ thì để null chỉ số liên quan. |
| duration_ms, usage_source | Thời lượng mili giây. Nguồn cli, dashboard, usage_app, api hoặc manual. Chỉ ghi số liệu riêng từng lượt, không nhập bộ đếm tích lũy. |
| switch_reason | quota, quality, tools, review, risk, retry, other hoặc null. Ghi diễn giải trong HANDOFF nếu cần. |
| quota | null khi không đo. Mỗi cửa sổ cần window (5h, 7d, daily, weekly, monthly...), source và measured_at. Dùng tên nhất quán cho cùng cửa sổ. used_percent từ 0 tới 100 hoặc null, reset_at có múi giờ hoặc null. |

Cấu hình quota dùng cú pháp JSON tương thích YAML 1.2 để đọc bằng thư viện chuẩn Python. Giữ các ngưỡng tăng dần. Kiểm tra bằng `python3 -m unittest discover -s tests`.

## Ghi tối giản

```bash
python3 scripts/usage-report.py --ticket TEST-1 --append-min <<'JSON'
{"task_id":"QC-01","run_id":"QC-01-r1","step":"3","skill":"write-test-cases","agent":"codex","result":"accepted"}
JSON
```

Lệnh thêm thời điểm có múi giờ và provider unknown khi chưa có. Có thể gửi các trường số đo đúng schema. Gửi lại cùng run_id và nội dung bỏ qua lần ghi trùng. Router cảnh báo khi log lỗi, quota bị ảnh hưởng về unknown trừ khi có số đo hợp lệ cho thấy đã cạn. Báo cáo đầy đủ vẫn kiểm schema nghiêm ngặt.
