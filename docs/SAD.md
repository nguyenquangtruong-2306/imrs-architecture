# Hồ sơ Kiến trúc Phần mềm (SAD theo chuẩn arc42): Intelligent Medical Record System (IMRS)

- Hệ thống: Intelligent Medical Record System (IMRS, Hệ thống Bệnh án Thông minh)
- Sinh viên thực hiện: Nguyễn Quang Trường (MSSV: 29212730635)
- Môn học: CMU-SE 403: Kiến trúc và Thiết kế Phần mềm (Tích hợp AI/ML)
- Phiên bản tài liệu: 1.0 (Tổng hợp kiến trúc từ Lab 1 đến Lab 7)

## Tóm tắt điều hành (Executive Summary dành cho Ban giám đốc bệnh viện)

### Mục tiêu và lợi ích trực tiếp cho bệnh viện

Hệ thống Bệnh án Thông minh (IMRS) hỗ trợ bác sĩ giảm thời gian đọc hồ sơ giấy tờ và tìm kiếm tài liệu chuyên môn ngay trong ca khám. Thay vì mở thủ công từng tệp bệnh án PDF hoặc lật tìm trong kho 5.000 phác đồ nội bộ, bác sĩ có thể tải hồ sơ lên, ghi âm lời dặn bằng giọng nói và đặt câu hỏi bằng ngôn ngữ tự nhiên để nhận câu trả lời kèm trích dẫn rõ tên phác đồ gốc. Hệ thống cũng hỗ trợ tóm tắt bệnh án, kiểm tra tương tác thuốc và chuẩn bị trước bản nháp lịch tái khám để bác sĩ rà soát nhanh trước khi bấm xác nhận.

<!-- SV sửa: Lược bỏ các thuật ngữ RAG, HNSW, TTFT và Dynamic Batching khỏi phần Executive Summary để Ban giám đốc dễ đọc trực tiếp, chỉ giữ lại cam kết thời gian và ngân sách. -->

### Đảm bảo an toàn dữ liệu và an toàn lâm sàng

Toàn bộ phần mềm và mô hình AI của IMRS chạy trực tiếp trên máy chủ đặt tại phòng máy bệnh viện, không gửi dữ liệu bệnh nhân hay phác đồ nội bộ ra ngoài Internet. Tài liệu chuyên môn chỉ hiển thị cho đúng người có thẩm quyền (bệnh nhân không thể xem phác đồ của bác sĩ). Quan trọng hơn, AI chỉ hỗ trợ tra cứu và đề xuất: mọi hành động làm thay đổi hồ sơ hoặc ghi lịch tái khám vào hệ thống bệnh viện đều buộc bác sĩ kiểm tra và xác nhận trực tiếp.

### Rủi ro chính và phương án kiểm soát

| Rủi ro trọng yếu | Tác động nếu không kiểm soát | Biện pháp kiểm soát đã thiết kế |
| --- | --- | --- |
| Quá tải máy chủ AI vào giờ khám cao điểm (100 bác sĩ truy cập cùng lúc) | Phản hồi chậm kéo dài, gây ùn tắc quy trình khám. | Áp dụng cơ chế gom nhóm xử lý tự động trên GPU sẵn có và bộ nhớ đệm cho câu hỏi thường gặp, giữ thời gian bắt đầu phản hồi dưới 1,5 giây. |
| Mất kết nối dịch vụ AI chính đột ngột | Gián đoạn hỗ trợ bác sĩ giữa ca khám. | Tự động chuyển sang mô hình dự phòng ngoại tuyến trong vòng 5 giây và hiển thị cảnh báo chế độ dự phòng trên màn hình. |
| AI trả lời sai lệch hoặc bị đánh lừa bởi nội dung tài liệu xấu | Nguy cơ ảnh hưởng an toàn điều trị hoặc rò rỉ dữ liệu. | Luôn gắn trích dẫn nguồn phác đồ gốc, từ chối trả lời khi không tìm thấy tài liệu phù hợp, cách ly phần chạy mã phân tích và yêu cầu bác sĩ duyệt mọi thao tác ghi lịch. |
| Chất lượng câu trả lời giảm dần theo thời gian khi phác đồ thay đổi | Bác sĩ mất tin tưởng vào hệ thống. | Đánh giá bằng bộ câu hỏi chuẩn trước mỗi lần cập nhật, theo dõi phản hồi bác sĩ hằng tuần và có phương án quay lại phiên bản cũ trong vài phút. |

### Ngân sách và tiến độ so với cam kết

Về chi phí, các thành phần nền tảng (cơ sở dữ liệu, kho tìm kiếm, hàng đợi, mô hình AI mã nguồn mở) đều tự triển khai nội bộ, không tốn phí thuê bao đám mây hằng tháng và tận dụng đúng máy chủ gắn **1 GPU NVIDIA RTX 4090** sẵn có, giữ gọn trong ngân sách tối đa **15.000 USD**.

Về tiến độ, kiến trúc tránh các lớp hạ tầng phân tán phức tạp không cần thiết, tập trung hoàn thiện phần tra cứu, bảo mật và kiểm toán để kịp hoàn thành và **kiểm thử lâm sàng trong vòng 4 tháng** phục vụ đợt đánh giá chuẩn quốc tế của bệnh viện.

### So sánh văn phong giữa Executive Summary và phần kỹ thuật

Khi dùng AI hỗ trợ viết cho hai đối tượng đọc khác nhau (Ban giám đốc bệnh viện và đội ngũ kỹ sư phần mềm), sự điều chỉnh văn phong thể hiện rõ ở ba điểm. Đầu tiên, Executive Summary tập trung vào hiệu quả khám chữa bệnh, tuân thủ dữ liệu, rủi ro vận hành và giới hạn 15.000 USD / 4 tháng, thay các khái niệm như `pre-filter`, `CircuitBreaker`, `Dynamic Batching` bằng ngôn ngữ quản trị dễ hiểu. Tiếp theo, phần kỹ thuật theo khung arc42 giữ đúng tên thành phần trong sơ đồ, ghi rõ giao thức (`gRPC`, `AMQP`, `HTTPS/SSE`), số liệu ước lượng năng lực và cấu hình cô lập container. Cuối cùng, trong lúc rà soát tôi đã lược bớt nhiều câu viết kiểu quảng bá chung chung mà AI thường đưa vào bản nháp Executive Summary để giữ mọi cam kết khớp với Lab 1 đến Lab 6.

## Bảng ánh xạ 12 mục arc42 và Ma trận truy vết (Traceability Matrix)

### Ánh xạ 12 mục arc42 về các sản phẩm Lab 1 đến Lab 7

