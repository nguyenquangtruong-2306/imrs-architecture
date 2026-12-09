# Lab 3: Runtime and Dynamic Behavior Modeling - Component & Connector (C&C) Views

- Sinh viên thực hiện: Nguyễn Quang Trường (MSSV: 29212730635)
- Môn học: CMU-SE 403 - Kiến trúc và Thiết kế Phần mềm (Tích hợp AI/ML)
- Hệ thống: Intelligent Medical Record System (IMRS)

## 1. Bối cảnh xử lý runtime

Trong thực tế khám bệnh, bác sĩ thường ghi âm lời dặn hoặc nhận định lâm sàng để hệ thống tự chuyển giọng nói thành văn bản (Speech-to-Text bằng Whisper) rồi lưu vào hồ sơ bệnh án. Một tệp ghi âm dài vài phút thường cần từ vài giây đến hơn chục giây để giải mã trên máy chủ nội bộ. Nếu xử lý đồng bộ ngay trên kết nối HTTP tải tệp, trình duyệt của bác sĩ sẽ bị đứng chờ và luồng xử lý trên máy chủ web dễ bị chiếm giữ kéo dài khi có nhiều người tải lên cùng lúc.

Bài Lab 3 mô hình hóa trạng thái chạy thực tế (runtime) bằng hai góc nhìn: sơ đồ Component & Connector (C&C View) thể hiện rõ các tiến trình chạy độc lập, cổng giao tiếp (Ports) và giao thức đầu nối (Connectors); và sơ đồ tuần tự (Sequence Diagram) mô tả luồng tải tệp và giải mã bất đồng bộ qua hàng đợi `RabbitMQ`.

## 2. Sơ đồ cấu phần và đầu nối (C&C View)

### 2.1. Sơ đồ C&C View trạng thái runtime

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

### 2.3. Mô tả các Ports và Connectors

| Cấu phần (Component) | Cổng (Port) | Đầu nối & Giao thức (Connector) | Vai trò ở thời điểm chạy |
| --- | --- | --- | --- |
| `WebClient` -> `APIGateway` | `P1` -> `P2` | HTTP/REST over TLS 1.3 | Tiếp nhận tệp âm thanh `.wav`/`.mp3`, kiểm tra JWT và kích thước tệp, rồi trả ngay mã `202 Accepted` kèm `job_id`. |
| `APIGateway` -> `MessageQueue` | `P3` -> `P5` | AMQP 0-9-1 (Publisher Confirms) | Đẩy sự kiện `audio_uploaded` (gồm `job_id`, `patient_id`, đường dẫn tệp nội bộ) vào exchange bền vững để tránh mất việc khi broker khởi động lại. |
| `MessageQueue` -> `TranscriptionWorker` | `P6` -> `P7` | AMQP 0-9-1 (`prefetch=1`, Manual ACK) | Giao từng tác vụ cho worker rảnh; worker chỉ gửi `ACK` sau khi lưu vào DB xong để không rơi bản ghi âm nếu tiến trình lỗi giữa chừng. |
| `TranscriptionWorker` -> `Database` | `P8` -> `P9` | TCP 5432 / PostgreSQL Wire (SQL) | Ghi nội dung văn bản đã chuyển đổi vào `MedicalRecord` và cập nhật trạng thái công việc thành `COMPLETED`. |
| `APIGateway` -> `Database` | `P4` -> `P9` | TCP 5432 / PostgreSQL Wire (SQL) | Cho phép giao diện kiểm tra tiến độ (`PENDING`, `PROCESSING`, `COMPLETED`) tách biệt với luồng tải tệp. |

## 3. Sơ đồ tuần tự xử lý bất đồng bộ (Sequence Diagram)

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
| Đường mũi tên nét liền (`->`) | Lời gọi đồng bộ hoặc thông điệp gửi đi từ thành phần khởi phát. |
| Đường mũi tên nét đứt (`-->`) | Thông điệp phản hồi (return message) hoặc tín hiệu xác nhận (`202 Accepted`, `ACK`/`NACK`). |
| Thanh chữ nhật dọc (`activate`/`deactivate`) | Khoảng thời gian thành phần đang giữ luồng thực thi cho yêu cầu tương ứng. |
| Khối `alt ... else ... end` | Rẽ nhánh giữa trường hợp giải mã thành công và trường hợp lỗi (chuyển sang Dead-Letter Queue). |

## 4. Phân tích độ trễ runtime (Performance Analysis)

### 4.1. Hạn chế của cơ chế đồng bộ (Synchronous REST)

Nếu bác sĩ tải tệp ghi âm qua một API đồng bộ `POST /audio/transcribe` và máy chủ chờ Whisper giải mã xong mới trả `200 OK`, toàn bộ công việc nằm gọn trong cùng một kết nối HTTP. Trên máy chủ nội bộ chỉ có 1 GPU RTX 4090 dùng chung cho nhiều tác vụ AI (`TC02`), thời gian giải mã một đoạn ghi âm dài 2-3 phút có thể mất từ 4 đến 15 giây tùy độ dài và tải hiện tại.

