# ADR-0001: Chọn kho lưu trữ vector cho phân hệ RAG

## Status

Accepted (2026-12-09)

## Context

Phân hệ "Trợ lý tra cứu phác đồ" của hệ thống IMRS cần lập chỉ mục và tìm kiếm ngữ nghĩa trên khoảng 5.000 tài liệu PDF nội bộ của bệnh viện (ước tính 60.000–150.000 đoạn văn bản sau khi chunking). Kho tài liệu gồm hai mức truy cập khác nhau (`doctor` và `patient`), đòi hỏi lọc metadata chính xác ngay trong lúc truy vấn.

Quyết định phải tuân thủ các ràng buộc và ASR từ Lab 1–2:

- **TC01 & TC03:** Toàn bộ dữ liệu y tế, tài liệu phác đồ và chỉ mục vector phải nằm hoàn toàn trong mạng nội bộ bệnh viện (on-premise), tuyệt đối không gửi ra dịch vụ đám mây.
- **QA01:** Trong điều kiện 100 kết nối đồng thời, tổng độ trễ truy xuất và bắt đầu phản hồi (TTFT) phải dưới 1,5 giây.
- **QA02:** Đảm bảo 0% rò rỉ dữ liệu trái phép giữa các vai trò.
- **BC01 & BC02:** Ngân sách tối đa 15.000 USD, hoàn thành kiểm thử lâm sàng trong 4 tháng.
- **Tính nhất quán kiến trúc (Lab 2):** Thiết kế tĩnh ở Lab 2 đã tách `VectorDBConnector` riêng biệt khỏi `RelationalDBConnector` để cách ly tải tìm kiếm vector với `PostgreSQL`.

## Decision

Chọn **Qdrant phiên bản mã nguồn mở (Apache 2.0) tự triển khai trên máy chủ nội bộ bệnh viện**, kết nối từ `IMRS Backend` qua giao thức gRPC thông qua lớp bao `VectorDBConnector`.

Cấu hình áp dụng:

- Tạo sẵn Payload Index kiểu `keyword` cho trường `allowed_role` (và chuẩn bị cho `department`) trước khi chạy luồng nạp tri thức để kích hoạt **Filterable HNSW**.
- Sử dụng độ đo khoảng cách **Cosine** cho các vector nhúng đã chuẩn hóa L2.
- Chạy Qdrant trên nút cơ sở dữ liệu nội bộ (tách biệt với GPU RTX 4090) để không tranh chấp VRAM với dịch vụ LLM chính.

## Alternatives Considered

1. **Dịch vụ Vector DB đám mây được quản lý (Pinecone, Qdrant Cloud):**
   - *Lý do loại bỏ:* Vi phạm trực tiếp ràng buộc cứng `TC03` vì phải đưa vector nhúng và nội dung đoạn văn bản phác đồ ra ngoài mạng nội bộ bệnh viện. Ngoài ra còn phát sinh chi phí thuê bao hàng tháng ảnh hưởng đến ngân sách dài hạn (`BC01`).
2. **pgvector mở rộng trên PostgreSQL sẵn có:**
   - *Lý do loại bỏ:* Dù pgvector 0.8+ đã có Iterative Index Scans giúp xử lý lọc `WHERE` tốt hơn và giúp giảm số dịch vụ cần vận hành, việc đặt chung truy vấn vector mật độ cao (100 kết nối đồng thời) vào cùng cụm `PostgreSQL` đang lưu hồ sơ bệnh nhân (`Patient`, `MedicalRecord`) và nhật ký kiểm toán (`AILog`) dễ gây tranh chấp CPU, bộ nhớ đệm (shared buffers) và I/O đĩa. Tách riêng Qdrant giúp cô lập hiệu năng giữa tải đọc/ghi bệnh án giao dịch và tải tìm kiếm ngữ nghĩa, đồng thời giữ nguyên cấu trúc `VectorDBConnector` đã thiết kế từ Lab 2.

## Consequences

### Hệ quả tích cực

- Đáp ứng trọn vẹn ràng buộc `TC01`, `TC03` và ngân sách `BC01` (không tốn chi phí bản quyền).
- Tận dụng Filterable HNSW của Qdrant giúp truy vấn kèm bộ lọc `allowed_role` đạt độ trễ thấp, bảo vệ quỹ thời gian cho ngưỡng TTFT < 1,5 giây (`QA01`).
- Cô lập tải tìm kiếm AI khỏi cơ sở dữ liệu hồ sơ bệnh nhân `PostgreSQL`.

### Hệ quả tiêu cực và rủi ro (phân tích bổ sung)

- **Tăng gánh nặng vận hành và sao lưu cho đội CNTT bệnh viện:** Bệnh viện phải duy trì, giám sát tài nguyên RAM và thiết lập lịch backup riêng cho Qdrant song song với PostgreSQL. Nếu cấu hình sai chính sách snapshot hoặc máy chủ thiếu RAM khi kho tài liệu phình to vượt 5.000 PDF, độ trễ truy vấn sẽ tăng đột biến.
- **Rủi ro lệch đồng bộ dữ liệu hai kho:** Khi một phác đồ PDF bị thu hồi hoặc cập nhật trong `PostgreSQL`, nếu tiến trình đồng bộ xóa vector tương ứng trong Qdrant bị lỗi giữa chừng, hệ thống có thể trả về nội dung phác đồ cũ đã hết hiệu lực lâm sàng.

### Việc cần làm tiếp theo

- Thiết lập cơ chế đối soát định kỳ (reconciliation job) theo `doc_id` và `version` giữa bảng quản lý tài liệu trong `PostgreSQL` và collection trên `Qdrant`.
- Viết quy trình sao lưu snapshot Qdrant tự động mỗi đêm vào ổ lưu trữ nội bộ bệnh viện.