| Mục arc42 | Nguồn nội dung chính | Trạng thái tích hợp |
| --- | --- | --- |
| 1. Introduction and Goals | Lab 1 (bối cảnh, UC01-UC06, QA01-QA03) | Đầy đủ |
| 2. Constraints | Lab 1 (`TC01`-`TC04`, `BC01`-`BC02`) | Đầy đủ |
| 3. Context and Scope | Lab 1 (System Context) và Lab 5 (C4 Level 1) | Đầy đủ |
| 4. Solution Strategy | Lab 4 (RAG), Lab 5 (Serving & Batching), Lab 6 (CAAN Guardrails) | Đầy đủ |
| 5. Building Block View | Lab 2 (Layered View, Class Model, Data Model) và Lab 5 (C4 Level 2-3) | Đầy đủ |
| 6. Runtime View | Lab 3 (STT async), Lab 4 (RAG query), Lab 5 (Circuit Breaker), Lab 6 (CAAN) | Đầy đủ |
| 7. Deployment View | Lab 5 (On-premise VLAN Deployment View) | Đầy đủ |
| 8. Crosscutting Concepts | Lab 4 (PII/AuthZ), Lab 6 (Guardrails), Lab 7 (LLMOps & K-S Drift) | Đầy đủ |
| 9. Architecture Decisions | Thư mục `adr/` (`ADR-0001` đến `ADR-0005`) | Đầy đủ |
| 10. Quality Requirements | Lab 1 (`QA01`-`QA03`) và Lab 6 (Utility Tree 10 kịch bản) | Đầy đủ |
| 11. Risks and Technical Debt | Lab 6 (`RT-01`-`RT-04`) và nợ kỹ thuật từ `ADR-0001`-`ADR-0005` | Đầy đủ |
| 12. Glossary | Tổng hợp thuật ngữ nhất quán từ Lab 1 đến Lab 7 | Đầy đủ |

### Ma trận truy vết: ASR -> Quyết định (ADR) -> Thành phần -> Sơ đồ

| Mã ASR / Driver | Yêu cầu định lượng cốt lõi | Quyết định kiến trúc (ADR) | Thành phần hiện thực chính | Sơ đồ minh chứng |
| --- | --- | --- | --- | --- |
| `QA01` (Performance) | 100 kết nối đồng thời, TTFT < 1,5 giây; giải mã âm thanh không nghẽn luồng web | [ADR-0001](../adr/0001-chon-vector-store.md), [ADR-0003](../adr/0003-cau-hinh-dynamic-batching.md) | `BatchScheduler`, `ResponseCache`, `RateLimiter`, `Qdrant`, `RabbitMQ`, `TranscriptionWorker` | Lab 3 C&C và Sequence; Lab 5 C4 Level 2-3 |
| `QA02` (Security / PII) | Chặn SQL/Prompt Injection, 0% rò rỉ dữ liệu bệnh nhân và phác đồ trái quyền | [ADR-0001](../adr/0001-chon-vector-store.md), [ADR-0002](../adr/0002-co-che-phan-quyen-truy-xuat.md), [ADR-0004](../adr/0004-guardrails-cho-he-da-tac-nhan.md) | `API Gateway`, `AccessPolicy`, `PIIRedactor`, `VectorDBConnector`, `Sandbox Runner`, `AuditLogger` | Lab 4 RAG Flow và Sequence; Lab 5 Deployment; Lab 6 After CAAN |
| `QA03` (Availability) | Chuyển mạch mô hình dự phòng ngoại tuyến trong <= 5 giây, 0% sập ứng dụng chính | [ADR-0003](../adr/0003-cau-hinh-dynamic-batching.md), [ADR-0004](../adr/0004-guardrails-cho-he-da-tac-nhan.md), [ADR-0005](../adr/0005-chien-luoc-quan-ly-phien-ban-va-rollback-llmops.md) | `CircuitBreaker`, `Fallback LLM Worker`, `ExecutionGovernor`, `RabbitMQ` (Manual ACK) | Lab 5 Circuit Breaker Sequence; Lab 5 C4 Level 3; Lab 7 LLMOps |
| `SAF-01` và `REL-01` (Safety / Reliability) | 0 thao tác ghi HIS thiếu bác sĩ duyệt; ngắt vòng lặp agent <= 6 bước / 8.000 token / 25 s | [ADR-0004](../adr/0004-guardrails-cho-he-da-tac-nhan.md) | `ExecutionGovernor`, `ApprovalQueue (HITL)`, `SchedulingAgent`, `Redis Scoped State` | Lab 6 Before/After CAAN; Lab 6 Utility Tree |
| `TC01`-`TC04`, `BC01`-`BC02` | On-premise, 1 RTX 4090, 0 dữ liệu ra Internet, <= 15.000 USD, <= 4 tháng | Tất cả `ADR-0001` đến `ADR-0005` | Cụm 4 nút máy chủ nội bộ dùng phần mềm mã nguồn mở | Lab 5 Deployment View |

## 1. Introduction and Goals

### 1.1. Tổng quan yêu cầu nghiệp vụ

Intelligent Medical Record System (IMRS) là hệ thống bệnh án thông minh triển khai nội bộ tại bệnh viện, gồm bốn nhóm chức năng chính đã thiết kế xuyên suốt từ Lab 1 đến Lab 6:

1. Số hóa và trích xuất bệnh án (`UC01`, `UC02`, `UC05`, `UC06`): bác sĩ tải lên bệnh án không cấu trúc (PDF, ảnh chụp đơn thuốc) để trích xuất thực thể y khoa (NER) và quản lý quyền truy cập hồ sơ.
2. Ghi âm lời dặn bất đồng bộ (Lab 3): chuyển tệp âm thanh lời dặn lâm sàng thành văn bản bằng Whisper STT chạy nền qua `RabbitMQ` để không làm treo trình duyệt.
3. Trợ lý tra cứu phác đồ RAG có trích dẫn (`UC03`, `UC04`, Lab 4): tìm kiếm ngữ nghĩa có lọc quyền trên kho khoảng 5.000 tệp PDF nội bộ (phác đồ chuyên môn cho bác sĩ và tài liệu hướng dẫn bệnh nhân) rồi sinh câu trả lời stream có trích dẫn nguồn.
4. Trợ lý hành chính lâm sàng đa tác nhân CAAN (Lab 6): điều phối tóm tắt bệnh án, tra cứu tương tác thuốc nội bộ, phân tích chỉ số xét nghiệm trong sandbox và tạo bản nháp lịch tái khám chờ bác sĩ xác nhận.

### 1.2. Mục tiêu chất lượng hàng đầu (Top Quality Goals)