Điểm nghẽn dễ thấy nhất của cách làm này là tình trạng **Blocked Threads** (luồng bị giữ chặt chờ tác vụ nặng). Mỗi lần tải tệp sẽ chiếm một worker thread và một kết nối mạng ở `APIGateway` trong suốt thời gian chạy STT. Khi bệnh viện vào giờ cao điểm với 100 kết nối đồng thời (`QA01`), chỉ cần vài chục bác sĩ cùng tải tệp âm thanh thì thread pool của máy chủ web sẽ sớm cạn kiệt. Lúc đó, ngay cả các thao tác nhẹ như mở hồ sơ bệnh nhân (`UC06`) hay tra cứu phác đồ (`UC03`) cũng bị xếp hàng chờ mở kết nối, đẩy độ trễ vượt xa ngưỡng 1,5 giây và dễ phát sinh lỗi `504 Gateway Timeout`.

### 4.2. Cải thiện độ trễ bằng hàng đợi bất đồng bộ (Asynchronous Queue)

Khi đặt `MessageQueue` (`RabbitMQ`) ở giữa `APIGateway` và `TranscriptionWorker`, hệ thống tách riêng **thời gian phản hồi giao diện (Response Time)** mà bác sĩ chờ trực tiếp khỏi **tổng thời gian xử lý nền (End-to-End Processing Time)**.

Trước hết, thời gian phản hồi cho bác sĩ giảm mạnh. Thay vì chờ 5-15 giây để Whisper chạy xong, `APIGateway` chỉ cần lưu tệp vào ổ lưu trữ nội bộ, ghi một dòng `PENDING` vào `PostgreSQL` và gửi một thông điệp AMQP vào `RabbitMQ`. Cả ba thao tác này thường xong trong khoảng 100-250 ms. Bác sĩ nhận ngay phản hồi `202 Accepted` để tiếp tục khám cho bệnh nhân khác mà không bị treo màn hình.

Tiếp theo, luồng HTTP ở `APIGateway` được giải phóng ngay khi nhận `Broker Confirm` từ `RabbitMQ`. Nhờ tránh được hiện tượng `Blocked Threads`, mức độ xử lý đồng thời (**Concurrency**) của máy chủ tăng lên đáng kể trên cùng phần cứng sẵn có, phù hợp với giới hạn ngân sách 15.000 USD (`BC01`).

Ngoài ra, hàng đợi giúp điều tiết tải khi lượng tệp gửi lên tăng đột biến đầu ca khám sáng. Các tác vụ nằm chờ theo thứ tự trong `RabbitMQ` và được `TranscriptionWorker` rút ra từng việc một (`prefetch=1`), tránh tình trạng dồn nhiều tệp STT cùng lúc gây tràn bộ nhớ. Độ trễ chờ trong hàng đợi (**Queue latency**) có thể tăng nhẹ vào lúc cao điểm, nhưng nó chỉ làm văn bản xuất hiện chậm hơn vài giây trong hồ sơ chứ không làm nghẽn luồng tra cứu phác đồ trực tuyến (`QA01`). Nếu worker gặp sự cố và khởi động lại giữa chừng, cơ chế `Manual ACK` đảm bảo thông điệp không bị mất mà sẽ được cấp phát lại hoặc đẩy sang Dead-Letter Queue để kiểm tra.

### 4.3. So sánh cơ chế đồng bộ và bất đồng bộ

| Tiêu chí vận hành | Cơ chế đồng bộ (Synchronous REST) | Cơ chế bất đồng bộ (RabbitMQ + Worker) |
| --- | --- | --- |
| Độ trễ phản hồi người dùng (Response time) | 4.000 - 15.000 ms (bằng toàn bộ thời gian chạy STT và chờ tài nguyên). | Khoảng 100 - 250 ms (lưu tệp, ghi DB, publish AMQP và trả `202 Accepted`). |
| Tình trạng Blocked Threads ở API Gateway | Rất cao; mỗi yêu cầu giữ chặt 1 kết nối HTTP trong nhiều giây. | Rất thấp; luồng HTTP giải phóng ngay sau khi đẩy sự kiện vào hàng đợi. |
| Khả năng chịu tải đột biến (Concurrency) | Dễ bão hòa thread pool, phát sinh `504 Gateway Timeout` khi cao điểm. | Hàng đợi hấp thụ xung tải; worker giải quyết đều theo năng lực phần cứng. |
| Độ trễ hàng đợi (Queue latency) | Không có hàng đợi tường minh, nhưng phát sinh chờ ẩn ở hàng đợi socket OS. | Có queue latency đo đếm được, dễ đặt ngưỡng giám sát và cảnh báo sớm. |
| Phục hồi khi Worker gặp lỗi | Mất yêu cầu hiện tại, bác sĩ phải tải tệp lại từ đầu. | Broker giữ thông điệp (persistent + Manual ACK), tự thử lại hoặc đưa vào DLQ. |

Như vậy, chuyển quy trình Speech-to-Text sang hàng đợi bất đồng bộ không làm mô hình Whisper chạy nhanh hơn về mặt tính toán, nhưng biến tác vụ nặng thành xử lý nền không chặn người dùng. Nhờ tách rời khâu tiếp nhận khỏi khâu suy luận, hệ thống vừa giữ phản hồi mượt cho bác sĩ vừa bảo vệ tài nguyên máy chủ cho các truy vấn hỏi đáp AI cần độ trễ thấp.
