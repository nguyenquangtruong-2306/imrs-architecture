# Lab 5: Mô hình C4 và chiến thuật phục vụ mô hình LLM (Model Serving)

- Sinh viên thực hiện: Nguyễn Quang Trường (MSSV: 29212730635)
- Môn học: CMU-SE 403: Kiến trúc và Thiết kế Phần mềm (Tích hợp AI/ML)
- Hệ thống: Intelligent Medical Record System (IMRS), phân hệ LLM Serving Gateway

## 1. Bối cảnh phục vụ mô hình nội bộ

Trong hạ tầng on-premise của bệnh viện, máy chủ AI chỉ có sẵn **1 GPU NVIDIA RTX 4090 (24GB VRAM)** (`TC02`) nhưng phải phục vụ song song hai tính năng: Trợ lý tra cứu phác đồ RAG (Lab 4) và Tóm tắt bệnh án (`UC05`). Vào giờ cao điểm có 100 kết nối đồng thời với yêu cầu thời gian bắt đầu phản hồi TTFT nhỏ hơn 1,5 giây (`QA01`). Ngoài ra, khi dịch vụ LLM chính mất kết nối đột ngột, hệ thống phải tự chuyển sang mô hình dự phòng chạy CPU trong vòng 5 giây mà không làm gián đoạn ứng dụng chính (`QA03`, `TC04`).

Lab 5 giải quyết bài toán này ở mức thiết kế kiến trúc và ước lượng năng lực: ánh xạ chiến thuật chuẩn giáo trình, xây dựng bộ sơ đồ C4 ba cấp độ, mô hình hóa luồng chuyển mạch Circuit Breaker, vẽ sơ đồ triển khai bảo đảm ràng buộc PII và tính toán đánh đổi Latency/Throughput cho cấu hình Dynamic Batching.

## 2. Lựa chọn và ánh xạ chiến thuật kiến trúc (Tactics Mapping)

Các chiến thuật dưới đây được đối chiếu theo danh mục của **Bass, Clements & Kazman (*Software Architecture in Practice*)**. Ở bản nháp đầu tiên, AI tự đặt một số tên không có trong giáo trình như *"Caching Tactic"*, *"Circuit Breaker Tactic"* và *"Failover Tactic"*. Tôi đã hiệu chỉnh lại về tên và nhóm chuẩn gồm `Maintain Multiple Copies of Data`, `Exception Detection`, `Removal from Service`, `Degradation` và `Spare`.

| Chiến thuật (chuẩn Bass, Clements & Kazman) | Nhóm chiến thuật | ASR phục vụ | Thành phần hiện thực | Tác động phụ (Trade-off) |
| --- | --- | --- | --- | --- |
| `Schedule Resources` (Dynamic Batching) | Performance (Manage Resources) | QA01 (Thông lượng giờ cao điểm trên 1 GPU RTX 4090) | `BatchScheduler` | Tăng thêm độ trễ chờ gom lô tối đa `MAX_WAIT_TIME` (50 ms) trước khi đẩy vào GPU. |
| `Maintain Multiple Copies of Data` (Caching) | Performance (Manage Resources) | QA01 (Rút ngắn TTFT cho câu hỏi phác đồ lặp lại) | `ResponseCache` (Redis) | Tốn thêm RAM và có nguy cơ trả nội dung cũ nếu phác đồ cập nhật nhưng chưa xóa khóa cache. |
| `Bound Queue Sizes` | Performance (Manage Resources) | QA01 (Tránh tràn bộ nhớ và chờ vô hạn khi tải tăng đột biến) | `BatchScheduler`, `MessageQueue` | Yêu cầu vượt sức chứa hàng đợi sẽ bị từ chối sớm (`429`/`503`) thay vì xếp hàng tiếp. |
| `Introduce Concurrency` | Performance (Manage Resources) | QA01 (Xử lý 100 kết nối đồng thời, SSE streaming) | `LLM Serving Gateway` (FastAPI asyncio) | Tăng độ phức tạp kiểm soát luồng bất đồng bộ và ngữ cảnh kết nối đồng thời. |
| `Limit Event Response` | Performance (Control Resource Demand) | QA01, QA02 (Ngăn một người dùng chiếm trọn GPU) | `RateLimiter` (Token Bucket) | Người dùng gửi liên tiếp nhiều câu hỏi trong thời gian ngắn sẽ bị giới hạn tạm thời. |
| `Heartbeat` và `Exception Detection` | Availability (Detect Faults) | QA03 (Phát hiện mất kết nối LLM chính trong <= 5 giây) | `CircuitBreaker`, `MetricsExporter` | Tốn một lượng nhỏ tài nguyên thăm dò định kỳ; nếu đặt timeout quá ngắn dễ chuyển mạch nhầm khi GPU hơi chậm. |
| `Removal from Service` (trạng thái Open của Circuit Breaker) | Availability (Prevent Faults) | QA03 (Cách ly tạm nút LLM lỗi, tránh xếp hàng treo) | `CircuitBreaker` | Mọi yêu cầu trong thời gian mở mạch bị buộc đi qua mô hình dự phòng dù LLM chính có thể vừa hồi lại ngay sau đó. |
| `Degradation` kết hợp `Spare` (Fallback offline model) | Availability (Recover from Faults) | QA03, TC04 (Duy trì dịch vụ khi GPU/LLM chính gặp sự cố) | `Fallback LLM Worker` (CPU) | Mô hình dự phòng nhỏ hơn nên tốc độ sinh token chậm hơn và chất lượng câu trả lời giảm. |
| `Retry` (có giới hạn và backoff ở trạng thái Half-Open) | Availability (Recover from Faults) | QA03 (Kiểm tra phục hồi LLM chính an toàn) | `CircuitBreaker` | Tăng nhẹ độ trễ cho yêu cầu thăm dò nếu nút chính vẫn chưa sẵn sàng. |

