# Lab 2: Static Structural Modeling - Designing Modular & Layered Architectures with PlantUML

- Sinh viên thực hiện: Nguyễn Quang Trường (MSSV: 29212730635)
- Môn học: CMU-SE 403 - Kiến trúc và Thiết kế Phần mềm (Tích hợp AI/ML)

## 1. Tổng quan thiết kế cấu trúc tĩnh

Ở Lab 2, cấu trúc tĩnh của IMRS được tổ chức lại xung quanh góc nhìn C4 Container, tách rõ phía trình duyệt (`IMRS Web Client`) với phía máy chủ ứng dụng (`IMRS Application Server`), ánh xạ luồng web theo mẫu MVC và giữ mô hình dữ liệu quan hệ gồm `Patient`, `MedicalRecord` và `AILog`. Góc nhìn phân lớp gồm năm lớp trách nhiệm: Client View, Controller Layer, Domain Service Layer, Persistence Adapter Layer và Data Store Layer, giữ nguyên tắc phụ thuộc một chiều từ trên xuống dưới.

## 2. Sơ đồ Container (C4 Container Model)

![IMRS C4 Container Model](../assets/lab2/image1.png)

Bác sĩ (`Clinician`) nằm ngoài ranh giới hệ thống và sử dụng trình duyệt để thao tác. Máy chủ ứng dụng chứa bộ điều phối giao diện, đầu vào giọng nói, các dịch vụ xử lý nghiệp vụ (`RecordParser`, `PIIRedactor`, `QueryOrchestrator`) cùng các bộ kết nối cơ sở dữ liệu. `PostgreSQL` dùng để lưu hồ sơ bệnh nhân và nhật ký AI, còn `Qdrant` xử lý tìm kiếm tương đồng vector.

```plantuml
@startuml
title IMRS C4 Container Model
left to right direction
skinparam componentStyle rectangle
actor "Clinician\n[Person]" as clinician
rectangle "IMRS System" as imrs {
  component "IMRS Web Client\n[Container: Browser]\nPresents screens and collects input\nMVC role: View" as web
  component "IMRS Application Server\n[Container: Application Server]\nWebUIController (Controller)\nSpeechInterface (input)\nRecordParser\nPIIRedactor\nQueryOrchestrator\nDatabase connectors" as server
  database "PostgreSQL\n[Container: Relational Database]\nPatient records and AI logs" as pg
  database "Qdrant\n[Container: Vector Database]\nSimilarity search" as qdrant
}
clinician --> web : Uses
web --> server : UI requests\nHTTPS
server --> pg : Reads and writes records and logs\nSQL
server --> qdrant : Similarity search\ngRPC
@enduml
```

## 3. Sơ đồ phân lớp trách nhiệm (Layered View)

![IMRS Five Responsibility Layers](../assets/lab2/image2.png)

Việc tách lớp giao diện phía client (`WebView`, `SpeechInterface`) khỏi `WebUIController` ở máy chủ giúp ranh giới truyền thông rõ ràng hơn so với cách gộp 4 lớp ban đầu. Toàn bộ đường phụ thuộc giữa các lớp đi một chiều từ trên xuống (`-down->`), không có phụ thuộc ngược từ tầng lưu trữ lên tầng nghiệp vụ hay giao diện.

```plantuml
@startuml
title IMRS Five Responsibility Layers
top to bottom direction
skinparam componentStyle rectangle
skinparam shadowing false
package "Client" {
  component "WebView" as View <<View>>
  component "SpeechInterface" as Speech <<Input>>
}
package "Server" {
  package "Controller Layer" {
    component "WebUIController" as Controller <<Controller>>
  }
  package "Domain Service Layer" {
    component "RecordParser" as Parser
    component "PIIRedactor" as PII
    component "QueryOrchestrator" as Query
  }
  package "Persistence Adapter Layer" {
    component "RelationalDBConnector" as RelDB
    component "VectorDBConnector" as VecDB
  }
  package "Data Store Layer" {
    database "PostgreSQL" as PG
    database "Qdrant" as QD
  }
}
View -down-> Controller : user request
Speech -down-> Controller
Controller -down-> Parser
Controller -down-> Query
Parser -right-> PII
Query -left-> PII
Parser -down-> RelDB
Query -down-> VecDB
RelDB -down-> PG : SQL
VecDB -down-> QD : gRPC
@enduml
```

