# Lab 3: Runtime and Dynamic Behavior Modeling — Component & Connector (C&C) Views

- **Sinh viên thực hiện:** Nguyễn Quang Trường — MSSV: 29212730635
- **Môn học:** CMU-SE 403 — Kiến trúc và Thiết kế Phần mềm (Tích hợp AI/ML)
- **Hệ thống mục tiêu:** Intelligent Medical Record System (IMRS)

## 1. Mục tiêu và bối cảnh xử lý runtime

Trong quá trình khám bệnh, bác sĩ thường ghi âm lời dặn hoặc nhận định lâm sàng để hệ thống tự động chuyển giọng nói thành văn bản (Speech-to-Text bằng Whisper) và lưu vào hồ sơ bệnh án. Một tệp âm thanh kéo dài vài phút cần từ vài giây đến hơn một chục giây để giải mã trên máy chủ nội bộ. Nếu xử lý đồng bộ trực tiếp trong luồng HTTP, kết nối của bác sĩ sẽ bị treo chờ, làm nghẽn luồng xử lý của máy chủ web khi có nhiều người dùng cùng lúc.

Lab 3 mô hình hóa góc nhìn động ở trạng thái runtime bằng hai sơ đồ: Component & Connector (C&C) View cho thấy các tiến trình chạy thực tế, cổng giao tiếp (Ports) và giao thức đầu nối (Connectors); Sequence Diagram mô tả chi tiết luồng xử lý bất đồng bộ qua hàng đợi `RabbitMQ`.

## 2. Nhiệm vụ 1: Sơ đồ cấu phần và đầu nối (C&C View)

### 2.1. Sơ đồ C&C View (Runtime Architecture)

![IMRS Runtime Component and Connector View](../assets/lab3/lab3_cc_view.png)

### 2.2. Mã nguồn PlantUML (C&C View)

```plantuml
@startuml
title IMRS Audio Transcription - Component & Connector (C&C) View
top to bottom direction
skinparam componentStyle uml2
skinparam shadowing false
skinparam dpi 150
skinparam packageStyle rectangle
skinparam nodesep 50
skinparam ranksep 50

package "Hospital Intranet (On-Premise Runtime)" {

  component "WebClient\n<<Browser SPA>>" as Web {
    portout "P1: HTTPS" as P_WebOut
  }

  component "APIGateway\n<<Reverse Proxy / Nginx>>" as GW {
    portin "P2: TLS 443" as P_GWIn
    portout "P3: AMQP Out" as P_GWPub
    portout "P4: SQL Read" as P_GWDB
  }

  queue "MessageQueue\n<<RabbitMQ Broker>>" as MQ {
    portin "P5: Exchange" as P_MQIn
    portout "P6: stt.jobs" as P_MQOut
  }

  component "TranscriptionWorker\n<<Python Service / Whisper STT>>" as Worker {
    portin "P7: AMQP In" as P_WIn
    portout "P8: SQL Write" as P_WDB
  }

  database "Database\n<<PostgreSQL>>" as DB {
    portin "P9: TCP 5432" as P_DBIn
  }
}

P_WebOut -down-> P_GWIn : HTTP/REST over TLS\n(POST /audio/upload, GET /jobs/{id})
P_GWPub -down-> P_MQIn : AMQP 0-9-1\n(Publish audio_uploaded, persistent)
P_MQOut -down-> P_WIn : AMQP 0-9-1\n(Consume prefetch=1, Manual ACK)
P_WDB -down-> P_DBIn : PostgreSQL Wire / SQL\n(INSERT transcription, UPDATE status)
P_GWDB .down.> P_DBIn : PostgreSQL Wire / SQL\n(SELECT job_status)

legend bottom
  |= Ký hiệu |= Loại thành phần / đầu nối |= Ý nghĩa runtime |
  | Component + Port | Cấu phần và Cổng (Port) | Tiến trình chạy độc lập (Browser, Reverse Proxy, Python Worker) và điểm gắn giao thức. |
  | Queue | Message Broker (RabbitMQ) | Bộ đệm trung gian tách rời tốc độ nhận tệp và tốc độ giải mã STT. |
  | Database | Kho dữ liệu (PostgreSQL) | Lưu trạng thái job và nội dung văn bản đã giải mã trong mạng nội bộ. |
  | Mũi tên nét liền (`-->`) | Đầu nối luồng chính | Kênh truyền dữ liệu/sự kiện có giao thức tường minh (HTTP/REST, AMQP, SQL). |
  | Mũi tên nét đứt (`..>`) | Đầu nối đọc trạng thái | Kênh truy vấn tiến độ công việc của API Gateway mà không chặn luồng upload. |
endlegend
@enduml
```