## 3. Bộ sơ đồ kiến trúc theo mô hình C4 (Level 1 đến Level 3)

### 3.1. C4 Level 1: System Context Diagram

![IMRS C4 Level 1 System Context](../assets/lab5/lab5_c4_l1_context.png)

```plantuml
@startuml
!include <C4/C4_Context>
title IMRS - System Context Diagram (C4 Level 1)

Person(doctor, "Bác sĩ (Clinician)", "Tải bệnh án, ghi âm lời dặn, tra cứu phác đồ điều trị và xem gợi ý AI.")
Person(patient, "Bệnh nhân (Patient)", "Tra cứu tài liệu hướng dẫn phổ thông theo phạm vi quyền được cấp.")

System(imrs, "Intelligent Medical Record System (IMRS)", "Hệ thống bệnh án thông minh chạy nội bộ: bóc tách bệnh án (OCR/NER), chuyển giọng nói (STT), tra cứu RAG có trích dẫn và tóm tắt lâm sàng.")

System_Ext(his, "Hệ thống HIS bệnh viện", "Hệ thống quản lý hồ sơ bệnh viện nội bộ cung cấp danh mục bệnh nhân, dữ liệu tương tác thuốc và lịch tái khám.")

Rel(doctor, imrs, "Tải bệnh án, ghi âm, đặt câu hỏi phác đồ", "HTTPS / Web Browser")
Rel(patient, imrs, "Xem tài liệu hướng dẫn phổ thông", "HTTPS / Web Portal")
Rel(imrs, his, "Đồng bộ mã hồ sơ, tra cứu tương tác thuốc và lịch khám", "HTTPS/REST nội bộ (Intranet)")

SHOW_LEGEND()
@enduml
```

### 3.2. C4 Level 2: Container Diagram

![IMRS C4 Level 2 Container Diagram](../assets/lab5/lab5_c4_l2_container.png)

