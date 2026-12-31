# Các lần review

Mỗi lần review bộ QC Skills là một file trong thư mục này, mới nhất nằm trên cùng.

| Ngày | Review | Kết luận |
|---|---|---|
| 24/12/2026 | [Workflow và kết quả retest](2026-12-24-workflow.md) | 5 trường hợp có thể báo PASS hoặc hết lỗi sai. Đã sửa cả 5 trong ngày |
| 21/12/2026 | [MCP, plugin và quyền trên ba agent](2026-12-21-mcp-va-quyen.md) | 14 server QC đã có trên cả ba agent. Quyền theo từng ticket, bảng và flow chưa kiểm |
| 16/12/2026 | [Benchmark model vòng 1](2026-12-16-benchmark-model.md) | Mỗi cách chạy đạt 2/3 mẫu. Chưa đủ căn cứ để tự động điều phối |

## Thêm một lần review

1. Chép mẫu và đặt tên theo ngày, chủ đề.

   ```bash
   cp docs/review/TEMPLATE.md docs/review/2026-12-31-ten-chu-de.md
   ```

2. Điền phần đã xem, nhận xét và kết luận.
3. Thêm một dòng vào bảng trên. Nhận xét nào cần làm thì thêm vào [Roadmap](../ROADMAP.md#tiep-theo) kèm link về file review.

File trong thư mục này được đưa lên remote. Không ghi thông tin đăng nhập, dữ liệu khách hàng hay kết quả chi tiết của ticket. Review test case của từng ticket vẫn nằm trong `work/<TICKET>/`.