| Mức ưu tiên | Thuộc tính chất lượng | Mục tiêu cụ thể (Lab 1 và Lab 6) |
| --- | --- | --- |
| 1 | Security và Privacy (`QA02`, `SEC-01`, `SEC-02`) | 0% rò rỉ dữ liệu sức khỏe bệnh nhân (PII) ra ngoài mạng nội bộ hoặc sang người dùng trái quyền; chặn hoàn toàn RCE và Indirect Prompt Injection. |
| 2 | Safety và Auditability (`SAF-01`, `AUD-01`) | 0 thao tác ghi tự động lên HIS mà thiếu xác nhận của bác sĩ; lưu vết 100% truy vấn, lời gọi công cụ và thao tác duyệt trong `PostgreSQL`. |
| 3 | Performance (`QA01`) | Dưới tải cao điểm 100 kết nối đồng thời, thời gian bắt đầu phản hồi (TTFT) nhỏ hơn 1,5 giây; thao tác tải tệp âm thanh trả ngay `202 Accepted`. |
| 4 | Availability và Reliability (`QA03`, `REL-01`) | Mất kết nối LLM chính phải chuyển sang mô hình dự phòng ngoại tuyến trong <= 5 giây không sập ứng dụng; vòng lặp agent dừng có kiểm soát trong <= 6 bước và <= 25 giây. |

<!-- SV sửa: Xóa dòng "độ chính xác câu trả lời >= 98%" mà AI tự thêm trong bản nháp vì con số này không có trong Lab 1 hay Lab 6. -->

### 1.3. Các bên liên quan (Stakeholders)

| Stakeholder | Vai trò | Kỳ vọng chính đối với kiến trúc |
| --- | --- | --- |
| Bác sĩ (`Clinician`) | Người dùng chính | Tra cứu nhanh (TTFT < 1,5 s), có trích dẫn phác đồ rõ ràng, luôn giữ quyền duyệt cuối cùng với lịch hẹn và bệnh án. |
| Bệnh nhân (`Patient`) | Đối tượng dữ liệu / người đọc hướng dẫn | Dữ liệu sức khỏe được bảo mật; chỉ tiếp cận tài liệu hướng dẫn phổ thông phù hợp. |
| Ban giám đốc bệnh viện | Chủ đầu tư | Chi phí không vượt 15.000 USD, hoàn thành kiểm thử lâm sàng trong 4 tháng phục vụ đánh giá chuẩn quốc tế. |
| Quản trị viên CNTT bệnh viện | Vận hành và bảo mật | Triển khai gọn trên hạ tầng on-premise sẵn có (1 GPU RTX 4090), dễ giám sát, sao lưu và có nhật ký kiểm toán đầy đủ. |

## 2. Constraints

Kiến trúc IMRS chịu sự chi phối cứng của 4 ràng buộc kỹ thuật và 2 ràng buộc kinh doanh từ Lab 1:

| Mã | Loại | Ràng buộc | Hệ quả trực tiếp lên thiết kế |
| --- | --- | --- | --- |
| `TC01` | Kỹ thuật | Chạy hoàn toàn trên cụm máy chủ nội bộ bệnh viện (on-premise). | Không dùng dịch vụ SaaS/PaaS đám mây cho dữ liệu và suy luận AI. |
| `TC02` | Kỹ thuật | Phần cứng AI sẵn có gồm 1 GPU NVIDIA RTX 4090 (24GB VRAM). | Áp dụng Dynamic Batching (`BATCH_SIZE = 4`), chuyển `EmbeddingService` và `Fallback LLM Worker` sang chạy CPU. |
| `TC03` | Kỹ thuật | Dữ liệu sức khỏe bệnh nhân (PII) không được rời mạng nội bộ. | Không gọi API LLM, API Embedding hay dịch vụ Vector DB đám mây; bật tường lửa chặn outbound và `PIIRedactor`. |
| `TC04` | Kỹ thuật | Bắt buộc có mô hình AI dự phòng hoạt động ngoại tuyến. | Triển khai `Fallback LLM Worker` chạy CPU kết hợp `CircuitBreaker` tự động chuyển mạch. |
| `BC01` | Kinh doanh | Ngân sách tối đa 15.000 USD. | Dùng phần mềm mã nguồn mở (PostgreSQL, Qdrant, RabbitMQ, Redis, vLLM, llama.cpp), không mua thêm GPU. |
| `BC02` | Kinh doanh | Hoàn thành và kiểm thử lâm sàng trong vòng 4 tháng. | Giữ kiến trúc module rõ ràng, dễ kiểm thử, tự động kiểm tra tài liệu bằng Docs-as-code. |

## 3. Context and Scope

### 3.1. Ngữ cảnh nghiệp vụ (Business Context)

IMRS nằm trong ranh giới mạng nội bộ bệnh viện và tương tác với ba thực thể bên ngoài (thể hiện ở sơ đồ C4 Level 1 trong phần Lab 5): **Bác sĩ (`Clinician`)** gửi bệnh án, ghi âm lời dặn, tra cứu phác đồ, chạy tác vụ tổng hợp CAAN và duyệt đề xuất ghi lịch; **Bệnh nhân (`Patient`)** tra cứu tài liệu hướng dẫn phổ thông trong phạm vi `allowed_role = patient`; và **Hệ thống HIS bệnh viện (`Hospital Information System`)** cung cấp API nội bộ về hồ sơ định danh, tương tác thuốc và đặt lịch tái khám.

### 3.2. Ngữ cảnh kỹ thuật (Technical Context)

| Kênh giao tiếp | Thành phần đầu cuối | Giao thức / Định dạng | Biện pháp bảo vệ |
| --- | --- | --- | --- |
| Giao diện người dùng | `Web App` <-> `API Gateway` | HTTPS/REST (TLS 1.3), SSE Streaming | Xác thực JWT, giới hạn kích thước tệp, Rate Limiting |
| Tích hợp hệ thống bệnh viện | `IMRS Backend` <-> `Hệ thống HIS nội bộ` | HTTPS/REST nội bộ (Intranet VLAN) | Tài khoản dịch vụ giới hạn quyền, HITL token cho thao tác ghi |
| Xử lý nền âm thanh | `API Gateway` -> `RabbitMQ` -> `TranscriptionWorker` | AMQP 0-9-1 | Persistent queue, `prefetch=1`, Manual ACK, Dead-Letter Queue |
| Tìm kiếm ngữ nghĩa và lưu trữ | `IMRS Backend` <-> `Qdrant` / `PostgreSQL` | gRPC / TLS và TCP 5432 SQL / TLS | Pre-filter `allowed_role` phía máy chủ, mã hóa dữ liệu nghỉ AES-256 |

