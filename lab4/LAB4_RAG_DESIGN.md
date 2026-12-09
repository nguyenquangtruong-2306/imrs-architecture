# Lab 4: Thiết kế phân hệ tra cứu tri thức RAG và ghi quyết định kiến trúc (ADR)

- Sinh viên thực hiện: Nguyễn Quang Trường (MSSV: 29212730635)
- Môn học: CMU-SE 403 - Kiến trúc và Thiết kế Phần mềm (Tích hợp AI/ML)
- Hệ thống: Intelligent Medical Record System (IMRS) - Trợ lý tra cứu phác đồ (RAG)

## 1. Bối cảnh phân hệ RAG

IMRS bổ sung tính năng "Trợ lý tra cứu phác đồ" trên kho khoảng 5.000 tài liệu PDF nội bộ của bệnh viện. Kho tài liệu gồm hai nhóm truy cập: phác đồ chuyên môn chỉ dành cho bác sĩ (`allowed_role = doctor`) và tài liệu hướng dẫn phổ thông dành cho bệnh nhân (`allowed_role = patient`). Khi người dùng đặt câu hỏi bằng ngôn ngữ tự nhiên, hệ thống tìm các đoạn văn bản phù hợp theo độ đo Cosine có lọc theo quyền, rồi đưa ngữ cảnh đã khử PII vào LLM nội bộ để tổng hợp câu trả lời kèm trích dẫn nguồn.

Các ràng buộc từ Lab 1 vẫn được giữ nguyên: chạy hoàn toàn on-premise (`TC01`), có sẵn 1 GPU NVIDIA RTX 4090 24GB VRAM (`TC02`), dữ liệu không rời mạng nội bộ (`TC03`), có mô hình dự phòng ngoại tuyến (`TC04`), ngân sách tối đa 15.000 USD (`BC01`) và thời hạn 4 tháng (`BC02`).

## 2. Phân tích Architectural Drivers cho phân hệ RAG

Sau khi dùng mẫu prompt 6 phần kèm `context-pack.md` để AI liệt kê danh sách drivers ban đầu, tôi đối chiếu từng dòng với Lab 1 để loại bỏ những số liệu AI tự đặt (chẳng hạn AI tự thêm "Recall@5 >= 95%" hay "nạp 5.000 PDF dưới 10 phút" dù bối cảnh không hề nêu) và bổ sung các yếu tố bị bỏ sót như khả năng thay đổi mô hình embedding và việc ghi nhật ký kiểm toán.

### 2.1. Bảng Architectural Drivers của phân hệ RAG