### 2.3. Giải thích Ports và Connectors

| Cấu phần (Component) | Cổng (Port) | Đầu nối & Giao thức (Connector) | Vai trò ở thời điểm chạy |
| --- | --- | --- | --- |
| `WebClient` -> `APIGateway` | `P1` -> `P2` | HTTP/REST over TLS 1.3 | Tiếp nhận tệp âm thanh `.wav`/`.mp3`, xác thực JWT, kiểm tra kích thước và trả ngay mã `202 Accepted` kèm `job_id`. |
| `APIGateway` -> `MessageQueue` | `P3` -> `P5` | AMQP 0-9-1 (Publisher Confirms) | Đẩy thông điệp `audio_uploaded` (chứa `job_id`, `patient_id`, đường dẫn tệp nội bộ) vào exchange bền vững để tránh mất việc nếu broker khởi động lại. |
| `MessageQueue` -> `TranscriptionWorker` | `P6` -> `P7` | AMQP 0-9-1 (`prefetch=1`, Manual ACK) | Giao từng tác vụ cho worker rảnh; chỉ gửi `ACK` sau khi lưu DB thành công để không làm rơi bản ghi âm khi worker lỗi giữa chừng. |
| `TranscriptionWorker` -> `Database` | `P8` -> `P9` | TCP 5432 / PostgreSQL Wire (SQL) | Ghi nội dung văn bản đã giải mã vào `MedicalRecord` và cập nhật trạng thái công việc thành `COMPLETED`. |
| `APIGateway` -> `Database` | `P4` -> `P9` | TCP 5432 / PostgreSQL Wire (SQL) | Cho phép bác sĩ kiểm tra trạng thái xử lý (`PENDING`, `PROCESSING`, `COMPLETED`) mà không chặn luồng tải tệp. |

## 3. Nhiệm vụ 2: Sơ đồ tuần tự xử lý bất đồng bộ (Sequence Diagram)

### 3.1. Sơ đồ tuần tự hoàn chỉnh

![IMRS Asynchronous Audio Transcription Sequence Diagram](../assets/lab3/lab3_sequence.png)

### 3.2. Mã nguồn PlantUML (Sequence Diagram)

```plantuml
@startuml
title Luồng tải tệp âm thanh và giải mã bất đồng bộ (IMRS)
autonumber
skinparam shadowing false
skinparam responseMessageBelowArrow true

actor "Doctor" as Doc
boundary "WebClient\n(Browser)" as Web
boundary "API Gateway" as Gateway
queue "Audio Queue\n(RabbitMQ)" as MQ
control "STT Worker\n(Whisper)" as Worker
database "Database\n(PostgreSQL)" as DB

Doc -> Web : Chọn tệp ghi âm lời dặn (file.wav)
activate Web

Web -> Gateway : POST /audio/upload (file.wav, JWT)
activate Gateway

Gateway -> DB : INSERT audio_job (status = PENDING)
activate DB
DB --> Gateway : job_id
deactivate DB

Gateway -> MQ : Publish "audio_uploaded" (job_id, file_uri)
activate MQ
MQ --> Gateway : Broker Confirm (ACK)
deactivate MQ

Gateway --> Web : 202 Accepted (job_id, status = PROCESSING)
deactivate Gateway

Web --> Doc : Thông báo đã nhận tệp, có thể tiếp tục khám
deactivate Web

note over MQ, Worker : Giai đoạn xử lý bất đồng bộ chạy ngầm (không chặn trình duyệt bác sĩ)

MQ -> Worker : Dequeue audio task (job_id, file_uri)
activate Worker

Worker -> DB : UPDATE audio_job SET status = PROCESSING
activate DB
DB --> Worker : Updated
deactivate DB

Worker -> Worker : Execute Whisper STT inference\n(chuyển giọng nói thành văn bản)

alt Giải mã thành công
  Worker -> DB : Save transcription text & status = COMPLETED
  activate DB
  DB --> Worker : Success
  deactivate DB
  Worker --> MQ : Basic.ACK (xóa thông điệp khỏi hàng đợi)
else Lỗi giải mã hoặc quá thời gian xử lý
  Worker -> DB : UPDATE audio_job SET status = FAILED
  activate DB
  DB --> Worker : Logged
  deactivate DB
  Worker --> MQ : Basic.NACK (chuyển sang Dead-Letter Queue)
end

deactivate Worker
@enduml
```