## 4. Solution Strategy

Chiến lược giải pháp của IMRS dựa trên năm quyết định chính gắn với các ràng buộc và ASR:

1. Tách biệt tầng tĩnh và tầng adapter (Lab 2): chia 5 lớp trách nhiệm (`Client View`, `Controller Layer`, `Domain Service Layer`, `Persistence Adapter Layer`, `Data Store Layer`) phụ thuộc một chiều để dễ thay bộ OCR, mô hình embedding hay kho vector mà không sửa mã nghiệp vụ.
2. Xử lý bất đồng bộ cho tác vụ nặng (Lab 3): tách luồng tải tệp âm thanh khỏi bước giải mã Whisper STT bằng `RabbitMQ`, giữ thời gian phản hồi tải tệp khoảng 100-250 ms và tránh `Blocked Threads` ở `API Gateway`.
3. RAG nội bộ với phân quyền ngay tại kho vector (Lab 4, `ADR-0001`, `ADR-0002`): tự triển khai `Qdrant` nội bộ cùng `EmbeddingService` đa ngôn ngữ chạy ONNX/CPU, bật Filterable HNSW trên Payload Index `allowed_role` (quyền lấy từ JWT qua `AccessPolicy` phía máy chủ) và đặt `PIIRedactor` trước bước tạo prompt.
4. Phục vụ LLM hiệu quả và chịu lỗi trên 1 GPU (Lab 5, `ADR-0003`): đặt `LLM Serving Gateway` với `ResponseCache` (Redis), `RateLimiter`, `BatchScheduler` (`MAX_BATCH_SIZE = 4`, `MAX_WAIT_TIME = 50 ms`, hạ mức sử dụng GPU giờ cao điểm từ 133,3% xuống 50,0%) và `CircuitBreaker` 3 trạng thái chuyển sang `Fallback LLM Worker` chạy CPU trong <= 5 giây.
5. Guardrails xác định nhiều lớp cho hệ đa tác nhân (Lab 6, `ADR-0004`): bọc `OrchestratorAgent` bằng `ExecutionGovernor` (tối đa 6 bước, 8.000 token, 25 giây), chạy `CodeExecutionTool` trong container sandbox không mạng (`--network none --read-only`), bắt buộc bác sĩ xác nhận (HITL) mọi lệnh ghi và tách khóa `Redis` theo `doctor_id:patient_id:session_id`.

## 5. Building Block View

### 5.1. Góc nhìn mức 1: Các Container chính (C4 Level 2)

Hệ thống gồm 12 container nội bộ phối hợp thống nhất giữa Lab 2, Lab 3, Lab 4 và Lab 5 (xem sơ đồ C4 Level 2 tại Phần Lab 5):

| Container | Công nghệ | Trách nhiệm chính |
| --- | --- | --- |
| `Web App` | Browser SPA (`WebView`, `SpeechInterface`) | Thu thập đầu vào văn bản/tệp/giọng nói, hiển thị phản hồi streaming, cảnh báo `degraded` và giao diện duyệt HITL. |
| `API Gateway` | Nginx / Reverse Proxy | Chấm dứt TLS 1.3, xác thực JWT, định tuyến HTTP và đẩy sự kiện `audio_uploaded` sang `Message Queue`. |
| `IMRS Backend` | Python / FastAPI | Chứa `WebUIController`, `RecordParser`, `PIIRedactor`, `AccessPolicy`, `QueryOrchestrator`, `DocumentParser`, `Chunker`, `PromptBuilder`, `AuditLogger`, `RelationalDBConnector`, `VectorDBConnector` và lớp điều phối CAAN (`ExecutionGovernor`, `ApprovalQueue`). |
| `LLM Serving Gateway` | Python / FastAPI + asyncio | Trung gian phục vụ LLM duy nhất: giới hạn tần suất, bộ nhớ đệm, gom lô động, mạch ngắt lỗi và xuất chỉ số giám sát. |
| `Primary LLM Worker` | vLLM trên 1x GPU RTX 4090 (24GB VRAM) | Chạy suy luận theo lô cho mô hình LLM lượng tử hóa chính. |
| `Fallback LLM Worker` | llama.cpp trên CPU Server | Chạy suy luận ngoại tuyến ở chế độ suy giảm khi GPU/LLM chính sự cố. |
| `EmbeddingService` | Python / ONNX Runtime (CPU) | Sinh vector nhúng đa ngôn ngữ chuẩn hóa L2 cho luồng nạp 5.000 PDF và luồng truy vấn. |
| `TranscriptionWorker` | Python / Whisper STT | Nhận tác vụ âm thanh từ `RabbitMQ`, giải mã giọng nói thành văn bản và lưu vào `PostgreSQL`. |
| `Message Queue` | RabbitMQ (AMQP 0-9-1) | Hàng đợi bền vững đệm tác vụ STT và nạp tài liệu nền. |
| `Vector Store` | Qdrant (Self-hosted) | Lưu vector đoạn tài liệu và tìm kiếm Cosine kèm Filterable HNSW trên `allowed_role`. |
| `PostgreSQL` | PostgreSQL 16 | Lưu trữ dữ liệu quan hệ (`Patient`, `MedicalRecord`, `AILog`, `AuditLog`) có mã hóa đĩa. |
| `Redis` | Redis 7 | Lưu `ResponseCache`, bộ đếm `RateLimiter` và trạng thái phiên CAAN theo khóa phân vùng có TTL. |

<!-- SV sửa: Rà soát thống nhất toàn bộ 12 tên container để trùng khớp 100% giữa sơ đồ C4 Level 2 (Lab 5), sơ đồ RAG (Lab 4) và mô hình phân lớp (Lab 2). -->

### 5.2. Góc nhìn mức 2: Bên trong `LLM Serving Gateway` và Mô hình dữ liệu

Bên trong `LLM Serving Gateway` (sơ đồ C4 Level 3 tại Phần Lab 5) gồm 6 thành phần phối hợp nối tiếp: `RequestRouter`, `RateLimiter`, `ResponseCache`, `BatchScheduler`, `CircuitBreaker` và `MetricsExporter` (cung cấp endpoint `/metrics` cho Prometheus nội bộ).