## 4. Luồng MVC Client-Server và sơ đồ lớp RecordParser

### 4.1. Luồng MVC Client-Server

![IMRS MVC Client Server Flow](../assets/lab2/image3.png)

`WebView` chỉ thu thập dữ liệu nhập và hiển thị kết quả. `WebUIController` nhận yêu cầu HTTPS và chuyển hướng sang `RecordParser` hoặc `QueryOrchestrator`. Hai dịch vụ này đều gọi `PIIRedactor` để che giấu thông tin nhạy cảm trước khi xử lý tiếp, sau đó mới thao tác với `PostgreSQL` hoặc `Qdrant` qua tầng adapter. Trình duyệt không bao giờ gọi trực tiếp cơ sở dữ liệu.

```plantuml
@startuml
title IMRS MVC Client Server Flow
left to right direction
skinparam componentStyle rectangle
skinparam shadowing false
actor "Clinician" as User
package "Client" {
  component "WebView\nMVC View" as View
}
package "Server" {
  component "WebUIController\nMVC Controller" as Controller
  component "Model Services\nRecordParser\nPIIRedactor\nQueryOrchestrator" as Model
  component "RelationalDBConnector" as RelDB
  component "VectorDBConnector" as VecDB
  database "PostgreSQL" as PG
  database "Qdrant" as QD
}
User -right-> View : uses
View -right-> Controller : UI requests (HTTPS)
Controller -right-> Model : dispatch
Model -down-> RelDB : records / logs
Model -down-> VecDB : vector search
RelDB -down-> PG : SQL
VecDB -down-> QD : gRPC
@enduml
```

### 4.2. Sơ đồ lớp tĩnh của module RecordParser (Class Diagram)

Sơ đồ lớp dưới đây chi tiết hóa module xử lý bệnh án `RecordParser` với giao diện `ITextExtractor`, lớp thực thi `OcrPdfExtractor`, lớp dữ liệu `PatientRecord`, bộ lọc `PIIRedactor` và kết quả trích xuất `MedicalEntities`.

![Record Parser Class Model](../assets/lab2/record_parser_class.png)

```plantuml
@startuml
title Record Parser Class Model (IMRS)
skinparam classAttributeIconSize 0
skinparam shadowing false

interface ITextExtractor {
  + extractRawText(fileUri: String, mimeType: String): String
}

class OcrPdfExtractor {
  - ocrLanguage: String
  - dpiSetting: int
  + extractRawText(fileUri: String, mimeType: String): String
}

class PatientRecord {
  - recordId: UUID
  - patientId: UUID
  - fileUri: String
  - sourceType: String
  - rawText: String
  - uploadedAt: DateTime
  + getSanitizedText(redactor: PIIRedactor): String
  + validateFormat(): Boolean
}

class PIIRedactor {
  - regexPatterns: List<String>
  - nerModelName: String
  + redact(inputText: String): String
  + detectPiiTypes(inputText: String): List<String>
}

class RecordParser {
  - extractionEngine: String
  - confidenceThreshold: float
  - extractor: ITextExtractor
  + parseRecord(record: PatientRecord): MedicalEntities
  - normalizeTerminology(rawEntities: List<String>): List<String>
}

class MedicalEntities {
  - recordId: UUID
  - entitiesList: List<String>
  - confidenceScores: Map<String, float>
  - extractedAt: DateTime
  + filterByConfidence(minScore: float): List<String>
  + exportToJSON(): String
}

OcrPdfExtractor ..|> ITextExtractor : implements
RecordParser --> ITextExtractor : delegates
RecordParser .right.> PatientRecord : uses
RecordParser ..> PIIRedactor : sanitizes via
RecordParser -down-> MedicalEntities : creates
@enduml
```

## 5. Mô hình thực thể dữ liệu (Data Model)

![Patient, MedicalRecord and AILog Data Model](../assets/lab2/image4.png)

Một `Patient` có thể có từ 0 đến nhiều `MedicalRecord` (`1` đến `0..*`), mỗi bệnh án bắt buộc có khóa ngoại `patient_id`. Bảng `AILog` lưu dấu vết mọi truy vấn AI kèm thời gian phản hồi `ttft_ms` và cờ `is_degraded`; trường `record_id` có thể để `NULL` trong trường hợp bác sĩ hỏi phác đồ chung không gắn với một bệnh án cụ thể.

