# ADR-0005: Chiến lược quản lý phiên bản mô hình, prompt và rollback LLMOps nội bộ

## Status

Proposed (2026-12-09)

## Context

Hệ thống IMRS vận hành hoàn toàn trong mạng nội bộ bệnh viện (`TC01`, `TC03`) trên 1 GPU RTX 4090 (`TC02`). Trong quá trình vận hành dài hạn, đội ngũ kỹ thuật cần thường xuyên cập nhật phác đồ PDF (kho 5.000 tài liệu), tinh chỉnh prompt hệ thống và nâng cấp trọng số mô hình lượng tử hóa mà không làm suy giảm độ trễ `TTFT < 1,5 giây` (`QA01`) hay gây sai lệch câu trả lời lâm sàng.

## Decision

Áp dụng quản lý phiên bản đồng bộ theo ba thành phần độc lập trong mạng nội bộ:

1. Quản lý trọng số mô hình (Primary LLM, Fallback LLM, Embedding) bằng MLflow Model Registry nội bộ với các alias `staging`, `production`, `archived`.
2. Quản lý tệp prompt và cấu hình chunking trong kho Git nội bộ gắn thẻ ngữ nghĩa (semantic tags).
3. Dùng cơ chế blue/green collection alias trên Qdrant (`protocols_active` trỏ sang `protocols_vN`), giữ bản cũ tối thiểu 14 ngày để hỗ trợ rollback tức thì dưới 2 phút.

## Alternatives Considered

1. **Ghi đè trực tiếp tệp mô hình và collection Qdrant đang chạy:**
   - *Lý do loại bỏ:* Nếu bản cập nhật mới gây lỗi hoặc suy giảm chất lượng, không thể quay lại phiên bản ổn định ngay lập tức và phải tốn hàng giờ nạp lại 5.000 tài liệu PDF.
2. **Dùng nền tảng quản lý mô hình đám mây (Weights & Biases Cloud / LangSmith Cloud):**
   - *Lý do loại bỏ:* Vi phạm ràng buộc dữ liệu nội bộ (`TC01`, `TC03`) và phát sinh chi phí định kỳ ngoài ngân sách 15.000 USD (`BC01`).