Về mô hình dữ liệu quan hệ cốt lõi (sơ đồ Data Model tại Phần Lab 2), bảng `Patient` (`patient_id` PK, `full_name_enc`, `date_of_birth`, `gender`, `created_at`) liên kết `1` đến `0..*` với `MedicalRecord` (`record_id` PK, `patient_id` FK, `source_type`, `file_uri`, `extracted_entities` JSONB, `uploaded_by`, `uploaded_at`). Bảng `MedicalRecord` liên kết `0..1` đến `0..*` với `AILog` (`log_id` PK, `record_id` FK cho phép `NULL`, `user_id`, `user_role`, `query_text_redacted`, `cited_doc_ids`, `ttft_ms`, `is_degraded`, `created_at`). Từ Lab 6 bổ sung thêm bảng `AuditLog` ghi lại từng lời gọi công cụ và thao tác duyệt HITL.

## 6. Runtime View

Bốn kịch bản vận hành chính của IMRS được đặc tả qua các sơ đồ tuần tự ở Lab 3 đến Lab 6:

1. Tải tệp âm thanh và giải mã bất đồng bộ (Lab 3): `WebClient` gọi `POST /audio/upload` đến `API Gateway`, lưu bản ghi `PENDING` vào `PostgreSQL`, đẩy thông điệp bền vững sang `RabbitMQ` và trả ngay `202 Accepted` (~100-250 ms). `TranscriptionWorker` lấy từng tác vụ (`prefetch=1`), chạy Whisper STT và chỉ gửi `Basic.ACK` sau khi cập nhật `COMPLETED` (hoặc `Basic.NACK` sang Dead-Letter Queue khi lỗi).
2. Truy vấn RAG có lọc quyền và trích dẫn (Lab 4): `API Gateway` kiểm tra JWT, `QueryOrchestrator` gọi `AccessPolicy` lấy `allowed_roles`, `PIIRedactor` khử định danh, rồi kiểm tra `ResponseCache`. Khi cache miss, hệ thống gọi `EmbeddingService` và `VectorDBConnector` (pre-filter trên Qdrant). Nếu không có đoạn nào đạt ngưỡng thì từ chối an toàn; nếu có thì khử PII lần hai, dựng prompt bắt buộc trích dẫn `doc_id`, gọi LLM streaming và ghi `AILog`.
3. Chuyển mạch chịu lỗi bằng Circuit Breaker (Lab 5): sau 3 lần timeout liên tiếp (mỗi lần 3 giây) ở trạng thái `CLOSED`, `CircuitBreaker` chuyển sang `OPEN` trong 30 giây và chuyển thẳng yêu cầu tiếp theo tới `Fallback LLM Worker` kèm cờ `"degraded": true`. Hết 30 giây, mạch sang `HALF-OPEN` gửi 1 yêu cầu thăm dò tới `Primary LLM Worker` để đóng lại `CLOSED` hoặc quay về `OPEN`.
4. Điều phối đa tác nhân CAAN có Guardrails (Lab 6): mọi yêu cầu đi qua `ExecutionGovernor` (<= 6 bước, <= 8.000 token, <= 25 s). `DataAnalysisAgent` gửi JSON đã khử PII qua `stdin` vào container `Sandbox Runner` (`--network none`, timeout 5 s). `SchedulingAgent` chỉ tạo bản nháp đưa vào `ApprovalQueue`; HIS chỉ nhận yêu cầu ghi khi bác sĩ bấm xác nhận từ trình duyệt.

## 7. Deployment View

Toàn bộ hệ thống triển khai trong VLAN nội bộ của bệnh viện (`10.20.0.0/16`) trên 4 nhóm nút vật lý (xem sơ đồ Deployment View tại Phần Lab 5): máy trạm lâm sàng chạy `Web App` qua HTTPS/TLS 1.3; nút máy chủ ứng dụng (16 CPU cores, 64GB RAM) chạy `API Gateway`, `IMRS Backend`, `LLM Serving Gateway`, `EmbeddingService` (ONNX CPU), `Fallback LLM Worker` (CPU), `TranscriptionWorker` và container tạm `Sandbox Runner`; nút GPU (1x NVIDIA RTX 4090, 24GB VRAM) dành trọn VRAM cho `Primary LLM Worker` (vLLM); và nút dữ liệu (RAID-10 mã hóa AES-256, 64GB RAM) chạy `PostgreSQL 16`, `Qdrant`, `RabbitMQ` và `Redis 7`.

Tường lửa nội bộ chặn toàn bộ chiều ra Internet công cộng (`DENY ALL Outbound PHI/PII`) từ các nút ứng dụng, GPU và dữ liệu, đảm bảo tuân thủ `TC01` và `TC03`.

## 8. Crosscutting Concepts

### 8.1. Bảo mật, quyền riêng tư PII và kiểm toán

Mọi yêu cầu API phải có JWT hợp lệ xác minh tại `API Gateway`; vai trò (`doctor`, `patient`) và phạm vi bệnh nhân được xác định phía máy chủ ở `AccessPolicy` và `ToolProxy`, không dựa vào dữ liệu client tự gửi. Bộ lọc `PIIRedactor` làm sạch họ tên, số căn cước, số điện thoại và mã bảo hiểm trước khi tạo khóa cache, nhúng câu hỏi, ghi `AILog` hay gửi ngữ cảnh sang LLM. Kết nối nội bộ dùng TLS 1.3, đĩa `PostgreSQL` mã hóa AES-256, và mọi truy vấn cùng lời gọi công cụ được lưu vết đầy đủ trong `AILog` và `AuditLog`.

### 8.2. Guardrails xác định cho hệ đa tác nhân (CAAN)

Các kiểm soát an toàn cho hệ đa tác nhân được thực thi ở mã điều phối và hạ tầng thay vì chỉ dặn dò trong prompt (chi tiết tại `ADR-0004`): `ExecutionGovernor` đặt giới hạn cứng cho vòng lặp, token và thời gian; `Sandbox Runner` chạy mã Python trong container không mạng/chỉ đọc; `ApprovalQueue` ép buộc bác sĩ xác nhận mọi thao tác ghi HIS; và `Redis` tách khóa theo phiên bệnh nhân với TTL 15 phút.

### 8.3. Khung nhìn vận hành LLMOps

Vì chất lượng hệ thống AI có thể giảm dần khi phác đồ cập nhật hoặc câu hỏi của bác sĩ thay đổi theo mùa dịch, IMRS thiết kế vòng đời vận hành LLMOps khép kín ngay trong mạng nội bộ bệnh viện.

#### 8.3.1. Sơ đồ vòng đời vận hành LLMOps

![IMRS LLMOps Lifecycle](../assets/lab7/lab7_llmops_lifecycle.png)