| Mã | Nhóm | Mô tả | Liên quan ASR / ràng buộc Lab 1 | Mức ưu tiên | Nguồn |
| --- | --- | --- | --- | --- | --- |
| FR-RAG-01 | Yêu cầu chức năng | Nạp kho khoảng 5.000 tệp PDF nội bộ (bóc tách văn bản, chia đoạn, sinh vector nhúng, lưu kèm metadata phân quyền `allowed_role` và mã tài liệu nguồn). | UC03, E05, TC01 | Cao | AI đề xuất - SV sửa |
| FR-RAG-02 | Yêu cầu chức năng | Truy xuất top-k đoạn tài liệu tương đồng nhất theo độ đo Cosine và dùng LLM nội bộ tổng hợp câu trả lời có trích dẫn nguồn; báo rõ khi không tìm thấy tài liệu phù hợp. | UC03, UC04, E05, E06 | Cao | AI đề xuất - giữ nguyên |
| QA-RAG-01 | Thuộc tính chất lượng (Performance) | Dưới tải cao điểm 100 kết nối đồng thời, toàn bộ chuỗi truy xuất vector và bắt đầu stream phản hồi (TTFT) phải nhỏ hơn 1,5 giây. | QA01, TC02 | Rất cao | AI đề xuất - SV sửa |
| QA-RAG-02 | Thuộc tính chất lượng (Security) | Phân quyền truy xuất tài liệu theo vai trò (`doctor` so với `patient`) thực thi ở phía máy chủ; ngăn lộ phác đồ nội bộ hoặc thông tin bệnh nhân (0% rò rỉ dữ liệu trái phép), kể cả khi bị Prompt Injection. | QA02, UC06, TC03 | Rất cao | AI đề xuất - SV sửa |
| QA-RAG-03 | Thuộc tính chất lượng (Availability) | Khi LLM nội bộ mất kết nối đột ngột lúc đang trả lời, hệ thống tự chuyển sang mô hình dự phòng ngoại tuyến trong <= 5 giây và vẫn trả về các đoạn trích dẫn đã tìm được. | QA03, TC04 | Cao | AI đề xuất - giữ nguyên |
| QA-RAG-04 | Thuộc tính chất lượng (Modifiability) | Tách riêng giao diện `EmbeddingService` và `VectorDBConnector` để có thể thay đổi mô hình embedding hoặc kho vector mà không phải sửa mã điều phối `QueryOrchestrator`. | Kiến trúc phân lớp Lab 2, BC02 | Trung bình | SV bổ sung |
| QA-RAG-05 | Thuộc tính chất lượng (Auditability) | Ghi nhật ký bảo mật và nhật ký truy vấn (người hỏi, vai trò, danh sách `cited_doc_ids`, thời gian `ttft_ms`) vào `PostgreSQL` sau khi đã khử PII. | QA02, bảng `AILog` Lab 2 | Cao | SV bổ sung |
| CON-RAG-01 | Ràng buộc kỹ thuật | Tài liệu nội bộ, câu hỏi bác sĩ và vector nhúng không được gửi ra mạng Internet hay dịch vụ cloud bên ngoài. | TC01, TC03 | Bắt buộc | AI đề xuất - giữ nguyên |
| CON-RAG-02 | Ràng buộc kỹ thuật | Dùng chung hạ tầng nội bộ chỉ có sẵn 1 GPU RTX 4090 (24GB VRAM); dịch vụ embedding và kho vector không được chiếm cạn VRAM của LLM chính. | TC02 | Bắt buộc | AI đề xuất - SV sửa |
| CON-RAG-03 | Ràng buộc kinh doanh | Giải pháp dùng phần mềm mã nguồn mở hoặc chi phí nằm trong ngân sách 15.000 USD và triển khai kịp kiểm thử lâm sàng trong 4 tháng. | BC01, BC02 | Bắt buộc | AI đề xuất - giữ nguyên |

### 2.2. Ghi nhận đối chiếu kết quả AI với Lab 1

Khi rà soát lại bản nháp AI sinh ra, có ba nhóm vấn đề cần sửa trực tiếp. Nhóm thứ nhất là các con số tự suy diễn: AI tự thêm yêu cầu "Recall@5 >= 95%" và "cập nhật chỉ mục thời gian thực dưới 5 giây" không có trong `context-pack.md`, nên đã bỏ ra để tránh đặt sai phạm vi cam kết. Nhóm thứ hai là diễn đạt sai chỉ số hiệu năng: ở `QA-RAG-01`, AI ghi "thời gian hoàn tất toàn bộ câu trả lời < 1,5 giây", trong khi Lab 1 quy định cụ thể là thời gian bắt đầu phản hồi (**TTFT < 1,5 giây**). Nhóm thứ ba là phần bỏ sót: AI quên yêu cầu dễ thay thế mô hình embedding (`QA-RAG-04`) và yêu cầu ghi nhật ký truy vấn ăn khớp với bảng `AILog` đã thiết kế ở Lab 2 (`QA-RAG-05`).

## 3. So sánh phương án thiết kế và kiểm chứng khẳng định của AI

### 3.1. Điểm quyết định D1 - Kho lưu trữ vector (Vector Store)