### 3.3. Chú giải sơ đồ tuần tự (Legend)

| Ký hiệu | Ý nghĩa |
| --- | --- |
| Đường mũi tên nét liền (`->`) | Lời gọi đồng bộ hoặc sự kiện gửi đi từ thành phần khởi phát. |
| Đường mũi tên nét đứt (`-->`) | Thông điệp phản hồi (return message) hoặc tín hiệu xác nhận (`202 Accepted`, `ACK`/`NACK`). |
| Thanh hình chữ nhật dọc (`activate`/`deactivate`) | Khoảng thời gian thành phần đang giữ luồng thực thi cho yêu cầu tương ứng. |
| Khối `alt ... else ... end` | Nhánh rẽ xử lý kịch bản thành công và kịch bản lỗi (đẩy về Dead-Letter Queue để không mất dấu sự cố). |

## 4. Bản phân tích độ trễ runtime (Performance Analysis)

### 4.1. Vấn đề của cơ chế đồng bộ (Synchronous REST)

Nếu bác sĩ tải tệp âm thanh lời dặn qua một API đồng bộ `POST /audio/transcribe` và máy chủ chờ chạy xong mô hình Whisper STT rồi mới trả kết quả `200 OK`, toàn bộ chuỗi xử lý nằm trên cùng một kết nối HTTP. Với mô hình Whisper chạy trên phần cứng nội bộ dùng chung (1 GPU RTX 4090 phục vụ đồng thời nhiều tác vụ AI khác, theo `TC02`), thời gian giải mã một đoạn ghi âm dài 2–3 phút có thể mất từ 4 đến 15 giây tùy độ dài và tải hiện thời.

Điểm nghẽn nghiêm trọng nhất của cách làm đồng bộ là hiện tượng **Blocked Threads** (luồng bị giữ chặt để chờ I/O hoặc tác vụ tính toán nặng). Mỗi yêu cầu tải tệp chiếm trọn một worker thread hoặc một kết nối mạng ở `APIGateway` và tầng ứng dụng trong suốt thời gian suy luận. Trong giờ cao điểm có 100 kết nối đồng thời (`QA01`), chỉ cần 20–30 bác sĩ cùng gửi tệp âm thanh, nhóm luồng xử lý của máy chủ web sẽ nhanh chóng cạn kiệt. Lúc đó, ngay cả các thao tác nhẹ như mở hồ sơ bệnh nhân (`UC06`) hay tra cứu phác đồ (`UC03`) cũng bị xếp hàng chờ mở kết nối, kéo độ trễ toàn hệ thống vượt xa ngưỡng 1,5 giây và dễ phát sinh lỗi `504 Gateway Timeout`.

### 4.2. Cơ chế cải thiện độ trễ bằng hàng đợi bất đồng bộ (Asynchronous Queue)

Khi chèn `MessageQueue` (`RabbitMQ`) vào giữa `APIGateway` và `TranscriptionWorker`, hệ thống tách rõ hai thời gian khác nhau: **thời gian phản hồi giao diện (Response Time)** mà bác sĩ cảm nhận trực tiếp và **tổng thời gian hoàn tất tác vụ (End-to-End Processing Time)**.