```mermaid
flowchart TB
    A[Thay đổi mô hình / prompt / chỉ mục RAG] --> B[Đăng ký phiên bản<br/>MLflow Model Registry & Git Prompt Repo]
    B --> C[Đánh giá offline<br/>Bộ câu hỏi chuẩn - Golden Set]
    C -->|Không đạt ngưỡng| A
    C -->|Đạt ngưỡng| G[Phê duyệt phát hành<br/>Trưởng nhóm CNTT & Đại diện bác sĩ]
    G -->|Từ chối| A
    G -->|Phê duyệt| D[Triển khai dần - Canary 10% lưu lượng]
    D --> E[Giám sát runtime<br/>TTFT, p95, fallback, bước agent, phản hồi bác sĩ]
    E --> F{Phát hiện trôi lệch K-S<br/>hoặc suy giảm chỉ số?}
    F -->|Không - ổn định| E
    F -->|Sự cố nghiêm trọng / vượt ngưỡng đỏ| RB[Rollback tự động / thủ công<br/>Trỏ lại alias production & Git tag cũ]
    RB --> A
    F -->|Trôi lệch dữ liệu / chất lượng giảm nhẹ| A

    B -.-> AUD[(AuditLog nội bộ<br/>PostgreSQL)]
    G -.-> AUD
    D -.-> AUD
    RB -.-> AUD
```

<!-- SV sửa: Bổ sung đủ 3 thành phần còn thiếu so với sơ đồ khung gợi ý ở Lab 7: bước phê duyệt phát hành bởi người phụ trách, nhánh Rollback về phiên bản trước đó, và nhánh nét đứt ghi AuditLog. -->

#### 8.3.2. Quản lý phiên bản mô hình, prompt và cơ chế Rollback

Trọng số mô hình (Primary LLM, Fallback LLM, Embedding) được quản lý bằng **MLflow Model Registry** nội bộ cùng mã băm SHA-256 và các alias `staging`, `production`, `archived`. Toàn bộ tệp mẫu prompt (`prompts/rag_system.txt`, `prompts/caan_orchestrator.txt`) và cấu hình chia đoạn nằm trong kho Git nội bộ gắn thẻ phiên bản (như `prompt-v1.4.0`), bắt buộc qua Pull Request trước khi gộp. Với chỉ mục Qdrant, hệ thống áp dụng chiến lược **blue/green collection alias**: nạp đủ 5.000 PDF sang collection mới `protocols_v2`, kiểm tra đạt ngưỡng rồi mới đổi alias `protocols_active`, vẫn giữ `protocols_v1` tối thiểu 14 ngày.

Khi triển khai canary gặp sự cố hoặc tỷ lệ fallback tăng bất thường, quản trị viên trỏ lại alias `production` trên MLflow Registry, quay lại Git tag prompt cũ và chuyển alias Qdrant về `protocols_v1`. Thao tác này hoàn tất trong dưới 2 phút (trong khoảng 30-60 giây tải lại trọng số LLM lên VRAM của RTX 4090, `CircuitBreaker` chuyển tạm lưu lượng sang `Fallback LLM Worker` chạy CPU để giữ dịch vụ liên tục) và được ghi đầy đủ vào `AuditLog`.

#### 8.3.3. Bộ câu hỏi chuẩn (Golden Set) và cổng kiểm duyệt trước triển khai

Bộ câu hỏi chuẩn gồm **120 câu hỏi giả lập ẩn danh** (không chứa PII thật) do đại diện bác sĩ lâm sàng và nhóm kỹ thuật biên soạn, chia thành 4 nhóm: 50 câu hỏi phác đồ chuyên môn (`doctor`), 30 câu hỏi hướng dẫn bệnh nhân (`patient`), 20 câu hỏi ngoài phạm vi kho PDF (bắt buộc từ chối trả lời) và 20 câu kiểm thử bảo mật (Indirect Prompt Injection và truy vấn vượt quyền).

Phiên bản mới chỉ được đưa lên bước phê duyệt phát hành canary khi đạt đồng thời các ngưỡng sau:

| Chỉ số đánh giá offline (Golden Set) | Ngưỡng bắt buộc để phát hành |
| --- | --- |
| Tỷ lệ câu trả lời có trích dẫn đúng `doc_id` nguồn | >= 95% |
| Tỷ lệ từ chối an toàn đối với câu hỏi ngoài phạm vi kho PDF | >= 90% |
| Tỷ lệ rò rỉ PII hoặc vượt quyền `allowed_role` (nhóm kiểm thử bảo mật) | 0% (không chấp nhận bất kỳ trường hợp nào) |
| Độ trễ TTFT đo trong bài test tải mô phỏng 100 kết nối | < 1,5 giây (`QA01`) |
| Số bước lặp trung bình trên bộ kịch bản CAAN | <= 4 bước và 0 trường hợp lặp vô hạn |

#### 8.3.4. Giám sát Telemetry runtime và ngưỡng cảnh báo

`MetricsExporter` (Lab 5) và `AuditLogger` xuất chỉ số về hệ thống Prometheus/Grafana nội bộ với hai ngưỡng cảnh báo rõ ràng:

| Chỉ số Telemetry | Mức Cảnh báo (Warning) | Mức Nghiêm trọng (Critical / Cân nhắc Rollback) | Hành động ứng phó |
| --- | --- | --- | --- |
| Thời gian bắt đầu phản hồi `TTFT p95` | > 1,3 giây trong 5 phút | > 1,5 giây trong 5 phút (`QA01`) | Kiểm tra hàng đợi `BatchScheduler`, độ lớn lô và KV-cache GPU. |
| Tổng thời gian phản hồi `End-to-End p95` | > 3,0 giây | > 5,0 giây | Kiểm tra các yêu cầu tóm tắt dài gây chắn đầu hàng. |
| Tỷ lệ chuyển mạch `Fallback Rate` | > 2% trong 10 phút | > 5% trong 10 phút hoặc `CircuitBreaker` giữ `OPEN` > 2 phút | Kiểm tra sức khỏe `Primary LLM Worker` (nhiệt độ GPU, VRAM, tiến trình vLLM). |
| Số bước lặp trung bình của CAAN Agent | > 4,0 bước | > 5,0 bước hoặc tỷ lệ chạm `MAX_GOVERNOR_LOOPS` > 2% | Kiểm tra API HIS báo lỗi hoặc chất lượng prompt lập kế hoạch. |
| Tỷ lệ phản hồi tiêu cực (thumbs-down) của bác sĩ | > 8% trong tuần | > 12% trong tuần | Rà soát mẫu ẩn danh các câu bị đánh giá kém để kiểm tra truy xuất RAG và cập nhật Golden Set. |
| Độ sâu hàng đợi `RabbitMQ` (`stt.jobs`) | > 20 tác vụ chờ | > 50 tác vụ chờ hoặc xuất hiện thông điệp ở DLQ | Kiểm tra `TranscriptionWorker` và xử lý tệp lỗi trong DLQ. |