```plantuml
@startuml
!include <C4/C4_Container>
title IMRS - Container Diagram (C4 Level 2)
LAYOUT_TOP_DOWN()

Person(doctor, "Bác sĩ", "Người dùng chuyên môn trong mạng nội bộ bệnh viện")
Person(patient, "Bệnh nhân", "Người dùng đọc hướng dẫn phổ thông")
System_Ext(his, "Hệ thống HIS nội bộ", "Dịch vụ hồ sơ, tương tác thuốc, lịch khám")

System_Boundary(imrs, "Intelligent Medical Record System (On-Premise)") {
    Container(webapp, "Web App", "Browser SPA (WebView, SpeechInterface)", "Giao diện tải bệnh án, ghi âm và chat streaming với AI.")
    Container(apigw, "API Gateway", "Nginx / Reverse Proxy", "Chấm dứt TLS, xác thực JWT, định tuyến và bảo vệ biên.")
    Container(backend, "IMRS Backend", "Python / FastAPI", "WebUIController, RecordParser, PIIRedactor, AccessPolicy, QueryOrchestrator, DB Connectors.")
    Container(serving, "LLM Serving Gateway", "Python / FastAPI + asyncio", "Định tuyến tác vụ LLM, giới hạn tần suất, cache, gom lô động và Circuit Breaker.")
    Container(primary_llm, "Primary LLM Worker", "vLLM / Local GPU RTX 4090", "Phục vụ mô hình LLM lượng tử hóa chính (24GB VRAM).")
    Container(fallback_llm, "Fallback LLM Worker", "llama.cpp / CPU Server", "Mô hình nhỏ dự phòng chạy ngoại tuyến khi LLM chính mất kết nối.")
    Container(embed, "EmbeddingService", "Python / ONNX CPU", "Sinh vector nhúng đa ngôn ngữ nội bộ cho truy vấn và nạp PDF.")
    Container(stt_worker, "TranscriptionWorker", "Python / Whisper STT", "Giải mã tệp âm thanh lời dặn bất đồng bộ từ hàng đợi.")
    ContainerQueue(mq, "Message Queue", "RabbitMQ", "Hàng đợi AMQP đệm tác vụ âm thanh và nạp tài liệu nền.")
    ContainerDb(pg, "PostgreSQL", "PostgreSQL 16", "Lưu Patient, MedicalRecord, AILog và AuditLog.")
    ContainerDb(qdrant, "Vector Store", "Qdrant (Self-hosted)", "Lưu vector đoạn phác đồ kèm Payload Index allowed_role.")
    ContainerDb(redis, "Redis", "Redis 7", "Lưu ResponseCache, bộ đếm RateLimiter và trạng thái phiên ngắn hạn.")
}

Rel(doctor, webapp, "Sử dụng", "HTTPS")
Rel(patient, webapp, "Tra cứu hướng dẫn", "HTTPS")
Rel(webapp, apigw, "Gửi yêu cầu UI, upload tệp, nhận SSE stream", "HTTPS/REST, SSE")
Rel(apigw, backend, "Chuyển tiếp yêu cầu đã xác thực JWT", "HTTP/REST")
Rel(apigw, mq, "Đẩy sự kiện audio_uploaded", "AMQP 0-9-1")
Rel(mq, stt_worker, "Nhận tác vụ giải mã âm thanh", "AMQP 0-9-1")
Rel(stt_worker, pg, "Lưu văn bản đã giải mã", "SQL / TCP 5432")
Rel(backend, pg, "Đọc/ghi Patient, MedicalRecord, AILog", "SQL / TCP 5432")
Rel(backend, qdrant, "Tìm kiếm vector có pre-filter allowed_role", "gRPC")
Rel(backend, embed, "Nhúng câu hỏi và tài liệu PDF", "HTTP/gRPC nội bộ")
Rel(backend, serving, "Gửi prompt đã khử PII yêu cầu suy luận", "HTTP/REST streaming")
Rel(backend, his, "Tra cứu thông tin bệnh nhân / lịch khám", "HTTPS/REST nội bộ")
Rel(serving, redis, "Đọc/ghi ResponseCache và RateLimit", "Redis Protocol")
Rel(serving, primary_llm, "Gửi lô suy luận (Dynamic Batching)", "HTTP/gRPC nội bộ")
Rel(serving, fallback_llm, "Chuyển mạch khi CircuitBreaker mở (Open)", "HTTP/REST nội bộ")

SHOW_LEGEND()
@enduml
```

### 3.3. C4 Level 3: Component Diagram của LLM Serving Gateway

![LLM Serving Gateway C4 Level 3 Component Diagram](../assets/lab5/lab5_c4_l3_component.png)

