# Lab 1: Eliciting Architectural Drivers & Writing Concrete ASR Scenarios

- **Sinh viên thực hiện:** Nguyễn Quang Trường — MSSV: 29212730635
- **Môn học:** CMU-SE 403 — Kiến trúc và Thiết kế Phần mềm (Tích hợp AI/ML)
- **Hệ thống mục tiêu:** Intelligent Medical Record System (IMRS — Hệ thống Bệnh án Thông minh)
- **Tài liệu gốc:** `L1_NguyenQuangTruong_0635.pdf`

## 1. Bối cảnh hệ thống và các thực thể chính

IMRS là hệ thống bệnh án thông minh triển khai trong mạng nội bộ bệnh viện. Bác sĩ sử dụng hệ thống để tải lên các tệp bệnh án không cấu trúc (PDF, ảnh chụp đơn thuốc), trích xuất thực thể y khoa tự động và tra cứu phác đồ điều trị thông qua dịch vụ AI nội bộ.

### 1.1. Danh sách thực thể (Use Case Entities)

| Mã | Tên thực thể | Mô tả |
| --- | --- | --- |
| E01 | Bác sĩ | Người sử dụng hệ thống để tải lên bệnh án và tra cứu thông tin điều trị bằng AI. |
| E02 | Bệnh nhân | Người bệnh có thông tin được lưu trong bệnh án. |
| E03 | Bệnh án | Hồ sơ bệnh án được bác sĩ tải lên hệ thống dưới dạng PDF hoặc hình ảnh. |
| E04 | Thực thể y khoa | Các thực thể y khoa được hệ thống tự động trích xuất từ bệnh án. |
| E05 | Phác đồ điều trị | Thông tin và phác đồ điều trị dùng để trả lời câu hỏi của bác sĩ. |
| E06 | Dịch vụ AI | Dịch vụ AI nội bộ hỗ trợ phân tích bệnh án và trả lời câu hỏi của bác sĩ. |

### 1.2. Các ca sử dụng nghiệp vụ (Operational Use Cases)

| Mã | Tên Use Case | Mô tả |
| --- | --- | --- |
| UC01 | Tải bệnh án | Bác sĩ tải lên bệnh án không cấu trúc dưới dạng PDF hoặc hình ảnh. |
| UC02 | Trích xuất thực thể y khoa | Hệ thống tự động trích xuất các thực thể y khoa từ bệnh án. |
| UC03 | Tra cứu phác đồ điều trị | Bác sĩ đặt câu hỏi để tra cứu thông tin và phác đồ điều trị. |
| UC04 | Xem câu trả lời AI | Hệ thống trả về câu trả lời do AI tạo ra cho bác sĩ. |
| UC05 | Phân tích bệnh án | Hệ thống sử dụng AI để phân tích nội dung bệnh án. |
| UC06 | Truy cập bệnh án bệnh nhân | Bác sĩ truy cập thông tin bệnh án của bệnh nhân theo quyền được phép. |

## 2. Phân tích ràng buộc (Constraints Analysis)

| Mã | Loại ràng buộc | Tiêu đề | Mô tả chi tiết | Tác động kiến trúc |
| --- | --- | --- | --- | --- |
| TC01 | Technical Constraint | Máy chủ nội bộ bệnh viện | Hệ thống phải chạy trên cụm máy chủ nội bộ (on-premise) của bệnh viện. | Không thể phụ thuộc trực tiếp vào hạ tầng public cloud; triển khai nội bộ bằng container/dịch vụ cục bộ. |
| TC02 | Technical Constraint | Phần cứng GPU | Hệ thống sử dụng sẵn 1 GPU NVIDIA RTX 4090 với 24GB VRAM. | Cần chọn mô hình lượng tử hóa phù hợp VRAM và dùng kỹ thuật quản lý tài nguyên (như gom lô động) để tránh quá tải GPU. |
| TC03 | Technical Constraint | Bảo vệ dữ liệu bệnh nhân | Dữ liệu sức khỏe của bệnh nhân (PII) tuyệt đối không được rời khỏi mạng nội bộ bệnh viện. | Cấm gọi API LLM hay API embedding bên ngoài cho dữ liệu bệnh án; cần khử PII trước khi đưa vào ngữ cảnh xử lý. |
| TC04 | Technical Constraint | Mô hình AI dự phòng | Hệ thống phải có mô hình AI dự phòng hoạt động ngoại tuyến khi dịch vụ AI nội bộ gặp sự cố. | Thiết kế cơ chế giám sát lỗi và chuyển mạch tự động sang mô hình nhẹ chạy CPU. |
| BC01 | Business Constraint | Ngân sách tối đa | Ngân sách dự án tối đa là 15.000 USD. | Ưu tiên phần mềm mã nguồn mở tự triển khai (PostgreSQL, Qdrant, RabbitMQ, vLLM/Ollama), không mua thêm cụm GPU đắt tiền. |
| BC02 | Business Constraint | Thời gian thực hiện | Dự án phải hoàn thành và kiểm thử lâm sàng trong vòng 4 tháng. | Giữ kiến trúc đủ gọn để phát triển và kiểm thử kịp tiến độ, tránh thiết kế phân tán quá phức tạp không cần thiết. |

