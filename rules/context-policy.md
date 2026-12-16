# Chọn context khi bàn giao QC

Mục tiêu là đủ bằng chứng để làm đúng bước hiện tại. Áp dụng cùng [quy tắc điều phối](model-routing.md) và [quy tắc dự án](../AGENTS.md). Đường dẫn dữ liệu bên dưới tính từ `work/<TICKET>/`.

## 1. Xác định phiên bản trước khi đọc sâu

1. Mở **Tiếp tục từ đây** trong `HANDOFF.md`. Xác định bước, phạm vi, môi trường, build, vai trò và điểm chờ. Khi bị chặn, chỉ kiểm điều kiện mở lại và làm phần độc lập.
2. Đọc hàng tiến độ của bước đó và các bước cung cấp đầu vào trực tiếp. Tìm lần bàn giao gần nhất **cho đúng bước** theo thời điểm và nội dung, kể cả lượt đối soát. Không mặc định dòng cuối là mới nhất. Tách riêng 5a và 5b.
3. Theo liên kết hiện hành trong bảng, kể cả khi file nằm trong thư mục con. Đối chiếu với nhật ký, tiêu đề và nguồn bên trong file. Tên mẫu, số phiên bản lớn nhất, thời gian sửa file hay tên nhắc trong câu giao việc không đủ để thay liên kết. Với Sheet, kiểm tra cả tab, phạm vi và ID hàng.
4. Nếu một liên kết hỏng hoặc hai bản đều được chỉ định là hiện hành, tìm quyết định thay thế có bằng chứng. Nếu chưa rõ, ghi hai nguồn và hỏi người bàn giao. Không âm thầm quay về bản mẫu. Giữ nguyên đầu ra của agent khác.
5. Chọn đúng AC, TC, rule và đoạn bằng chứng. Dừng đọc khi đã xác định được đầu vào, expected, ngoại lệ và cách kiểm chứng cho phạm vi yêu cầu. Khi cần kết luận toàn bộ coverage, kiểm hết tập AC và TC trong phạm vi.

## 2. Đọc theo công việc

| Skill | Đọc trước sau HANDOFF | Khi nào mở rộng |
|---|---|---|
| review-requirements | Ticket, AC, phạm vi, quyết định BA hiện hành | Thiếu điều kiện hoặc mâu thuẫn thì mở đúng mục FRD, đặc tả Dev và lịch sử thay đổi. |
| write-test-plan | Context, rule đã chốt, rủi ro, TP hiện hành nếu sửa | Chưa rõ phụ thuộc hoặc biên release thì đọc luồng liên dịch vụ tương ứng. |
| write-test-cases | AC, rule, TP hiện hành, TC cần sửa | Mở đoạn nguồn cho từng nhánh, vai trò và giá trị biên còn thiếu expected. |
| review-test-artifacts | AC gốc và TP/TC hiện hành | Tự ghi nhận kết quả trước khi đọc review cũ. Mở quyết định BA để giải quyết chênh lệch. |
| test-data-generator | TC đã chọn, điều kiện trước, expected, fixture và hướng dẫn dữ liệu | Tra schema, mapping và thời gian hiệu lực khi chưa đủ căn cứ để tạo dữ liệu. |
| execute-testcases | TC, fixture, expected, runbook và hợp đồng chạy đúng flow | Khi có sai lệch, lọc query và log theo ID, build và khoảng thời gian. |
| test-ui | Build, vai trò, TC, fixture, expected và hướng dẫn UI | Khi cần, mở đúng ảnh, trace hoặc bằng chứng nghiệp vụ liên quan. |
| generate-jira-bugs | Case lỗi, expected, actual, evidence và task liên kết | Kiểm tra trùng hoặc mở nguồn sai lệch nếu tác động chưa rõ. |
| Báo cáo cuối | Tập case trong phạm vi, kết quả từng nhánh, bằng chứng, điểm chờ | Đối soát theo ID nếu tổng lệch, thiếu evidence hoặc có rủi ro chưa xử lý. |