```plantuml
@startuml
!include <C4/C4_Component>
title LLM Serving Gateway - Component View (C4 Level 3)
LAYOUT_LEFT_RIGHT()

Container(backend, "IMRS Backend", "Python / FastAPI", "Điều phối nghiệp vụ, khử PII và truy vấn RAG")
ContainerDb(redis, "Redis", "Redis 7", "Kho đệm trong bộ nhớ cho cache câu trả lời và bộ đếm rate limit")

Container_Boundary(gw, "LLM Serving Gateway") {
    Component(router, "RequestRouter", "Python / FastAPI", "Tiếp nhận và định tuyến yêu cầu theo loại tác vụ (RAG hoặc Tóm tắt bệnh án).")
    Component(limiter, "RateLimiter", "Token Bucket / Python", "Giới hạn tần suất gửi yêu cầu theo user_id để chống nghẽn GPU.")
    Component(cache, "ResponseCache", "Python / Redis Client", "Kiểm tra và trả lời tức thì các câu hỏi phác đồ trùng lặp theo cặp (query, role).")
    Component(batcher, "BatchScheduler", "Python / asyncio Queue", "Gom lô động tối đa BATCH_SIZE=4 hoặc chờ tối đa MAX_WAIT_TIME=50ms, giới hạn hàng đợi.")
    Component(breaker, "CircuitBreaker", "Python State Machine", "Giám sát lỗi/timeout (Closed/Open/Half-Open) và điều hướng sang mô hình dự phòng.")
    Component(metrics, "MetricsExporter", "Prometheus Client", "Thu thập và xuất chỉ số TTFT, p95 latency, kích thước lô, tỷ lệ fallback và độ dài hàng đợi.")
}

Container(primary, "Primary LLM Worker", "GPU RTX 4090 (24GB VRAM)", "Mô hình LLM chính chạy suy luận theo lô và stream token.")
Container(fallback, "Fallback LLM Worker", "CPU Server", "Mô hình dự phòng ngoại tuyến chạy chế độ suy giảm (degraded).")
Container(monitor, "Monitoring Stack", "Prometheus / Grafana (Intranet)", "Bảng điều khiển giám sát vận hành và cảnh báo sự cố.")

Rel(backend, router, "Gửi prompt đã khử PII", "HTTP/REST, SSE streaming")
Rel(router, limiter, "Kiểm tra hạn mức người dùng", "In-process call")
Rel(limiter, redis, "Đọc/cập nhật token bucket", "Redis Protocol")
Rel(router, cache, "Tra cứu câu trả lời đã lưu", "In-process call")
Rel(cache, redis, "GET / SETEX theo khóa có gắn vai trò", "Redis Protocol")
Rel(router, batcher, "Đưa yêu cầu Cache Miss vào hàng đợi gom lô", "asyncio Queue")
Rel(batcher, breaker, "Gửi lô suy luận (tối đa 4 yêu cầu)", "In-process async call")
Rel(breaker, primary, "Gửi lô khi mạch Closed hoặc thăm dò Half-Open", "HTTP/gRPC streaming")
Rel(breaker, fallback, "Chuyển hướng khi mạch Open (gắn cờ degraded=true)", "HTTP/REST streaming")
Rel(router, metrics, "Ghi nhận TTFT và tỷ lệ cache hit", "In-process call")
Rel(batcher, metrics, "Ghi nhận batch size và queue depth", "In-process call")
Rel(breaker, metrics, "Ghi nhận số lần lỗi và chuyển trạng thái mạch", "In-process call")
Rel(monitor, metrics, "Thu thập chỉ số định kỳ (/metrics)", "HTTP Pull")

SHOW_LEGEND()
@enduml
```

### 3.4. Bảng rà soát bộ sơ đồ C4 do AI sinh

| # | Tiêu chí rà soát | Đạt? | Lỗi AI đã phát hiện và chỉnh sửa |
| --- | --- | --- | --- |
| 1 | Mỗi phần tử có tên, loại, công nghệ và trách nhiệm rõ ràng | Đạt | Bản nháp Level 2 của AI ghi chung chung `"Database"` và `"AI Service"` không có công nghệ cụ thể. Đã ghi rõ `PostgreSQL 16`, `Qdrant`, `vLLM / GPU RTX 4090`, `llama.cpp / CPU`. |
| 2 | Mọi quan hệ có nhãn hành động và giao thức | Đạt | Bản nháp Level 3 thiếu nhãn giao thức giữa `RequestRouter` và các thành phần bên trong (`In-process call`, `asyncio Queue`) và thiếu nhãn `SSE streaming`. Đã bổ sung đầy đủ. |
| 3 | Không có phần tử "ma" do AI tự thêm mà không có lý do | Đạt | AI tự thêm `"Cloud Load Balancer"` và `"OpenAI Fallback API"` vào Level 2 dù vi phạm `TC01` và `TC03`. Đã xóa bỏ hoàn toàn. |
| 4 | Tên phần tử nhất quán giữa Level 1, 2, 3 và với Lab 4 | Đạt | AI đặt tên `"RAG Backend"` ở Level 2 nhưng gọi `"IMRS Backend"` ở Level 3. Đã thống nhất thành `IMRS Backend`, `Vector Store (Qdrant)`, `LLM Serving Gateway`, `ResponseCache`. |
| 5 | Đúng cấp độ trừu tượng (không lẫn component vào sơ đồ container) | Đạt | Bản nháp Level 2 vẽ cả `PIIRedactor`, `BatchScheduler` và `CircuitBreaker` ngang hàng với `PostgreSQL`. Đã gom về đúng container `IMRS Backend` và `LLM Serving Gateway`, chỉ tách chi tiết ở Level 3. |
| 6 | Có chú giải (legend) và hiển thị không lỗi cú pháp | Đạt | Bản nháp Level 3 thiếu `SHOW_LEGEND()` và thiếu `MetricsExporter`. Đã thêm đủ cả hai và kiểm tra render ảnh sạch lỗi. |

## 4. Sequence Diagram kịch bản lỗi và Deployment View