| Tiêu chí | Qdrant (tự triển khai nội bộ) | pgvector (mở rộng trên PostgreSQL sẵn có) | Vector DB Cloud được quản lý (Pinecone / Qdrant Cloud) |
| --- | --- | --- | --- |
| Độ trễ truy vấn (QA01) | Rất thấp (vài ms đến vài chục ms với HNSW trong RAM và gRPC). | Tốt ở quy mô 5.000 PDF (~50.000-150.000 đoạn) nhờ HNSW và iterative scan, nhưng dùng chung CPU/I/O với tải giao dịch của PostgreSQL. | Phụ thuộc đường truyền Internet ra ngoài (thường cộng thêm 50-150 ms). |
| Bảo mật và tuân thủ PII (QA02, TC03) | Đạt hoàn toàn: dữ liệu và chỉ mục nằm trong mạng nội bộ bệnh viện. | Đạt hoàn toàn: dùng chung ranh giới bảo mật với PostgreSQL nội bộ. | **Vi phạm trực tiếp TC03**: phải gửi vector và metadata/văn bản ra ngoài mạng bệnh viện. |
| Chi phí (BC01 - 15.000 USD) | Miễn phí giấy phép (Apache 2.0), chạy trên máy chủ sẵn có. | Miễn phí giấy phép, tận dụng ngay PostgreSQL đã có từ Lab 2. | Tốn phí thuê bao hàng tháng và phí băng thông. |
| Độ phức tạp vận hành (BC02 - 4 tháng) | Trung bình: phải vận hành, sao lưu và giám sát thêm một dịch vụ độc lập. | Thấp nhất: dùng chung quy trình backup và giám sát với PostgreSQL. | Thấp về hạ tầng nhưng vướng quy định dữ liệu y tế nên không dùng được. |
| Lọc metadata theo quyền (D3) | Mạnh: hỗ trợ Filterable HNSW kết hợp Payload Index trên `allowed_role` và cơ chế ACORN cho bộ lọc chặt. | Hỗ trợ `WHERE` + Iterative Index Scans (từ pgvector 0.8.0+) và partial index, nhưng cần tinh chỉnh kỹ khi lọc phức tạp. | Mạnh nhưng không xét chọn vì vi phạm TC03. |
| Khả năng thay thế (Modifiability) | Cao nếu bọc sau `VectorDBConnector` (thống nhất với Lab 2). | Cao nếu bọc sau `VectorDBConnector`. | Dễ phụ thuộc SDK và tính năng riêng của nhà cung cấp cloud. |
| Kết luận sơ bộ | **Chọn** (tách tải tìm kiếm vector khỏi DB nghiệp vụ, giữ đúng kiến trúc Lab 2). | Phương án dự phòng hợp lý nếu đội vận hành mỏng. | **Loại ngay** vì vi phạm ràng buộc cứng `TC03`. |

### 3.2. Điểm quyết định D2 - Dịch vụ Embedding

| Tiêu chí | Mô hình embedding mã nguồn mở đa ngôn ngữ chạy nội bộ (BGE-M3 / multilingual-e5-base) | API embedding của nhà cung cấp đám mây (OpenAI / Cohere / Vertex) |
| --- | --- | --- |
| Độ trễ truy vấn (QA01) | Thấp và ổn định trong mạng LAN (~15-50 ms/câu hỏi khi chạy ONNX trên CPU máy chủ). | Cao hơn và dao động theo mạng Internet (~100-300 ms). |
| Bảo mật và PII (TC03) | Đạt hoàn toàn: câu hỏi bác sĩ và nội dung PDF không đi ra ngoài bệnh viện. | **Vi phạm trực tiếp TC03**: phải gửi văn bản thô (phác đồ nội bộ, câu hỏi lâm sàng có thể chứa thông tin bệnh nhân) ra bên ngoài. |
| Chi phí (BC01) | 0 USD tiền API; chỉ tốn một phần RAM/CPU máy chủ. | Tính phí theo số token nạp 5.000 PDF và mỗi lượt truy vấn. |
| Khả năng thay thế (QA-RAG-04) | Cao: đóng gói sau giao diện `EmbeddingService`; khi đổi mô hình chỉ cần chạy lại luồng nạp chỉ mục. | Dễ đổi qua cấu hình API nhưng vẫn bị ràng buộc bởi mạng ngoài. |
| Kết luận sơ bộ | **Chọn** (chạy ONNX quantized trên CPU để dành trọn 24GB VRAM RTX 4090 cho LLM chính). | **Loại ngay** vì vi phạm `TC03`. |