```plantuml
@startuml
title IMRS Data Model
left to right direction
hide circle
skinparam linetype ortho
skinparam shadowing false
entity "Patient" as patient {
  * patient_id : UUID <<PK>>
  --
  * full_name_enc : VARCHAR(255)
  * date_of_birth : DATE
  gender : VARCHAR(10)
  * created_at : TIMESTAMP
}
entity "MedicalRecord" as record {
  * record_id : UUID <<PK>>
  --
  * patient_id : UUID <<FK>>
  * source_type : VARCHAR(30)
  * file_uri : VARCHAR(500)
  extracted_entities : JSONB
  * uploaded_by : UUID
  * uploaded_at : TIMESTAMP
}
entity "AILog" as ailog {
  * log_id : UUID <<PK>>
  --
  record_id : UUID <<FK>>
  * user_id : UUID
  * user_role : VARCHAR(20)
  * query_text_redacted : TEXT
  * cited_doc_ids : TEXT[]
  * ttft_ms : INTEGER
  * is_degraded : BOOLEAN
  * created_at : TIMESTAMP
}
patient ||--o{ record : owns
record |o--o{ ailog : query context
note right of ailog : record_id may be NULL
@enduml
```

## 6. Bảng chú giải ký hiệu (Legend)

| Ký hiệu đường nối | Tên quan hệ | Ý nghĩa trong các sơ đồ Lab 2 |
| --- | --- | --- |
| `-->` / `-down->` | Association / Dependency có hướng | Thành phần nguồn gọi hoặc phụ thuộc một chiều vào thành phần đích theo đúng ranh giới phân lớp. |
| `..>` | Dependency (Phụ thuộc tạm thời) | Một lớp dùng lớp khác như tham số hoặc dịch vụ hỗ trợ trong phương thức (ví dụ `RecordParser` dùng `PatientRecord`). |
| `..\|>` | Realization (Hiện thực hóa giao diện) | Lớp cụ thể (`OcrPdfExtractor`) hiện thực các phương thức do giao diện (`ITextExtractor`) quy định. |
| `\|\|--o{` | One-to-Zero-or-Many | Một bản ghi bảng cha liên kết với 0 hoặc nhiều bản ghi bảng con (`Patient` -> `MedicalRecord`). |
| `\|o--o{` | Zero-or-One-to-Zero-or-Many | Khóa ngoại có thể `NULL`, bản ghi bảng con không bắt buộc trỏ tới bảng cha (`MedicalRecord` -> `AILog`). |

## 7. Giải trình tác động của kiến trúc tĩnh đến tính dễ bảo trì (Modifiability)

Cách tổ chức phân lớp một chiều giúp khoanh vùng rõ phạm vi ảnh hưởng mỗi khi có thay đổi về giao diện hoặc công nghệ. Nếu bệnh viện muốn sửa giao diện web hay thêm cách nhập liệu mới, phần chỉnh sửa chỉ gói gọn ở phía `Client` và `WebUIController`, không đụng tới logic bóc tách bệnh án trong `RecordParser` hay luồng điều phối truy vấn trong `QueryOrchestrator`. Nhờ mã nghiệp vụ không gắn trực tiếp vào câu lệnh SQL hay chi tiết giao thức gRPC, nhóm phát triển dễ tách riêng để viết kiểm thử đơn vị hơn.

Bên dưới tầng nghiệp vụ, hai lớp `RelationalDBConnector` và `VectorDBConnector` cùng giao diện `ITextExtractor` tạo ra lớp đệm với hạ tầng lưu trữ và bộ OCR. Trong quá trình vận hành, nếu bệnh viện muốn đổi công cụ nhận dạng chữ viết, thay thư viện trích xuất NER hoặc chuyển kho vector từ Qdrant sang công cụ khác, ta chỉ cần viết lại lớp triển khai ở tầng adapter mà vẫn giữ nguyên phần gọi từ `Domain Service Layer`. Điều này giúp giảm rủi ro phát sinh lỗi dây chuyền và dễ giữ đúng tiến độ 4 tháng của dự án.