### 4.1. Sequence Diagram kịch bản lỗi Circuit Breaker (Closed -> Open -> Half-Open -> Closed)

![IMRS Circuit Breaker Failover Sequence Diagram](../assets/lab5/lab5_circuit_breaker_seq.png)

```plantuml
@startuml
title Kịch bản chịu lỗi LLM bằng Circuit Breaker và Fallback Worker (IMRS)
autonumber
skinparam shadowing false
skinparam responseMessageBelowArrow true

actor "Bác sĩ" as Doc
participant "IMRS Backend" as BE
participant "CircuitBreaker\n(LLM Serving Gateway)" as CB
participant "Primary LLM Worker\n(RTX 4090)" as Pri
participant "Fallback LLM Worker\n(CPU Offline)" as Fb
database "AuditLogger\n(PostgreSQL)" as DB

note over CB : Trạng thái ban đầu: CLOSED\n(failure_threshold = 3, timeout = 3s, cooldown = 30s)

loop 3 yêu cầu liên tiếp gặp sự cố timeout
  Doc -> BE : Gửi yêu cầu tra cứu / phân tích
  activate BE
  BE -> CB : infer(prompt)
  activate CB
  CB -> Pri : POST /generate (timeout = 3s)
  activate Pri
  Pri --x CB : Timeout / Connection Refused
  deactivate Pri
  CB -> CB : failure_count += 1
  CB --> BE : Lỗi tạm thời (hoặc chuyển dự phòng tức thì)
  deactivate CB
  deactivate BE
end

note over CB #FFDDDD : failure_count == 3 -> Chuyển sang trạng thái OPEN\n(Ngừng gửi lưu lượng sang Primary trong 30 giây)

Doc -> BE : Yêu cầu phân tích bệnh án tiếp theo
activate BE
BE -> CB : infer(prompt)
activate CB
CB -> Fb : Chuyển trực tiếp sang Fallback Worker (không chờ Primary)
activate Fb
Fb --> CB : Token stream phản hồi (mô hình nhẹ CPU)
deactivate Fb
CB -> DB : Ghi AILog (is_degraded = true, circuit_state = OPEN)
activate DB
DB --> CB : Logged
deactivate DB
CB --> BE : Response stream + metadata { "degraded": true }
deactivate CB
BE --> Doc : Hiển thị câu trả lời kèm cảnh báo:\n"Hệ thống đang chạy mô hình dự phòng (chế độ suy giảm)"
deactivate BE

... Sau thời gian chờ cooldown = 30 giây ...

note over CB #FFF3CD : Hết cooldown -> Chuyển sang trạng thái HALF-OPEN\n(Cho phép 1 yêu cầu thăm dò gửi tới Primary LLM)

Doc -> BE : Yêu cầu mới (yêu cầu thăm dò)
activate BE
BE -> CB : infer(prompt)
activate CB
CB -> Pri : Thử lại POST /generate (probe request)
activate Pri

alt Primary LLM đã hồi phục
  Pri --> CB : 200 OK + Token stream
  deactivate Pri
  note over CB #D4EDDA : Thành công -> Đặt lại failure_count = 0,\nchuyển về trạng thái CLOSED
  CB --> BE : Response stream + metadata { "degraded": false }
  BE --> Doc : Trả lời đầy đủ bằng mô hình chính
else Primary LLM vẫn lỗi
  Pri --x CB : Timeout / Error
  note over CB #FFDDDD : Thăm dò thất bại -> Quay về OPEN,\ngia hạn cooldown thêm 30 giây
  CB -> Fb : Fallback tức thì
  activate Fb
  Fb --> CB : Token stream dự phòng
  deactivate Fb
  CB --> BE : Response stream + metadata { "degraded": true }
  BE --> Doc : Trả lời kèm cảnh báo chế độ suy giảm
end

deactivate CB
deactivate BE
@enduml
```

Sơ đồ trên thể hiện đủ ba trạng thái của `CircuitBreaker` (`CLOSED`, `OPEN`, `HALF-OPEN` cùng hai nhánh kết thúc về `CLOSED` hoặc quay lại `OPEN`), ghi rõ cờ `is_degraded = true` vào bảng `AILog` (đồng nhất với mô hình dữ liệu ở Lab 2) và trả cảnh báo lên màn hình để bác sĩ biết câu trả lời đang đến từ mô hình dự phòng. Với mức timeout 3 giây và mô hình dự phòng CPU luôn nạp sẵn trong RAM, thời gian chuyển mạch nằm trong giới hạn 5 giây của `QA03`.

### 4.2. Deployment View (Kiến trúc triển khai nội bộ)