## 3. Đặc tả kịch bản thuộc tính chất lượng (ASR Scenarios — chuẩn 6 thành phần CMU SEI)

| Thành phần | QA01 — Hiệu năng (Performance) | QA02 — Bảo mật (Security) | QA03 — Khả dụng (Availability) |
| --- | --- | --- | --- |
| **Chất lượng mục tiêu** | Hệ thống đáp ứng nhanh khi nhiều bác sĩ truy vấn đồng thời. | Ngăn chặn người dùng trái phép truy cập dữ liệu bệnh nhân. | Tiếp tục hoạt động khi dịch vụ AI nội bộ bị mất kết nối. |
| **Stakeholder** | Bác sĩ | Quản trị viên hệ thống | Bác sĩ |
| **Source of Stimulus** | Bác sĩ | Người dùng trái phép | Dịch vụ AI nội bộ |
| **Stimulus** | Bác sĩ gửi câu hỏi tra cứu phác đồ điều trị. | Thực hiện tấn công SQL Injection hoặc Prompt Injection để lấy hồ sơ bệnh nhân khác. | Mất kết nối đột ngột với dịch vụ AI trong lúc đang phân tích bệnh án. |
| **Artifact** | Hệ thống Bệnh án Thông minh (IMRS) | Hệ thống Bệnh án Thông minh (IMRS) | Hệ thống Bệnh án Thông minh (IMRS) |
| **Environment** | Giờ cao điểm với 100 kết nối đồng thời. | Hệ thống đang hoạt động bình thường. | Hệ thống đang phân tích bệnh án trực tuyến. |
| **Response** | Hệ thống tìm tài liệu liên quan và bắt đầu truyền (stream) câu trả lời cho bác sĩ. | Hệ thống phát hiện, ghi nhật ký bảo mật và chặn yêu cầu trái phép. | Hệ thống tự động chuyển sang mô hình AI dự phòng ngoại tuyến mà không làm dừng ứng dụng chính. |
| **Response Measure** | Thời gian bắt đầu phản hồi (TTFT) nhỏ hơn 1,5 giây. | Không để lộ dữ liệu bệnh nhân trái phép (0% rò rỉ dữ liệu). | Khôi phục và chuyển mạch trong vòng 5 giây; ứng dụng chính không bị sập. |
| **Rủi ro liên quan** | Độ trễ tăng mạnh khi số lượng kết nối đồng thời tăng lên. | Dữ liệu nhạy cảm của bệnh nhân có thể bị khai thác nếu lớp kiểm soát bị vượt qua. | Quá trình phân tích có thể bị gián đoạn tạm thời hoặc giảm chất lượng phản hồi khi chạy chế độ dự phòng. |

## 4. Ngữ cảnh hệ thống ban đầu (System Context)

Sơ đồ ngữ cảnh ở Lab 1 mô tả 3 phần tử chính: tác nhân `Bác sĩ` tương tác với `Hệ thống Bệnh án Thông minh`, và hệ thống này kết nối đến `Dịch vụ AI nội bộ` trong phạm vi mạng nội bộ bệnh viện.

```plantuml
@startuml
title IMRS System Context (Lab 1)
left to right direction
actor "Bác sĩ" as Doc
rectangle "Hệ thống Bệnh án Thông minh\n(IMRS)" as IMRS
rectangle "Dịch vụ AI nội bộ" as AI

Doc --> IMRS : Tải bệnh án, tra cứu phác đồ
IMRS --> AI : Gửi yêu cầu phân tích & hỏi đáp
@enduml
```