### 3.3. Điểm quyết định D3 - Cơ chế phân quyền truy xuất tài liệu

| Tiêu chí | Lọc metadata ngay trong truy vấn vector (Pre-filter / Filterable HNSW) | Lọc sau khi truy xuất (Post-filter) | Tách Collection riêng theo vai trò |
| --- | --- | --- | --- |
| An toàn theo chiến thuật Authorize Actors (QA02) | Cao: chỉ xét các vector thỏa `allowed_role` ngay tại kho dữ liệu; tài liệu không đủ quyền không bao giờ lọt lên tầng ứng dụng. | Thấp hơn: tài liệu nhạy cảm vẫn bị kéo lên tầng ứng dụng trước khi lọc bỏ; chỉ cần lỗi nhỏ ở code lọc là lộ dữ liệu. | Cao về cô lập vật lý giữa các nhóm quyền đơn giản. |
| Độ đầy đủ kết quả top-k | Bảo đảm trả đủ `k` đoạn phù hợp (nếu kho có đủ `k` đoạn thỏa điều kiện). | Dễ bị trả ít hơn `k` kết quả (thậm chí 0 kết quả) nếu top-k gần nhất đều thuộc vai trò cao hơn và bị lọc bỏ hết. | Bảo đảm đủ `k` trong từng collection. |
| Độ trễ (QA01) | Thấp khi tạo Payload Index trên `allowed_role` trước lúc nạp dữ liệu (Qdrant tạo sẵn cạnh phụ cho Filterable HNSW). | Nhanh ở bước vector, nhưng nếu thiếu `k` phải truy vấn lại nhiều vòng làm độ trễ tăng thất thường. | Nhanh nếu chỉ có đúng 2 vai trò cố định. |
| Mở rộng vai trò (Modifiability) | Tốt: khi bệnh viện thêm phân quyền theo khoa (Nội, Nhi, Hồi sức) chỉ cần thêm trường metadata (như `department`), không phải nhân bản dữ liệu. | Dễ thêm điều kiện lọc nhưng càng nhiều điều kiện thì lỗi thiếu kết quả càng nặng. | Kém: tài liệu dùng chung cho nhiều vai trò/khoa phải nhân bản sang nhiều collection, khó đồng bộ khi cập nhật phác đồ. |
| Kết luận sơ bộ | **Chọn** (kết hợp xác thực vai trò từ JWT/session tại `AccessPolicy` phía máy chủ). | **Loại** vì rủi ro bảo mật và lỗi thiếu top-k (over-filtering). | **Loại** vì khó mở rộng theo chuyên khoa và gây trùng lặp tài liệu dùng chung. |

### 3.4. Kiểm chứng các khẳng định kỹ thuật của AI