![IMRS On-Premise Deployment View](../assets/lab5/lab5_deployment.png)

```plantuml
@startuml
title IMRS - On-Premise Deployment View (Tuân thủ ràng buộc PII)
skinparam shadowing false
skinparam nodeStyle rectangle

cloud "External Internet\n(CHẶN HOÀN TOÀN EGRESS DỮ LIỆU Y TẾ)" as Net #FFEEEE

node "Hospital Intranet VLAN (10.20.0.0/16 - Mạng nội bộ bệnh viện)" as Intranet #F4F9FF {

  node "Clinical Workstations\n(Máy trạm khoa/phòng)" as ClientNode {
    artifact "Web App (Browser SPA)" as WebArt
  }

  node "Firewall / Internal Reverse Proxy\n(No Outbound Data Route)" as FW {
    artifact "API Gateway (Nginx TLS 1.3)" as GWArt
  }

  node "Application Server Node\n(CPU 16 cores, 64GB RAM)" as AppNode {
    artifact "IMRS Backend (FastAPI)" as BEArt
    artifact "LLM Serving Gateway" as ServingArt
    artifact "EmbeddingService (ONNX CPU)" as EmbArt
    artifact "Fallback LLM Worker (CPU)" as FbArt
    artifact "TranscriptionWorker (Whisper)" as SttArt
  }

  node "GPU Inference Server Node\n(1x NVIDIA RTX 4090 24GB VRAM)" as GPUNode {
    artifact "Primary LLM Worker (vLLM)" as PriArt
  }

  node "Data Server Node\n(RAID-10 Encrypted Disk, 64GB RAM)" as DataNode {
    database "PostgreSQL 16\n(AES-256 at rest)" as PGArt
    database "Qdrant Vector Store" as QDArt
    queue "RabbitMQ Broker" as MQArt
    database "Redis 7" as RDArt
  }

  node "Hospital HIS Server\n(Existing Intranet Node)" as HISNode {
    artifact "HIS APIs" as HISArt
  }
}

WebArt --> GWArt : HTTPS / TLS 1.3 (LAN)
GWArt --> BEArt : HTTP/REST (Internal)
GWArt --> MQArt : AMQP 0-9-1
BEArt --> ServingArt : HTTP/REST streaming
BEArt --> EmbArt : HTTP/gRPC
BEArt --> PGArt : SQL / TLS
BEArt --> QDArt : gRPC / TLS
BEArt --> HISArt : HTTPS (Intranet)
ServingArt --> PriArt : HTTP/gRPC (Internal 10GbE)
ServingArt --> FbArt : Localhost HTTP
ServingArt --> RDArt : Redis Protocol
SttArt --> MQArt : AMQP Consume
SttArt --> PGArt : SQL / TLS

FW -[#CC0000,dashed]up- Net : DENY ALL Outbound PHI/PII\n(Egress Firewall Rule)

legend bottom
  |= Vùng / Quy tắc |= Mục đích bảo mật và tuân thủ TC01-TC04 |
  | Hospital Intranet VLAN | Toàn bộ 4 nút máy chủ nằm vật lý trong phòng máy bệnh viện (on-premise). |
  | Egress Firewall DENY ALL | Chặn hoàn toàn kết nối đi ra Internet từ các nút ứng dụng, GPU và dữ liệu. |
  | Tách riêng GPU Inference Node | Dành trọn 24GB VRAM RTX 4090 cho Primary LLM; Fallback và Embedding chạy trên App Node CPU. |
endlegend
@enduml
```

Toàn bộ bốn nhóm nút triển khai (máy trạm lâm sàng, máy chủ ứng dụng, máy chủ GPU RTX 4090 và máy chủ dữ liệu) đều đặt trong VLAN nội bộ bệnh viện (`10.20.0.0/16`). Tường lửa áp dụng chính sách chặn mặc định chiều đi ra (`default-deny outbound`) cho các nút ứng dụng, GPU và cơ sở dữ liệu nên không có tuyến mạng nào đưa hồ sơ bệnh nhân, câu hỏi bác sĩ hay vector nhúng ra ngoài Internet (`TC03`). Khi cần cập nhật trọng số mô hình mã nguồn mở, quản trị viên CNTT thực hiện ngoại tuyến từ kho nội bộ đã kiểm duyệt. Trong mạng nội bộ, kết nối giữa các nút đều bọc TLS và dữ liệu trên đĩa ở `PostgreSQL` được mã hóa AES-256.

## 5. Ước lượng năng lực và phân tích đánh đổi Latency và Throughput

