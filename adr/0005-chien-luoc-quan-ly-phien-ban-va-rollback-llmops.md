# ADR-0005: Chiến lược quản lý phiên bản mô hình, prompt và rollback LLMOps nội bộ

## Status

Accepted (2026-12-09)

## Context

Hệ thống IMRS vận hành hoàn toàn trong mạng nội bộ bệnh viện (`TC01`, `TC03`) trên 1 GPU RTX 4090 (`TC02`). Trong quá trình sử dụng lâu dài, đội ngũ kỹ thuật cần thường xuyên cập nhật kho 5.000 tệp phác đồ PDF, tinh chỉnh prompt hệ thống và nâng cấp trọng số mô hình lượng tử hóa mà không làm vượt ngưỡng độ trễ `TTFT < 1,5 giây` (`QA01`) hay gây sai lệch câu trả lời lâm sàng.

## Decision

Áp dụng quản lý phiên bản đồng bộ cho ba thành phần độc lập trong mạng nội bộ:

1. Quản lý trọng số mô hình (Primary LLM, Fallback LLM, Embedding) bằng MLflow Model Registry nội bộ với các alias `staging`, `production`, `archived` và kiểm tra mã băm SHA-256.
2. Quản lý tệp prompt và cấu hình chunking trong kho Git nội bộ gắn thẻ phiên bản ngữ nghĩa (semantic tags), bắt buộc vượt qua bộ câu hỏi chuẩn (Golden Set 120 mẫu) và phê duyệt phát hành trước khi triển khai canary 10%.
3. Dùng cơ chế blue/green collection alias trên Qdrant (`protocols_active` trỏ sang `protocols_vN`), giữ bản cũ tối thiểu 14 ngày để quay lại bản cũ trong dưới 2 phút mà không phải lập lại chỉ mục 5.000 PDF.

## Alternatives Considered

1. **Ghi đè trực tiếp tệp mô hình và collection Qdrant đang chạy:** Loại bỏ vì nếu bản cập nhật mới phát sinh lỗi hoặc suy giảm chất lượng, không thể quay lại phiên bản ổn định ngay mà phải mất nhiều giờ nạp lại 5.000 tài liệu PDF.
2. **Dùng nền tảng quản lý mô hình đám mây (Weights & Biases Cloud, LangSmith Cloud):** Loại bỏ vì vi phạm ràng buộc dữ liệu nội bộ (`TC01`, `TC03`) và tốn chi phí định kỳ ngoài ngân sách 15.000 USD (`BC01`).

## Consequences

### Hệ quả tích cực

- Cho phép rollback nhanh phiên bản prompt, chỉ mục Qdrant và cấu hình mô hình trong vòng dưới 2 phút khi tỷ lệ fallback tăng cao hoặc chất lượng câu trả lời giảm ở giai đoạn canary.
- Mọi thay đổi mô hình, prompt và đợt phát hành đều gắn phiên bản và lưu vết trong `AuditLog`, phục vụ công tác kiểm định lâm sàng bệnh viện (`BC02`).

### Hệ quả tiêu cực và rủi ro

- Giữ song song hai collection Qdrant (`protocols_v1` và `protocols_v2`) cùng nhiều bản trọng số LLM (mỗi bản lượng tử hóa khoảng 8-14 GB) làm tăng gấp đôi dung lượng lưu trữ tạm thời trên RAID-10 và tốn thêm RAM trên máy chủ dữ liệu; cần lịch dọn dẹp tự động các bản quá 14 ngày.
- Dù đổi alias Qdrant và Git tag prompt chỉ mất vài giây, việc tải lại tệp trọng số LLM cũ lên 24GB VRAM của RTX 4090 vẫn mất khoảng 30-60 giây; trong lúc nạp lại, `CircuitBreaker` phải chủ động chuyển tạm lưu lượng sang `Fallback LLM Worker` CPU để không gián đoạn dịch vụ.

### Việc cần làm tiếp theo

- Thiết lập tác vụ dọn dẹp định kỳ xóa các collection Qdrant quá 14 ngày và chỉ giữ tối đa 2 bản trọng số LLM cũ gần nhất trong kho nội bộ.
- Diễn tập rollback thử trên môi trường kiểm thử trước khi nghiệm thu lâm sàng tháng thứ 4.