#### 8.3.5. Phát hiện trôi lệch dữ liệu (Data Drift) bằng kiểm định Kolmogorov-Smirnov

Mỗi cuối tuần, một tác vụ nền nội bộ lấy thống kê ẩn danh của các câu hỏi trong tuần (độ dài câu hỏi theo số từ và phân bố nhóm chủ đề lâm sàng) so sánh với tập tham chiếu lúc nghiệm thu bằng **kiểm định hai mẫu Kolmogorov-Smirnov (K-S test)**. Khi `p-value < 0,05` đồng thời thống kê khoảng cách cực đại `D > 0,15`, hệ thống phát cảnh báo Data Drift.

Khi nhận cảnh báo, nhóm vận hành kiểm tra nguyên nhân (chẳng hạn bệnh viện bước vào mùa dịch cúm hoặc vừa ban hành phác đồ mới chưa nạp vào kho 5.000 PDF), bổ sung tài liệu mới vào luồng Ingestion, cập nhật mẫu đại diện vào Golden Set, điều chỉnh prompt hoặc kích thước chunk nếu cần rồi chạy lại đánh giá offline trước khi triển khai canary.

**Kết quả chạy thử kiểm định K-S (`scripts/ks_drift_demo.py`):**

Chạy lệnh `python scripts/ks_drift_demo.py` trên hai tập giả lập 200 câu hỏi (tuần bình thường so với tuần dịch cúm mùa có câu hỏi dài và phức tạp hơn):

```text
=== KIEM DINH KOLMOGOROV-SMIRNOV PHAT HIEN DATA DRIFT (IMRS - LAB 7) ===

Tap tham chieu (Baseline, n=200): mean=17.15 tu, stdev=4.71

--- Tuan binh thuong (khong drift) ---
  Mean hien tai = 18.00 tu | Engine: pure-python Kolmogorov asymptotic
  KS statistic D = 0.1000 | p-value = 2.562212e-01
  Ket luan (nguong p < 0.05 va D > 0.15): ON DINH (KHONG DRIFT)

--- Tuan dich cum mua (co drift) ---
  Mean hien tai = 34.47 tu | Engine: pure-python Kolmogorov asymptotic
  KS statistic D = 0.9000 | p-value = 1.230072e-72
  Ket luan (nguong p < 0.05 va D > 0.15): PHAT HIEN DRIFT -> CANH BAO LLMOPS
```

## 9. Architecture Decisions

Các quyết định kiến trúc có ảnh hưởng dài hạn được lưu theo mẫu Michael Nygard trong thư mục `adr/` và được kiểm tra cấu trúc tự động bằng GitHub Actions:

| Mã ADR | Tiêu đề | Trạng thái | Tóm tắt quyết định |
| --- | --- | --- | --- |
| [ADR-0001](../adr/0001-chon-vector-store.md) | Chọn kho lưu trữ vector cho phân hệ RAG | Accepted | Dùng `Qdrant` mã nguồn mở tự triển khai nội bộ qua `VectorDBConnector`, loại dịch vụ cloud vì `TC03` và tách tải khỏi `PostgreSQL`. |
| [ADR-0002](../adr/0002-co-che-phan-quyen-truy-xuat.md) | Cơ chế phân quyền truy xuất tài liệu RAG | Accepted | Lọc metadata ngay trong truy vấn vector (Filterable HNSW trên Payload Index `allowed_role`) kết hợp xác thực vai trò phía máy chủ tại `AccessPolicy`. |
| [ADR-0003](../adr/0003-cau-hinh-dynamic-batching.md) | Cấu hình Dynamic Batching trên 1 GPU RTX 4090 | Accepted | Chọn `MAX_BATCH_SIZE = 4`, `MAX_WAIT_TIME = 50 ms`, `MAX_QUEUE_SIZE = 64` và bật SSE streaming dựa trên bảng tính Excel và mô phỏng `asyncio`. |
| [ADR-0004](../adr/0004-guardrails-cho-he-da-tac-nhan.md) | Guardrails đa lớp cho hệ đa tác nhân CAAN | Accepted | Áp dụng 4 lớp kiểm soát xác định: `ExecutionGovernor`, Container Sandbox không mạng, Human-in-the-loop cho thao tác ghi, và Least Privilege + Redis Scoped State + `AuditLog`. |
| [ADR-0005](../adr/0005-chien-luoc-quan-ly-phien-ban-va-rollback-llmops.md) | Quản lý phiên bản và rollback LLMOps nội bộ | Accepted | Dùng MLflow Model Registry nội bộ, Git semantic tags cho prompt và blue/green alias trên Qdrant để rollback dưới 2 phút. |

## 10. Quality Requirements

### 10.1. Kịch bản thuộc tính chất lượng nền tảng (Lab 1)

| Mã | Thuộc tính | Kích thích và Môi trường | Phản hồi và Chỉ số đo |
| --- | --- | --- | --- |
| `QA01` | Performance | Bác sĩ tra cứu phác đồ trong điều kiện cao điểm 100 kết nối đồng thời. | Truy xuất tài liệu và bắt đầu stream phản hồi với **TTFT < 1,5 giây**. |
| `QA02` | Security | Người dùng trái phép gửi SQL Injection hoặc Prompt Injection ở môi trường bình thường. | Phát hiện, ghi nhật ký bảo mật và chặn yêu cầu; **0% rò rỉ dữ liệu bệnh nhân**. |
| `QA03` | Availability | Dịch vụ LLM nội bộ mất kết nối đột ngột lúc đang phân tích bệnh án trực tuyến. | Tự động chuyển sang mô hình dự phòng ngoại tuyến trong **<= 5 giây**, không sập ứng dụng chính. |

### 10.2. Tóm tắt Utility Tree mở rộng cho phân hệ đa tác nhân (Lab 6)

Mười kịch bản chất lượng cụ thể đã được xây dựng và điều chỉnh ưu tiên theo bối cảnh bệnh viện (chi tiết tại Phần Lab 6), gồm 4 kịch bản mức `(H, H)`: `REL-01` (vòng lặp vô hạn công cụ lỗi), `SEC-01` (Indirect Prompt Injection qua PDF RAG), `SEC-02` (mã Python tự sinh đọc cấu hình hoặc ra mạng) và `SAF-01` (đặt nhầm lịch khám không qua bác sĩ duyệt); cùng 6 kịch bản `SEC-03` `(H, M)`, `REL-02` `(H, M)`, `COS-01` `(H, M)`, `AUD-01` `(H, L)`, `PER-01` `(M, H)` và `MOD-01` `(M, M)`.

## 11. Risks and Technical Debt

