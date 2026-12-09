# IMRS Context Pack (Tóm tắt ngữ cảnh cho Lab 4 đến Lab 7)

- Hệ thống: Intelligent Medical Record System (IMRS, Hệ thống Bệnh án Thông minh)
- Sinh viên thực hiện: Nguyễn Quang Trường (MSSV: 29212730635)
- Môn học: CMU-SE 403: Kiến trúc và Thiết kế Phần mềm (Tích hợp AI/ML)

## 1. Phạm vi hệ thống

IMRS hỗ trợ bác sĩ tại bệnh viện tải lên bệnh án không cấu trúc (PDF, ảnh chụp đơn thuốc, tệp âm thanh lời dặn), tự động trích xuất thực thể y khoa (NER), chuyển lời nói thành văn bản (STT) và tra cứu phác đồ điều trị qua giao diện hỏi đáp AI nội bộ.

Các tác nhân và hệ thống bên ngoài gồm Bác sĩ (`Clinician`), Bệnh nhân (`Patient`) và Hệ thống thông tin bệnh viện (`HIS`). Sáu thực thể chính từ Lab 1 gồm `E01` Bác sĩ, `E02` Bệnh nhân, `E03` Bệnh án, `E04` Thực thể y khoa, `E05` Phác đồ điều trị và `E06` Dịch vụ AI nội bộ. Các ca sử dụng nghiệp vụ chính (`UC01`-`UC06`) bao gồm tải bệnh án, trích xuất thực thể y khoa, tra cứu phác đồ điều trị, xem câu trả lời AI, phân tích bệnh án và truy cập bệnh án theo quyền được phép.

## 2. Ràng buộc kỹ thuật và kinh doanh (Lab 1)

| Mã | Loại | Mô tả |
| --- | --- | --- |
| TC01 | Kỹ thuật | Chạy hoàn toàn trên cụm máy chủ nội bộ (on-premise) của bệnh viện. |
| TC02 | Kỹ thuật | Hạ tầng AI có sẵn 1 GPU NVIDIA RTX 4090 (24GB VRAM). |
| TC03 | Kỹ thuật | Dữ liệu sức khỏe bệnh nhân (PII) không được rời khỏi mạng nội bộ bệnh viện. |
| TC04 | Kỹ thuật | Có mô hình AI dự phòng hoạt động ngoại tuyến khi dịch vụ AI chính gặp sự cố. |
| BC01 | Kinh doanh | Ngân sách tối đa 15.000 USD. |
| BC02 | Kinh doanh | Hoàn thành và kiểm thử lâm sàng trong vòng 4 tháng. |

## 3. Kịch bản thuộc tính chất lượng trọng tâm (ASR, Lab 1)

| Mã | Thuộc tính | Điều kiện và kích thích | Phản hồi và chỉ số đo |
| --- | --- | --- | --- |
| QA01 | Performance | Bác sĩ tra cứu phác đồ khi có 100 kết nối đồng thời (cao điểm). | Truy xuất tài liệu và bắt đầu stream phản hồi với TTFT < 1,5 giây. |
| QA02 | Security | Người dùng trái phép gửi SQL Injection hoặc Prompt Injection trong điều kiện bình thường. | Phát hiện, ghi nhật ký bảo mật và chặn yêu cầu; 0% rò rỉ dữ liệu bệnh nhân. |
| QA03 | Availability | Dịch vụ AI nội bộ mất kết nối đột ngột lúc đang phân tích bệnh án trực tuyến. | Tự động chuyển sang mô hình dự phòng ngoại tuyến trong <= 5 giây, không sập ứng dụng chính. |

## 4. Kiến trúc hiện có (Lab 2 và Lab 3)

Phân lớp và container từ Lab 2 gồm `IMRS Web Client` (`WebView`, `SpeechInterface`), `IMRS Application Server` (`WebUIController`, `RecordParser`, `PIIRedactor`, `QueryOrchestrator`, `RelationalDBConnector`, `VectorDBConnector`), `PostgreSQL` (bảng `Patient`, `MedicalRecord`, `AILog`) và `Qdrant`. Luồng xử lý bất đồng bộ từ Lab 3 đi qua `WebClient` -> `APIGateway` (HTTP/REST) -> `MessageQueue` (RabbitMQ, AMQP) -> `TranscriptionWorker` (Whisper STT) -> `PostgreSQL` (SQL).
