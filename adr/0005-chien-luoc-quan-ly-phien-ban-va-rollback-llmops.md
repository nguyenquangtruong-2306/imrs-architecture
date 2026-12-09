# ADR-0005: Chiến lược quản lý phiên bản mô hình, prompt và rollback LLMOps nội bộ

## Status

Accepted (2026-12-09)

## Context

Hệ thống IMRS vận hành hoàn toàn trong mạng nội bộ bệnh viện (`TC01`, `TC03`) trên 1 GPU RTX 4090 (`TC02`). Trong quá trình vận hành dài hạn, đội ngũ kỹ thuật cần thường xuyên cập nhật phác đồ PDF (kho 5.000 tài liệu), tinh chỉnh prompt hệ thống và nâng cấp trọng số mô hình lượng tử hóa mà không làm suy giảm độ trễ `TTFT < 1,5 giây` (`QA01`) hay gây sai lệch câu trả lời lâm sàng.

## Decision

Áp dụng quản lý phiên bản đồng bộ theo ba thành phần độc lập trong mạng nội bộ:

1. Quản lý trọng số mô hình (Primary LLM, Fallback LLM, Embedding) bằng MLflow Model Registry nội bộ với các alias `staging`, `production`, `archived` và kiểm tra mã băm SHA-256.
2. Quản lý tệp prompt và cấu hình chunking trong kho Git nội bộ gắn thẻ ngữ nghĩa (semantic tags), bắt buộc vượt qua bộ câu hỏi chuẩn (Golden Set 120 mẫu) và phê duyệt phát hành trước khi triển khai canary 10%.
3. Dùng cơ chế blue/green collection alias trên Qdrant (`protocols_active` trỏ sang `protocols_vN`), giữ bản cũ tối thiểu 14 ngày để hỗ trợ rollback tức thì dưới 2 phút mà không phải tái lập chỉ mục 5.000 PDF.

## Alternatives Considered

1. **Ghi đè trực tiếp tệp mô hình và collection Qdrant đang chạy:**
   - *Lý do loại bỏ:* Nếu bản cập nhật mới gây lỗi hoặc suy giảm chất lượng, không thể quay lại phiên bản ổn định ngay lập tức và phải tốn hàng giờ nạp lại 5.000 tài liệu PDF.
2. **Dùng nền tảng quản lý mô hình đám mây (Weights & Biases Cloud / LangSmith Cloud):**
   - *Lý do loại bỏ:* Vi phạm ràng buộc dữ liệu nội bộ (`TC01`, `TC03`) và phát sinh chi phí định kỳ ngoài ngân sách 15.000 USD (`BC01`).

## Consequences

### Hệ quả tích cực

- Cho phép rollback nhanh phiên bản prompt, chỉ mục Qdrant và cấu hình mô hình trong vòng dưới 2 phút khi phát hiện tỷ lệ fallback tăng cao hoặc chất lượng câu trả lời suy giảm trong giai đoạn canary.
- Mọi thay đổi mô hình, prompt và đợt phát hành đều có mã phiên bản và lưu vết đầy đủ trong `AuditLog`, phục vụ công tác kiểm định lâm sàng bệnh viện (`BC02`).

### Hệ quả tiêu cực và rủi ro (phân tích bổ sung)

- **Tăng dung lượng lưu trữ tạm thời gấp đôi trên Qdrant và đĩa cục bộ:** Giữ song song hai collection (`protocols_v1` và `protocols_v2`) cùng nhiều bản trọng số LLM (mỗi bản lượng tử hóa ~8–14 GB) tiêu tốn thêm đáng kể dung lượng RAID-10 và RAM trên nút cơ sở dữ liệu; cần chính sách dọn dẹp tự động các phiên bản quá 14 ngày.
- **Thời gian nạp lại VRAM khi rollback trọng số LLM:** Dù đổi alias Qdrant và Git tag prompt chỉ mất vài giây, việc tải lại tệp trọng số LLM cũ lên 24GB VRAM của RTX 4090 có thể tốn 30–60 giây; trong khoảng chuyển giao này `CircuitBreaker` phải chủ động định tuyến tạm sang `Fallback LLM Worker` để giữ liên tục dịch vụ.

### Việc cần làm tiếp theo

- Thiết lập tác vụ dọn dẹp định kỳ xóa các collection Qdrant quá 14 ngày và chỉ giữ tối đa 2 bản trọng số LLM cũ gần nhất trong kho nội bộ.
- Diễn tập rollback thử trên môi trường kiểm thử trước khi nghiệm thu lâm sàng tháng thứ 4.