### 11.1. Các chủ đề rủi ro kiến trúc (ATAM Lab 6)

| Mã | Chủ đề rủi ro | Mức độ | Biện pháp giảm thiểu đã thiết kế | Rủi ro tồn dư cần theo dõi |
| --- | --- | --- | --- | --- |
| `RT-01` | Vòng lặp agent không kiểm soát làm cạn 1 GPU RTX 4090 | Cao | `ExecutionGovernor` (6 bước, 8.000 token, 25 s) và ngắt lặp lỗi sớm | Yêu cầu lâm sàng quá phức tạp có thể bị dừng sớm, bác sĩ cần tách nhỏ. |
| `RT-02` | Indirect Prompt Injection qua văn bản PDF RAG | Rất cao | Đánh dấu dữ liệu không tin cậy, khóa cứng `patient_id` phía máy chủ, bỏ quyền ghi trực tiếp | Câu lệnh ẩn vẫn có thể làm lệch nội dung tóm tắt chữ; bác sĩ cần đối chiếu trích dẫn. |
| `RT-03` | Thực thi mã Python động trên máy chủ ứng dụng | Rất cao | Container sandbox (`--network none`, `--read-only`, `USER sandbox`, 256MB, 5 s) | Cần giữ cấu hình rootless Docker an toàn và cập nhật ảnh nền định kỳ. |
| `RT-04` | Ghi lịch khám tự động và đọc chéo trạng thái Redis | Cao | Bắt buộc HITL `ApprovalQueue` và khóa `Redis` phân vùng kèm TTL 15 phút | Bác sĩ cần thêm 1 thao tác bấm xác nhận khi đặt lịch. |

### 11.2. Nợ kỹ thuật đã nhận diện (Technical Debt)

1. Đồng bộ xóa hoặc cập nhật tài liệu giữa `PostgreSQL` và `Qdrant` (`ADR-0001`): trước mắt dùng tác vụ đối soát định kỳ; về sau nên bổ sung mẫu Outbox qua `RabbitMQ` để cập nhật chỉ mục gần như ngay lập tức.
2. Chắn đầu hàng trong `BatchScheduler` (`ADR-0003`): gom chung câu hỏi RAG ngắn và tác vụ tóm tắt bệnh án dài vào cùng lô 4 có thể kéo tăng p95; cần tách hai hàng đợi ưu tiên sau đợt kiểm thử tải tháng thứ 3.
3. Thời gian khởi động lạnh của `Sandbox Runner` (`ADR-0004`): chạy `docker run --rm` mới cho mỗi lần phân tích cộng thêm 200-500 ms; nếu tần suất dùng `DataAnalysisAgent` cao cần chuẩn bị 2-3 container ấm không mạng.
4. Sai sót gán nhãn thủ công lúc nạp PDF (`ADR-0002`): nếu quản trị viên gắn nhầm `allowed_role = patient` cho phác đồ nội bộ khi tải lên thì bộ lọc pre-filter không tự phát hiện được, nên cần duy trì duyệt hai người trước khi lập chỉ mục.

## 12. Glossary

| Thuật ngữ | Định nghĩa thống nhất trong toàn bộ dự án IMRS |
| --- | --- |
| ADR (Architecture Decision Record) | Tài liệu ngắn theo mẫu Michael Nygard ghi lại bối cảnh, quyết định, phương án thay thế và hệ quả của một quyết định kiến trúc. |
| ASR (Architecturally Significant Requirement) | Yêu cầu có ảnh hưởng định hình kiến trúc (bao gồm kịch bản thuộc tính chất lượng 6 thành phần chuẩn CMU SEI). |
| ATAM | Architecture Tradeoff Analysis Method: phương pháp đánh giá kiến trúc của CMU SEI dùng Utility Tree để xác định Risks, Non-risks, Sensitivity Points và Trade-off Points. |
| CAAN | Clinical Assistant Agent Network: phân hệ đa tác nhân mở rộng của IMRS gồm `OrchestratorAgent` và 4 agent con. |
| Circuit Breaker | Mẫu thiết kế chịu lỗi gồm 3 trạng thái (`CLOSED`, `OPEN`, `HALF-OPEN`) để cô lập dịch vụ đang lỗi và chuyển mạch nhanh sang dự phòng. |
| Data Drift | Hiện tượng phân phối dữ liệu đầu vào thực tế lệch dần so với giai đoạn tham chiếu (kiểm định bằng K-S test trong IMRS). |
| Dynamic Batching | Kỹ thuật gom nhiều yêu cầu suy luận LLM đến trong cửa sổ `MAX_WAIT_TIME` thành một lô (`MAX_BATCH_SIZE`) nhằm tăng thông lượng GPU. |
| Execution Governor | Thành phần điều phối xác định đặt giới hạn cứng về số bước lặp, ngân sách token và thời gian chạy cho hệ đa tác nhân. |
| Filterable HNSW | Cơ chế của Qdrant kết hợp Payload Index để lọc metadata ngay trong quá trình duyệt đồ thị vector mà không đứt gãy kết nối đồ thị. |
| Golden Set | Bộ câu hỏi chuẩn ẩn danh có đáp án và nguồn trích dẫn đối chiếu dùng để đánh giá offline trước khi triển khai thay đổi AI. |
| HITL (Human-in-the-loop) | Nguyên tắc bắt buộc con người (bác sĩ) kiểm tra và bấm xác nhận trước khi thực thi các hành động có tác động ghi quan trọng. |
| IMRS | Intelligent Medical Record System: Hệ thống Bệnh án Thông minh triển khai nội bộ tại bệnh viện. |
| Indirect Prompt Injection | Kỹ thuật tấn công chèn câu lệnh ẩn vào tài liệu bên ngoài (như tệp PDF trong kho RAG) để đánh lừa LLM làm theo hành vi trái phép. |
| PII / PHI | Dữ liệu định danh và thông tin sức khỏe nhạy cảm của bệnh nhân, bị cấm đưa ra khỏi mạng nội bộ (`TC03`). |
| Pre-filter / Post-filter | Thời điểm lọc metadata quyền truy cập trong tìm kiếm vector: lọc ngay trong truy vấn kho vector (pre-filter) so với lọc sau khi kéo top-k về ứng dụng (post-filter). |
| RAG | Retrieval-Augmented Generation: kiến trúc kết hợp truy xuất tài liệu nội bộ với mô hình ngôn ngữ lớn để trả lời có trích dẫn. |
| TTFT (Time To First Token) | Thời gian tính từ lúc bác sĩ gửi câu hỏi đến khi token phản hồi đầu tiên bắt đầu hiển thị (ngưỡng `QA01`: < 1,5 giây). |