| STT | Khẳng định kỹ thuật do AI đưa ra | Kết quả kiểm chứng | Nguồn tài liệu chính thức và giải thích |
| --- | --- | --- | --- |
| 1 | "pgvector không hỗ trợ lọc metadata kết hợp chỉ mục HNSW, luôn bị mất kết quả khi có mệnh đề `WHERE`." | **Sai (Lỗi thời / không đầy đủ)** | Theo tài liệu chính thức [pgvector README trên GitHub](https://github.com/pgvector/pgvector), từ bản 0.8.0 trở đi pgvector hỗ trợ **Iterative Index Scans** (`SET hnsw.iterative_scan = strict_order` hoặc `relaxed_order`) giúp tự quét mở rộng trên HNSW/IVFFlat khi `WHERE` làm thiếu kết quả, và còn khuyến nghị dùng partial index cho trường ít giá trị. Đã sửa lại bảng D1 cho đúng thực tế. |
| 2 | "Qdrant hỗ trợ lọc metadata ngay trong quá trình duyệt đồ thị HNSW nếu tạo Payload Index trước khi nạp dữ liệu, tránh đứt gãy đồ thị lọc." | **Đúng** | Theo tài liệu chính thức [Qdrant Documentation - Filtering & Payload Indexing](https://qdrant.tech/documentation/concepts/filtering/), Qdrant dùng **Filterable HNSW**: khi tạo Payload Index (kiểu `keyword` cho `allowed_role`) trước lúc nạp dữ liệu, Qdrant tạo thêm các cạnh phụ trong đồ thị HNSW theo giá trị payload, kèm cơ chế ACORN khi gặp bộ lọc chặt. |
| 3 | "Chiến thuật `Authorize Actors` thuộc nhóm Resist Attacks trong phân loại Security Tactics của Bass, Clements & Kazman." | **Đúng** | Đối chiếu giáo trình *Software Architecture in Practice* (Bass, Clements & Kazman, ấn bản 3 và 4): nhóm Security Tactics gồm Detect Attacks, **Resist Attacks** (Identify Actors, Authenticate Actors, **Authorize Actors**, Limit Access, Limit Exposure, Encrypt Data, Separate Entities, Change Default Settings), React to Attacks và Recover from Attacks. |
| 4 | "Mô hình embedding đa ngôn ngữ chạy cục bộ luôn yêu cầu ít nhất 8 GB VRAM trên GPU mới đạt độ trễ dưới 50 ms." | **Sai / Chưa đủ căn cứ** | Các mô hình như `intfloat/multilingual-e5-base` hay `bge-m3` lượng tử hóa INT8/ONNX chạy ổn định trên CPU máy chủ (chỉ dùng khoảng 1-2 GB RAM) với độ trễ nhúng một câu hỏi ngắn vài chục ms, không cần chiếm 8 GB VRAM của RTX 4090. |

### 3.5. Khả năng AI tự phát hiện vi phạm ràng buộc PII

Ở lượt prompt đầu tiên cho bảng D1 và D2 (ghi lại ở mục #2 trong `AI_LOG.md`), AI liệt kê ưu nhược điểm của Pinecone và OpenAI Embedding API nhưng chỉ nhắc chung chung là "cần lưu ý vấn đề quyền riêng tư", không chỉ ra rằng hai phương án này vi phạm trực tiếp ràng buộc cứng `TC03`. Đây là hạn chế thường gặp khi nhờ AI so sánh phương án: công cụ có xu hướng trình bày trung lập thay vì loại thẳng các lựa chọn vi phạm điều kiện bắt buộc. Tôi đã sửa lại bảng để loại hai phương án cloud ngay từ vòng đầu.

### 3.6. Vì sao Pre-filter an toàn hơn Post-filter và vì sao Post-filter có thể trả thiếu kết quả?

Theo chiến thuật bảo mật **Authorize Actors**, quyền truy cập cần được kiểm tra càng gần kho dữ liệu càng tốt trước khi thông tin nhạy cảm đi vào bộ nhớ của tầng ứng dụng. Với **Pre-filter** (Filterable HNSW trên Qdrant), danh sách `allowed_role` do `AccessPolicy` xác định từ phiên đăng nhập trên máy chủ được đẩy thẳng xuống truy vấn của `VectorDBConnector`. Nhờ vậy, các đoạn phác đồ chuyên môn mà bệnh nhân không có quyền đọc bị loại ngay trong lúc duyệt chỉ mục, không bao giờ lên tới RAM của `QueryOrchestrator`. Nếu tầng ứng dụng lỡ có lỗi logic, lỗi cache hay ghi nhầm log, dữ liệu ngoài thẩm quyền cũng không có mặt để bị lộ.

Ngược lại, với **Post-filter**, hệ thống tìm `top-k` (ví dụ `k = 5`) đoạn có điểm Cosine cao nhất trên toàn kho 5.000 PDF bất kể quyền truy cập, rồi mới mang 5 đoạn đó về tầng ứng dụng để lọc bỏ những đoạn không hợp lệ. Ngoài rủi ro kéo dữ liệu vượt quyền vào bộ nhớ ứng dụng, cách này dễ gặp hiện tượng **over-filtering (lọc quá mức)**: nếu bệnh nhân hỏi một triệu chứng có nhiều từ khóa trùng với phác đồ nội bộ của bác sĩ, cả 4 hoặc cả 5 đoạn gần nhất trả về từ kho vector đều mang nhãn `allowed_role = doctor`. Sau khi post-filter loại đi, kết quả chỉ còn 1 hoặc 0 đoạn (ít hơn `k = 5`), dù trong kho vẫn có tài liệu hướng dẫn bệnh nhân phù hợp nằm ở vị trí thứ 6 trở đi.

## 4. Sơ đồ kiến trúc phân hệ RAG (Diagram-as-code)

### 4.1. Sơ đồ luồng Ingestion và Query

![IMRS RAG Architecture Flow](../assets/lab4/lab4_rag_flow.png)

```mermaid
flowchart TB
    subgraph Ingestion["Luồng nạp tri thức nội bộ (Ingestion)"]
        direction LR
        A[Tài liệu PDF phác đồ<br/>5.000 tệp nội bộ] -->|File I/O nội bộ| B[DocumentParser]
        B -->|Văn bản sạch + metadata| C[Chunker]
        C -->|Các đoạn văn bản| D[EmbeddingService<br/>Local ONNX/CPU]
        D -->|gRPC: upsert vector + allowed_role| VDB[(Qdrant VectorStore<br/>Payload Index)]
    end

    subgraph Query["Luồng truy vấn có kiểm soát (Query)"]
        direction LR
        U[Bác sĩ / Người dùng] -->|HTTPS/REST + JWT| GW[API Gateway]
        GW -->|HTTP/REST nội bộ| Q[QueryOrchestrator]
        Q -->|Xác thực vai trò server-side| AP[AccessPolicy]
        Q -->|Redis Protocol: kiểm tra cache| RC[(ResponseCache<br/>Redis)]
        Q -->|HTTP/gRPC nội bộ: nhúng câu hỏi| D2[EmbeddingService]
        Q -->|Khử PII trước khi gọi LLM| PII[PIIRedactor]
        PII -->|Ngữ cảnh đã khử PII| P[PromptBuilder]
        P -->|HTTP/REST streaming| L[LLM nội bộ<br/>RTX 4090 / Fallback]
        L -->|Token stream + trích dẫn| Q
        Q -->|SQL via RelationalDBConnector:<br/>ghi AILog & bảo mật| AL[AuditLogger<br/>PostgreSQL]
        Q -->|HTTPS SSE stream| U
    end

    Q -->|gRPC via VectorDBConnector:<br/>top-k + pre-filter allowed_role| VDB
```

### 4.2. Sơ đồ tuần tự kịch bản tra cứu phác đồ có trích dẫn

![IMRS RAG Query Sequence Diagram](../assets/lab4/lab4_rag_sequence.png)

```mermaid
sequenceDiagram
    autonumber
    actor Doc as Bác sĩ
    participant GW as API Gateway
    participant Q as QueryOrchestrator
    participant AP as AccessPolicy
    participant RC as ResponseCache (Redis)
    participant PII as PIIRedactor
    participant Emb as EmbeddingService
    participant VDB as VectorDBConnector (Qdrant)
    participant PB as PromptBuilder
    participant LLM as LLM nội bộ
    participant Aud as AuditLogger (PostgreSQL)

    Doc->>GW: POST /api/rag/query (câu hỏi, JWT)
    GW->>Q: Chuyển tiếp yêu cầu + user_claims đã xác thực
    Q->>AP: resolveAllowedRoles(user_claims)
    AP-->>Q: allowed_roles = ["doctor", "shared"]

    Q->>PII: redact(raw_query)
    PII-->>Q: sanitized_query

    Q->>RC: GET cache_key(sanitized_query, allowed_roles)
    alt Cache Hit (câu hỏi trùng lặp)
        RC-->>Q: Trả về câu trả lời có trích dẫn đã lưu
        Q->>Aud: Ghi AILog (cache_hit=true, ttft_ms)
        Aud-->>Q: OK
        Q-->>Doc: Phản hồi ngay kèm nguồn trích dẫn
    else Cache Miss
        RC-->>Q: NULL
        Q->>Emb: embed(sanitized_query)
        Emb-->>Q: query_vector (L2 normalized)

        Q->>VDB: search(query_vector, top_k=5, filter=allowed_roles, score>=threshold)
        VDB-->>Q: matched_chunks (kèm doc_id, trang)

        alt Không tìm thấy tài liệu phù hợp (matched_chunks rỗng)
            Q->>Aud: Ghi AILog (cited_doc_ids=[], no_match=true)
            Aud-->>Q: OK
            Q-->>Doc: Thông báo không tìm thấy phác đồ phù hợp trong kho nội bộ (từ chối bịa câu trả lời)
        else Tìm thấy tài liệu phù hợp
            Q->>PII: redactChunks(matched_chunks)
            PII-->>Q: sanitized_chunks
            Q->>PB: buildGroundedPrompt(sanitized_query, sanitized_chunks)
            PB-->>Q: prompt (bắt buộc trích dẫn doc_id)
            Q->>LLM: POST /generate (stream=true, prompt)
            LLM-->>Q: Token stream trả lời có trích dẫn nguồn
            Q->>RC: SETEX cache_key (TTL=15 phút)
            RC-->>Q: OK
            Q->>Aud: Ghi AILog (user_id, role, cited_doc_ids, ttft_ms, is_degraded)
            Aud-->>Q: OK
            Q-->>Doc: Stream câu trả lời kèm danh sách trích dẫn
        end
    end
```

### 4.3. Danh sách lỗi đã phát hiện và sửa trong sơ đồ do AI sinh

| STT | Lỗi trong bản nháp AI sinh ra | Cách rà soát và chỉnh sửa |
| --- | --- | --- |
| 1 | AI đặt tên thành phần là `RAGService`, `PrivacyFilter`, `VectorDB`, không khớp với tên ở Lab 2 và Lab 3. | Đổi toàn bộ sang tên thống nhất: `QueryOrchestrator`, `PIIRedactor`, `VectorDBConnector`, `Qdrant`, `PostgreSQL`. |
| 2 | AI đặt `PIIRedactor` **sau** `LLM nội bộ` (chỉ lọc đầu ra) thay vì lọc trước khi đưa câu hỏi và đoạn trích vào prompt. | Chuyển `PIIRedactor` lên **trước** `PromptBuilder` và trước bước sinh vector câu hỏi để dữ liệu định danh không vào cache hay ngữ cảnh LLM. |
| 3 | AI để client gửi trực tiếp tham số `role=doctor` trong JSON body rồi dùng thẳng làm bộ lọc Qdrant. | Đổi sang xác thực JWT ở `API Gateway` và gọi `AccessPolicy` ở phía máy chủ (`resolveAllowedRoles(user_claims)`), bỏ qua vai trò client tự khai báo. |
| 4 | AI tự thêm thành phần `RerankerCloudAPI` không có trong yêu cầu và vi phạm ràng buộc `TC03`. | Xóa bỏ thành phần thừa này khỏi sơ đồ. |
| 5 | Bản nháp Sequence Diagram thiếu nhánh xử lý khi kho không có tài liệu phù hợp và dùng lẫn mũi tên nét liền cho phản hồi trả về. | Thêm nhánh `alt` khi `matched_chunks` rỗng để hệ thống từ chối an toàn, tách rõ mũi tên đồng bộ (`->>`) và phản hồi (`-->>`). |
| 6 | Một số mũi tên trong sơ đồ luồng thiếu nhãn giao thức kết nối. | Bổ sung đầy đủ `HTTPS/REST`, `gRPC`, `SQL`, `Redis Protocol`, `File I/O nội bộ`. |

## 5. Quyết định kiến trúc (ADR)

Hai tài liệu quyết định kiến trúc theo mẫu Michael Nygard cho điểm quyết định D1 và D3 gồm [ADR-0001: Chọn kho lưu trữ vector cho phân hệ RAG](../adr/0001-chon-vector-store.md) và [ADR-0002: Chọn cơ chế phân quyền truy xuất tài liệu trong phân hệ RAG](../adr/0002-co-che-phan-quyen-truy-xuat.md).

## 6. Kiểm chứng khái niệm Cosine Similarity và lọc quyền bằng Python

Để kiểm chứng ý tưởng tìm kiếm vector kết hợp `pre-filter` theo `allowed_role` trực tiếp trên máy cá nhân, tôi viết và chạy script [scripts/rag_demo.py](../scripts/rag_demo.py) chỉ dùng thư viện chuẩn Python (`math`). Bộ dữ liệu mô phỏng gồm 5 tài liệu y khoa giả lập (3 phác đồ chuyên môn `allowed_role = "doctor"` và 2 tài liệu hướng dẫn chung `allowed_role = "patient"`). Mỗi văn bản được chuyển thành vector đặc trưng 5 chiều theo 5 nhóm từ khóa lâm sàng rồi chuẩn hóa chuẩn L2 về độ dài đơn vị. Trước khi tính điểm tương đồng, bộ tìm kiếm lọc trước danh sách tài liệu theo quyền của người dùng (`patient` chỉ thấy tài liệu nhãn `patient`, `doctor` thấy cả hai nhóm).

### 6.1. Vì sao Cosine Similarity so sánh hướng vector chứ không phải độ dài?

Công thức độ tương đồng Cosine giữa hai vector $\vec{u}$ và $\vec{v}$ là:

$$\cos(\theta) = \frac{\vec{u} \cdot \vec{v}}{\|\vec{u}\|_2 \, \|\vec{v}\|_2}$$

Khi chia tích vô hướng cho tích độ dài chuẩn L2 của hai vector (hoặc chuẩn hóa sẵn từng vector về $\|\vec{u}\|_2 = 1$), độ lớn của từng vector bị khử đi, chỉ còn lại giá trị $\cos(\theta)$ phụ thuộc vào góc $\theta$ giữa hai hướng. Trong bài toán tra cứu phác đồ, câu hỏi của bác sĩ thường chỉ dài 10-15 từ nên vector thô có độ dài rất nhỏ so với một đoạn phác đồ dài vài trăm từ lặp lại nhiều thuật ngữ. Nếu dùng khoảng cách Euclid, hai văn bản cùng chủ đề vẫn bị tính là "xa nhau" chỉ vì chênh lệch độ dài. Nhờ Cosine Similarity đo độ trùng khớp về **hướng chủ đề**, câu hỏi ngắn và đoạn phác đồ dài cùng nói về một bệnh lý vẫn đạt điểm gần 1.

### 6.2. Kết quả chạy thử thực tế với 3 câu hỏi

Chạy lệnh `python scripts/rag_demo.py` thu được kết quả:

```text
=== KIEM CHUNG RAG RULE-BASED EMBEDDER & PRE-FILTER (IMRS - LAB 4) ===

Cau hoi #1 [Vai tro server-side: doctor]: Phac do khang sinh tiem tinh mach dieu tri viem phoi va lieu mg/kg?
  -> DOC-002 | role=doctor | cosine=0.9778 | Phac do su dung Khang sinh dieu tri Viem phoi benh vien
  -> DOC-001 | role=doctor | cosine=0.4000 | Phac do dieu tri Tang huyet ap cap cuu (Noi khoa)

Cau hoi #2 [Vai tro server-side: patient]: Phac do khang sinh tiem tinh mach dieu tri viem phoi va lieu mg/kg?
  -> Khong tim thay tai lieu phu hop trong pham vi quyen truy cap (tu choi an toan).

Cau hoi #3 [Vai tro server-side: patient]: Cach an uong va theo doi duong huyet tai nha cho nguoi dai thao duong?
  -> DOC-005 | role=patient | cosine=0.8000 | Huong dan che do an va theo doi Duong huyet cho benh nhan
  -> DOC-004 | role=patient | cosine=0.3578 | Huong dan theo doi Huyet ap tai nha danh cho benh nhan
```

Ở câu hỏi #1 và #2 có cùng nội dung truy vấn nhưng khác vai trò (`doctor` và `patient`), cơ chế pre-filter chặn hoàn toàn tài liệu `DOC-002` đối với tài khoản bệnh nhân và trả thông báo từ chối an toàn thay vì để lộ nội dung phác đồ chuyên môn.