Không đưa toàn bộ log, nội dung chat, dump dữ liệu hay thông tin đăng nhập vào bàn giao. Chỉ chuyển ID, đường dẫn, mục cần đọc và câu hỏi chưa giải quyết. Không bỏ qua quy tắc bắt buộc của skill để giảm token.

## 3. Tái sử dụng nguồn dài

Chỉ tạo file trong `context/` khi có nhu cầu dùng lại. Với tác vụ ngắn, dẫn thẳng tới nguồn. Không yêu cầu tạo đủ năm file.

| File | Nội dung |
|---|---|
| `source-index.json` | Mỗi mục có ID, nguồn, phiên bản, vị trí, ID rule và nơi dùng lại. |
| `business-rules.md` | Điều kiện, ngoại lệ, expected và ID nguồn. |
| `technical-flow.md` | Các bước, dịch vụ, bảng, khóa đối soát và nguồn. |
| `decisions.md` | Quyết định đã chốt, người xác nhận, thời điểm, nguồn và quyết định bị thay thế. Tách riêng câu hỏi còn mở. |
| `glossary.md` | Thuật ngữ dễ nhầm, nghĩa trong phạm vi ticket và nguồn. |

Ví dụ cấu trúc chỉ mục cục bộ. Thay giá trị minh họa bằng SHA-256 thực trước khi dùng.

```json
{
  "sources": [
    {
      "id": "tc-sync",
      "path": "02-test-cases-v2.md",
      "version": "v2",
      "sha256": "<64 ký tự hex>",
      "section": "TC_SYNC_001–005",
      "rules": ["US-06-AC-07", "BR-25", "A1"],
      "used_by": ["context/business-rules.md"]
    }
  ]
}
```

### Kiểm tra trước khi dùng lại

- Đối chiếu lại đường dẫn từ HANDOFF. Với file local, chạy `shasum -a 256 "02-test-cases-v2.md"` từ thư mục ticket và so cột đầu với `sha256`. Đổi đường dẫn, phiên bản hoặc nội dung đều cần kiểm lại, kể cả khi tên file giữ nguyên.
- Với nguồn ngoài, dùng MCP tương ứng để so ID, phiên bản hoặc mốc cập nhật. Với Sheet, nếu thiếu phiên bản, đọc lại đúng vùng và so nội dung, bao gồm tiêu đề, ID và thứ tự cột. Không dùng ngày tải bản tóm tắt làm phiên bản nguồn.
- Khi phát hiện thay đổi, tạm ngừng dùng phần tóm tắt liên quan. So lại đoạn nguồn, lần theo `rules` và `used_by` tới TC, fixture và kết quả bị ảnh hưởng. Nếu chưa khoanh được phạm vi, rà lại toàn bộ phần phụ thuộc nguồn đó. Chỉ cập nhật chỉ mục sau khi kiểm xong. Giữ nguyên các nguồn độc lập.
- Nếu không xác minh được, ghi rõ phần chưa kiểm, người cần hỗ trợ và điều kiện tiếp tục. Không dùng bản cũ để chốt PASS/FAIL. Khi bàn giao, ghi phiên bản đã dùng, ID đã kiểm, phần phải kiểm lại và bước kế tiếp trong nhật ký.

## 4. Đối chiếu offline với YNMPECA-9513

- Bước 1 dùng `requirements-01/00-context.md`. Bước 2 và 3 dùng `01-test-plan-v2.md` và `02-test-cases-v2.md`.
- Bước 5b còn chờ build, hai tài khoản và xác minh định dạng ID. Kiểm điều kiện trước khi đọc fixture hoặc mở browser. Kết quả UI thuộc `04-results-ui.md`.
- Bước 7 dùng `04-results-v2.md` theo liên kết bảng và nội dung đối soát v2. Câu giao việc có tên `04-results.md` chưa đủ để đổi bản. Kết quả offline không chứng minh sản phẩm đã chạy thành công.