Bảng tính năng lực dùng công thức Excel động được lưu tại [lab5/IMRS_Capacity_Estimation.xlsx](IMRS_Capacity_Estimation.xlsx).

### 5.1. Giả định đầu vào và kết quả tính toán

Với tải giờ cao điểm 100 bác sĩ, mỗi bác sĩ gửi trung bình 1 câu hỏi mỗi 30 giây, thời gian chờ gom lô tối đa `MAX_WAIT_TIME = 50 ms` (`0,05 s`) và thời gian phụ trợ RAG ước lượng `0,15 s` (gồm Embedding, Qdrant pre-filter và PIIRedactor), tốc độ tải đến là:

$$\lambda = \frac{100}{30} \approx 3,3333\text{ req/s}$$

| Cấu hình kích thước lô ($B$) | Thời gian GPU xử lý 1 lô ($T_{\text{gpu}}$, s) | Tải đến $\lambda$ (req/s) | Thông lượng tối đa $\mu = B / T_{\text{gpu}}$ (req/s) | Hệ số sử dụng GPU $\rho = \lambda / \mu$ | Độ trễ cơ sở ước lượng $T_{\text{gpu}} + \text{MAX\_WAIT} + T_{\text{rag}}$ (s) | Đánh giá đáp ứng tải |
| --- | --- | --- | --- | --- | --- | --- |
| Lô 1 (`B = 1`) | 0,40 | 3,3333 | 2,5000 | **1,3333 (133,3%)** | Không ổn định (hàng đợi tăng vô hạn) | **KHÔNG ĐẠT** ($\rho > 1$, quá tải) |
| Lô 4 (`B = 4`) | 0,60 | 3,3333 | 6,6667 | **0,5000 (50,0%)** | ~0,80 s (còn biên an toàn dưới 1,5 s) | **PHÙ HỢP NHẤT** (cân bằng tải và TTFT) |
| Lô 8 (`B = 8`) | 0,90 | 3,3333 | 8,8889 | **0,3750 (37,5%)** | ~1,10 s (gần trần 1,5 s nếu tải dao động) | Đạt về thông lượng nhưng độ trễ lô cao hơn |

### 5.2. Kiểm chứng tính tay và lỗi phát hiện ở bản nháp AI

Tính tay lại hai cấu hình đầu để kiểm chứng bảng tính:

- Với dòng **Lô 1** ($B = 1$, $T_{\text{gpu}} = 0,4\text{ s}$): tải đến $\lambda = 100 / 30 \approx 3,3333\text{ req/s}$; thông lượng tối đa $\mu_1 = 1 / 0,4 = 2,50\text{ req/s}$; hệ số sử dụng GPU $\rho_1 = 3,3333 / 2,50 \approx 1,3333$. Do $\rho_1 > 1$, mỗi giây có trung bình khoảng 0,83 yêu cầu dồn thêm vào hàng đợi; sau 1 phút hàng đợi tích thêm gần 50 yêu cầu (~20 giây chờ), vượt xa ngưỡng 1,5 giây.
- Với dòng **Lô 4** ($B = 4$, $T_{\text{gpu}} = 0,6\text{ s}$): thông lượng tối đa $\mu_4 = 4 / 0,6 \approx 6,6667\text{ req/s}$; hệ số sử dụng GPU $\rho_4 = 3,3333 / 6,6667 = 0,50$ (50%). Độ trễ cơ sở là $0,60 + 0,05 + 0,15 = 0,80\text{ s}$, còn dư khoảng 0,70 s biên an toàn dưới trần 1,5 s cho dao động hàng đợi và thời gian xuất token đầu tiên.

Trong quá trình kiểm tra bảng tính AI gợi ý ban đầu, có hai lỗi đã được sửa: AI cộng trực tiếp con số `50` (ms) vào `0,6` (giây) mà quên chia 1000 ra kết quả `50,6 giây`; và AI vội kết luận `B = 8` tốt nhất chỉ vì hệ số sử dụng 37,5% thấp nhất mà bỏ qua việc với tải 3,33 req/s trong cửa sổ 50 ms hiếm khi gom đủ 8 yêu cầu, còn nếu chờ đủ 8 thì riêng bước xử lý lô đã mất 0,90 s.

### 5.3. Phân tích Sensitivity Point và Trade-off Point cho `MAX_WAIT_TIME`

Tham số `MAX_WAIT_TIME` quy định thời gian `BatchScheduler` giữ yêu cầu đầu lô để gom thêm yêu cầu đến sau trước khi gửi xuống GPU.