1. **Rút ngắn mạnh Response Time cho bác sĩ:** Thay vì chờ 5–15 giây để Whisper chạy xong, `APIGateway` chỉ làm ba việc rất nhẹ: lưu tệp vào vùng lưu trữ nội bộ, ghi bản ghi `PENDING` vào `PostgreSQL` và phát một sự kiện AMQP vào `RabbitMQ`. Tổng thời gian của ba bước này thường dưới 100–200 ms. Bác sĩ nhận ngay mã `202 Accepted` và có thể chuyển sang ghi chú hoặc khám bệnh nhân tiếp theo mà trình duyệt không bị đứng.
2. **Giải phóng luồng xử lý và tăng Concurrency:** Luồng HTTP ở `APIGateway` kết thúc gần như tức thì sau khi nhận `Broker Confirm` từ `RabbitMQ`. Nhờ không bị `Blocked Threads`, số kết nối đồng thời (`Concurrency`) mà cổng API chịu tải tăng lên nhiều lần mà không cần mở rộng phần cứng, giúp giữ ổn định ngân sách 15.000 USD (`BC01`).
3. **Điều tiết tải bằng Queue Latency và Backpressure:** Khi lượng tệp âm thanh tăng đột biến đầu ca khám sáng, `RabbitMQ` đóng vai trò bộ đệm hấp thụ xung tải (load leveling). Các tác vụ nằm chờ trong hàng đợi theo nguyên tắc FIFO và được `TranscriptionWorker` lấy ra với `prefetch=1`, bảo đảm GPU/CPU không bị quá tải bộ nhớ (OOM). Thời gian chờ trong hàng đợi (**Queue latency**) có thể tăng nhẹ khi cao điểm, nhưng chỉ ảnh hưởng đến thời điểm văn bản xuất hiện trong hồ sơ chứ không làm sập máy chủ hay kéo chậm luồng tra cứu phác đồ trực tuyến (`QA01`).
4. **Nâng cao khả năng chịu lỗi (Availability):** Nếu `TranscriptionWorker` khởi động lại đột ngột trong lúc giải mã, cơ chế `Manual ACK` khiến `RabbitMQ` tự đưa tác vụ trở lại hàng đợi (hoặc sang `Dead-Letter Queue` sau số lần thử nhất định). Tệp ghi âm của bác sĩ không bị mất và ứng dụng web chính vẫn hoạt động bình thường.

### 4.3. So sánh định tính và định lượng minh họa

| Tiêu chí vận hành | Cơ chế đồng bộ (Synchronous REST) | Cơ chế bất đồng bộ (RabbitMQ + Worker) |
| --- | --- | --- |
| Độ trễ phản hồi người dùng (Response time) | 4.000 – 15.000 ms (bằng toàn bộ thời gian chạy STT + chờ GPU). | Khoảng 100 – 250 ms (lưu tệp + ghi DB + publish AMQP, trả `202 Accepted`). |
| Tình trạng Blocked Threads ở API Gateway | Rất cao; mỗi yêu cầu khóa chặt 1 kết nối HTTP trong nhiều giây. | Rất thấp; luồng HTTP giải phóng ngay sau khi đẩy xong sự kiện. |
| Khả năng chịu tải đột biến (Concurrency) | Dễ bão hòa thread pool, phát sinh `504 Gateway Timeout` khi cao điểm. | Hàng đợi hấp thụ xung tải; worker xử lý đều đặn theo năng lực phần cứng. |
| Độ trễ bổ sung (Queue latency) | Không có hàng đợi tường minh, nhưng phát sinh chờ ẩn ở hàng đợi socket OS. | Có queue latency đo lường được; cho phép giám sát độ dài hàng đợi và cảnh báo sớm. |
| Khả năng phục hồi khi Worker lỗi | Mất yêu cầu hiện tại, bác sĩ phải tải tệp lại từ đầu. | Broker giữ thông điệp (persistent + Manual ACK), tự thử lại hoặc đưa vào DLQ. |

Tóm lại, chuyển quy trình Speech-to-Text sang hàng đợi bất đồng bộ không làm thuật toán Whisper chạy nhanh hơn về mặt toán học, nhưng biến một tác vụ nặng thành tác vụ nền không chặn người dùng. Nhờ tách rời tầng tiếp nhận và tầng tính toán, IMRS vừa cải thiện rõ rệt trải nghiệm phản hồi cho bác sĩ, vừa bảo vệ tài nguyên máy chủ nội bộ cho các truy vấn hỏi đáp AI cần độ trễ thấp.
