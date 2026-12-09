# ADR-0001: Chọn kho lưu trữ vector cho phân hệ RAG

## Status

Accepted (2026-12-09)

## Context

Phân hệ "Trợ lý tra cứu phác đồ" của hệ thống IMRS cần lập chỉ mục và tìm kiếm ngữ nghĩa trên khoảng 5.000 tài liệu PDF nội bộ của bệnh viện (ước tính 60.000-150.000 đoạn văn bản sau khi chia đoạn). Kho tài liệu có hai mức truy cập khác nhau (`doctor` và `patient`), đòi hỏi lọc metadata chính xác ngay trong lúc truy vấn.

Quyết định phải tuân theo các ràng buộc và kịch bản chất lượng từ Lab 1 và Lab 2: toàn bộ dữ liệu và chỉ mục vector phải nằm trong mạng nội bộ bệnh viện (`TC01`, `TC03`); ở tải cao điểm 100 kết nối đồng thời, thời gian bắt đầu phản hồi TTFT phải dưới 1,5 giây (`QA01`); bảo đảm 0% rò rỉ dữ liệu trái quyền (`QA02`); nằm trong ngân sách 15.000 USD và thời hạn 4 tháng (`BC01`, `BC02`). Ngoài ra, kiến trúc tĩnh ở Lab 2 đã tách `VectorDBConnector` khỏi `RelationalDBConnector` để cô lập tải tìm kiếm vector với `PostgreSQL`.

## Decision

Chọn **Qdrant phiên bản mã nguồn mở (Apache 2.0) tự triển khai trên máy chủ nội bộ bệnh viện**, giao tiếp từ `IMRS Backend` qua gRPC thông qua lớp `VectorDBConnector`.

Cấu hình áp dụng gồm ba điểm chính: tạo sẵn Payload Index kiểu `keyword` cho trường `allowed_role` (và chuẩn bị cho `department`) trước khi chạy luồng nạp tài liệu để kích hoạt Filterable HNSW; dùng độ đo Cosine cho các vector nhúng đã chuẩn hóa L2; và đặt Qdrant trên nút cơ sở dữ liệu nội bộ để không tranh chấp 24GB VRAM của RTX 4090 với dịch vụ LLM chính.

## Alternatives Considered

1. **Dịch vụ Vector DB đám mây được quản lý (Pinecone, Qdrant Cloud):** Loại bỏ vì vi phạm trực tiếp ràng buộc `TC03` khi phải đưa vector nhúng và nội dung đoạn văn bản ra ngoài mạng nội bộ bệnh viện, đồng thời phát sinh chi phí thuê bao hàng tháng ảnh hưởng đến ngân sách `BC01`.
2. **pgvector mở rộng trên PostgreSQL sẵn có:** Dù pgvector từ bản 0.8+ đã hỗ trợ Iterative Index Scans xử lý tốt mệnh đề `WHERE` và giúp giảm số dịch vụ cần vận hành, việc đặt chung truy vấn vector ở mức 100 kết nối đồng thời vào cùng cụm `PostgreSQL` đang xử lý hồ sơ bệnh nhân (`Patient`, `MedicalRecord`) và nhật ký (`AILog`) dễ gây tranh chấp CPU, bộ nhớ đệm và I/O đĩa. Tách riêng Qdrant giúp cô lập hiệu năng giữa tải giao dịch bệnh án và tải tìm kiếm ngữ nghĩa, đồng thời khớp với thiết kế `VectorDBConnector` ở Lab 2.

## Consequences

### Hệ quả tích cực

- Đáp ứng đúng ràng buộc `TC01`, `TC03` và không phát sinh chi phí bản quyền (`BC01`).
- Filterable HNSW của Qdrant giúp truy vấn có bộ lọc `allowed_role` giữ độ trễ thấp, bảo vệ quỹ thời gian cho ngưỡng TTFT < 1,5 giây (`QA01`).
- Cô lập hoàn toàn tải tìm kiếm AI khỏi cơ sở dữ liệu hồ sơ bệnh nhân `PostgreSQL`.

### Hệ quả tiêu cực và rủi ro

- Đội CNTT bệnh viện phải vận hành, giám sát RAM và thiết lập lịch sao lưu riêng cho Qdrant song song với PostgreSQL. Nếu kho tài liệu sau này vượt xa 5.000 PDF mà không nâng cấp RAM tương ứng, độ trễ truy vấn sẽ tăng mạnh.
- Có rủi ro lệch đồng bộ dữ liệu giữa hai kho: khi một phác đồ PDF bị thu hồi hoặc cập nhật trong `PostgreSQL`, nếu tiến trình xóa vector cũ trên Qdrant bị lỗi giữa chừng thì hệ thống vẫn có thể trả về nội dung phác đồ đã hết hiệu lực.

### Việc cần làm tiếp theo

- Thiết lập tác vụ đối soát định kỳ (reconciliation job) theo `doc_id` và `version` giữa bảng quản lý tài liệu trong `PostgreSQL` và collection trên `Qdrant`.
- Cấu hình sao lưu snapshot Qdrant tự động hằng đêm vào ổ lưu trữ nội bộ bệnh viện.