Nếu tăng `MAX_WAIT_TIME` lên **500 ms (0,50 s)**, với tốc độ đến 3,33 req/s sẽ có thêm trung bình $3,33 \times 0,5 \approx 1,67$ yêu cầu mới trong mỗi cửa sổ chờ (kích thước lô trung bình lớn hơn, giảm số lượt gọi GPU và tăng thông lượng hữu hiệu). Tuy nhiên, các yêu cầu đầu lô bị cộng thêm gần 0,50 s chờ rỗng; ghép với 0,60 s tính toán (`B = 4`) và 0,15 s xử lý RAG sẽ kéo độ trễ cơ sở lên 1,25-1,40 s, quá sát trần 1,5 s của `QA01`.

Ngược lại, nếu giảm `MAX_WAIT_TIME` xuống **1 ms (0,001 s)**, trong khoảng 1 ms số yêu cầu mới đến trung bình chỉ là $3,33 \times 0,001 = 0,0033$. Khi hàng đợi vừa rỗng, gần như 99,7% lượt gom lô sẽ kết thúc với chỉ 1 yêu cầu duy nhất, khiến hệ thống dễ bị thoái hóa về trạng thái giống **Lô 1** ($\mu = 2,5\text{ req/s} < 3,33\text{ req/s}$), làm hàng đợi dễ ùn ứ khi có đợt tải tăng.

Do đó, `MAX_WAIT_TIME` là một **Sensitivity Point** rõ rệt với thuộc tính Performance, đồng thời là **Trade-off Point** giữa **độ trễ (Latency/TTFT)** ở một phía với **thông lượng (Throughput)** và **chi phí phần cứng (`BC01`)** ở phía còn lại. Muốn vừa chờ gom lô dưới 1 ms vừa chịu được tải 100 bác sĩ thì bệnh viện buộc phải mua thêm GPU thứ hai, làm ảnh hưởng ngân sách 15.000 USD. Chọn `BATCH_SIZE = 4` với `MAX_WAIT_TIME = 50 ms` đạt mức cân bằng thực tế nhất trên 1 GPU RTX 4090.

### 5.4. Kiểm chứng bằng mô phỏng Python `asyncio`

Để đối chiếu bảng tính tĩnh với dòng yêu cầu ngẫu nhiên (Poisson arrival $\lambda = 3,33\text{ req/s}$, 300 yêu cầu tương đương ~90 giây giờ cao điểm), tôi chạy script [scripts/batching_sim.py](../scripts/batching_sim.py) dùng thư viện chuẩn `asyncio`:

```text
=== MO PHONG DYNAMIC BATCHING BANG PYTHON ASYNCIO (IMRS - LAB 5) ===
Tai den Poisson: 100 bac si / 30s = 3.33 req/s | 300 yeu cau (~90s cao diem)

Kich ban                     | Avg Lat (s) | p95 Lat (s) | Avg Batch | Throughput
----------------------------------------------------------------------------------
Lo 1 (khong gom lo)          |       15.23 |       23.81 |      1.00 |     2.49/s
Lo 4, MAX_WAIT=1ms           |        1.31 |        2.25 |      2.50 |     3.15/s
Lo 4, MAX_WAIT=50ms (Chon)   |        1.31 |        2.20 |      2.65 |     3.16/s
Lo 4, MAX_WAIT=500ms         |        1.46 |        2.29 |      3.26 |     3.15/s
Lo 8, MAX_WAIT=50ms          |        1.48 |        2.23 |      3.00 |     3.14/s
Lo 8, MAX_WAIT=500ms         |        1.85 |        2.79 |      4.17 |     3.15/s
```

Số liệu mô phỏng khớp với kết quả tính tay cho **Lô 1**: thông lượng chạm trần ở `2,49 req/s` và độ trễ trung bình vọt lên `15,23 s` (p95 tới `23,81 s`). Cấu hình **Lô 4, `MAX_WAIT = 50 ms`** cho cả độ trễ trung bình (`1,31 s`) và p95 (`2,20 s`) thấp nhất trong 6 kịch bản. Với **Lô 8, `MAX_WAIT = 500 ms`**, độ trễ trung bình tăng lên `1,85 s`, vượt ngưỡng 1,5 s. Lưu ý rằng con số trong mô phỏng đo tới thời điểm xử lý xong toàn bộ lô; khi bật SSE streaming ở thực tế, TTFT (token đầu tiên) sẽ còn nhỏ hơn nữa.

## 6. Quyết định kiến trúc (ADR)

Chi tiết quyết định chọn cấu hình Dynamic Batching dựa trên số liệu bảng tính và mô phỏng được ghi trong [ADR-0003: Cấu hình Dynamic Batching cho LLM Serving Gateway](../adr/0003-cau-hinh-dynamic-batching.md).
