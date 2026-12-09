# Lab 4: Thiết kế phân hệ tra cứu tri thức RAG và ghi quyết định kiến trúc (ADR)

- **Sinh viên thực hiện:** Nguyễn Quang Trường — MSSV: 29212730635
- **Môn học:** CMU-SE 403 — Kiến trúc và Thiết kế Phần mềm (Tích hợp AI/ML)
- **Hệ thống mục tiêu:** Intelligent Medical Record System (IMRS) — Tính năng Trợ lý tra cứu phác đồ (RAG)

## 1. Bối cảnh phân hệ RAG

IMRS mở rộng thêm tính năng "Trợ lý tra cứu phác đồ" trên kho khoảng 5.000 tài liệu PDF nội bộ của bệnh viện. Kho tài liệu chia làm hai nhóm truy cập: phác đồ chuyên môn (chỉ dành cho bác sĩ, `allowed_role = doctor`) và tài liệu hướng dẫn chung dành cho bệnh nhân (`allowed_role = patient` hoặc dùng chung). Khi người dùng đặt câu hỏi bằng ngôn ngữ tự nhiên, hệ thống tìm các đoạn văn bản phù hợp theo độ tương đồng Cosine có lọc theo quyền, sau đó gửi ngữ cảnh đã khử PII sang LLM nội bộ để tổng hợp câu trả lời kèm trích dẫn nguồn.

Toàn bộ các ràng buộc từ Lab 1 giữ nguyên: triển khai on-premise (`TC01`), 1 GPU NVIDIA RTX 4090 24GB VRAM (`TC02`), dữ liệu không rời mạng nội bộ (`TC03`), có mô hình dự phòng ngoại tuyến (`TC04`), ngân sách tối đa 15.000 USD (`BC01`) và thời hạn 4 tháng (`BC02`).

## 2. Nhiệm vụ 1: Phân tích Architectural Drivers cho phân hệ RAG

Sau khi gửi `context-pack.md` cùng mẫu prompt 6 phần cho công cụ AI để trích xuất danh sách drivers, tôi đối chiếu từng dòng với Lab 1 để lọc bỏ các con số AI tự đặt (ví dụ AI tự thêm "độ chính xác Recall@5 >= 95%" hoặc "thời gian nạp 5.000 PDF dưới 10 phút" — những con số này không có trong bối cảnh) và bổ sung các yêu cầu bị sót như khả năng thay thế mô hình embedding và cơ chế kiểm tra quyền ở phía máy chủ.

### 2.1. Bảng Architectural Drivers của phân hệ RAG

| Mã | Nhóm | Mô tả | Liên quan ASR / ràng buộc Lab 1 | Mức ưu tiên | Nguồn |
| --- | --- | --- | --- | --- | --- |
| FR-RAG-01 | Yêu cầu chức năng | Nạp kho khoảng 5.000 tệp PDF nội bộ (bóc tách văn bản, chia đoạn, sinh vector nhúng, lưu kèm metadata phân quyền `allowed_role` và thông tin nguồn). | UC03, E05, TC01 | Cao | AI đề xuất – SV sửa |
| FR-RAG-02 | Yêu cầu chức năng | Truy xuất top-k đoạn tài liệu tương đồng nhất theo độ đo Cosine và tổng hợp câu trả lời bằng LLM nội bộ có trích dẫn rõ tài liệu nguồn; báo rõ khi không tìm thấy tài liệu phù hợp. | UC03, UC04, E05, E06 | Cao | AI đề xuất – giữ nguyên |
| QA-RAG-01 | Thuộc tính chất lượng (Performance) | Dưới tải cao điểm 100 kết nối đồng thời, toàn bộ chuỗi truy xuất vector và bắt đầu stream phản hồi (TTFT) phải nhỏ hơn 1,5 giây. | QA01, TC02 | Rất cao | AI đề xuất – SV sửa |
| QA-RAG-02 | Thuộc tính chất lượng (Security) | Phân quyền truy xuất tài liệu theo vai trò (`doctor` vs `patient`) thực thi ở phía máy chủ; ngăn chặn lộ phác đồ nội bộ hoặc thông tin bệnh nhân (0% rò rỉ dữ liệu trái phép), kể cả trước tấn công Prompt Injection. | QA02, UC06, TC03 | Rất cao | AI đề xuất – SV sửa |
| QA-RAG-03 | Thuộc tính chất lượng (Availability) | Khi LLM nội bộ mất kết nối đột ngột lúc đang trả lời câu hỏi, hệ thống tự chuyển sang mô hình dự phòng ngoại tuyến trong <= 5 giây và vẫn trả về các đoạn trích dẫn đã truy xuất được. | QA03, TC04 | Cao | AI đề xuất – giữ nguyên |
| QA-RAG-04 | Thuộc tính chất lượng (Modifiability) | Tách biệt lớp giao diện `EmbeddingService` và `VectorDBConnector` để có thể thay đổi mô hình embedding (hoặc kho vector) mà không phải sửa logic điều phối `QueryOrchestrator`. | Kiến trúc phân lớp Lab 2, BC02 | Trung bình | SV bổ sung |
| QA-RAG-05 | Thuộc tính chất lượng (Auditability) | Ghi nhật ký bảo mật và nhật ký truy vấn (người hỏi, vai trò, danh sách `cited_doc_ids`, thời gian `ttft_ms`) vào `PostgreSQL` sau khi đã khử PII. | QA02, bảng `AILog` Lab 2 | Cao | SV bổ sung |
| CON-RAG-01 | Ràng buộc kỹ thuật | Dữ liệu tài liệu nội bộ, câu hỏi bác sĩ và vector nhúng tuyệt đối không được gửi ra mạng Internet hay dịch vụ cloud bên ngoài. | TC01, TC03 | Bắt buộc | AI đề xuất – giữ nguyên |
| CON-RAG-02 | Ràng buộc kỹ thuật | Dùng chung hạ tầng nội bộ chỉ có sẵn 1 GPU RTX 4090 (24GB VRAM); dịch vụ embedding và vector store không được chiếm cạn VRAM của LLM chính. | TC02 | Bắt buộc | AI đề xuất – SV sửa |
| CON-RAG-03 | Ràng buộc kinh doanh | Toàn bộ giải pháp phải dùng công cụ mã nguồn mở hoặc chi phí nằm gọn trong ngân sách 15.000 USD và triển khai kịp kiểm thử lâm sàng trong 4 tháng. | BC01, BC02 | Bắt buộc | AI đề xuất – giữ nguyên |

### 2.2. Ghi nhận đối chiếu kết quả AI với Lab 1

- **Driver AI tự suy diễn (đã loại bỏ):** AI tự thêm yêu cầu "Recall@5 >= 95%" và "hỗ trợ cập nhật thời gian thực dưới 5 giây khi sửa PDF". Hai con số này không xuất hiện trong `context-pack.md`, nếu đưa vào sẽ làm sai phạm vi cam kết với bệnh viện.
- **Driver AI diễn đạt chưa chuẩn (đã sửa):** Ở `QA-RAG-01`, bản nháp của AI ghi "thời gian hoàn tất toàn bộ câu trả lời < 1,5 giây", trong khi Lab 1 quy định cụ thể là thời gian bắt đầu phản hồi (**TTFT < 1,5 giây**). Sửa lại để bám đúng thước đo streaming.
- **Driver AI bỏ sót (đã bổ sung):** AI chỉ tập trung vào độ trễ và bảo mật, bỏ quên khả năng thay thế mô hình embedding (`QA-RAG-04`) và yêu cầu ghi nhật ký kiểm toán khớp với bảng `AILog` đã thiết kế từ Lab 2 (`QA-RAG-05`).

## 3. Nhiệm vụ 2: So sánh phương án thiết kế và kiểm chứng khẳng định của AI

### 3.1. Điểm quyết định D1 — Kho lưu trữ vector (Vector Store)

| Tiêu chí | Qdrant (tự triển khai nội bộ) | pgvector (mở rộng trên PostgreSQL sẵn có) | Vector DB Cloud được quản lý (Pinecone / Qdrant Cloud) |
| --- | --- | --- | --- |
| Độ trễ truy vấn (QA01) | Rất thấp (~vài ms đến vài chục ms với HNSW trong RAM + gRPC). | Tốt ở quy mô 5.000 PDF (~50.000–150.000 đoạn) nhờ HNSW + iterative scan, nhưng chia sẻ CPU/I/O với tải giao dịch của PostgreSQL. | Phụ thuộc độ trễ mạng Internet ra ngoài (thường cộng thêm 50–150 ms). |
| Bảo mật & tuân thủ PII (QA02, TC03) | Đạt hoàn toàn: dữ liệu và chỉ mục nằm trong mạng nội bộ bệnh viện. | Đạt hoàn toàn: dùng chung ranh giới bảo mật của PostgreSQL nội bộ. | **Vi phạm trực tiếp TC03**: phải gửi vector và metadata/text ra ngoài mạng nội bộ bệnh viện. |
| Chi phí (BC01 — 15.000 USD) | Miễn phí giấy phép (Apache 2.0), chạy trên máy chủ sẵn có. | Miễn phí giấy phép, tận dụng ngay PostgreSQL đã có từ Lab 2. | Phát sinh phí thuê bao định kỳ theo tháng và phí băng thông. |
| Độ phức tạp vận hành (BC02 — 4 tháng) | Trung bình: phải vận hành, sao lưu và giám sát thêm một dịch vụ độc lập. | Thấp nhất: cùng quy trình backup/monitoring với PostgreSQL hiện hữu. | Thấp về hạ tầng nhưng vướng thủ tục pháp lý và không được phép dùng. |
| Khả năng lọc metadata theo quyền (D3) | Mạnh: hỗ trợ Filterable HNSW kết hợp Payload Index trên `allowed_role` và cơ chế ACORN cho bộ lọc chặt. | Hỗ trợ `WHERE` + Iterative Index Scans (từ pgvector 0.8.0+) và partial index, nhưng cần tinh chỉnh kỹ khi lọc phức tạp. | Mạnh, nhưng không xét chọn vì vi phạm TC03. |
| Khả năng thay thế (Modifiability) | Cao nếu bọc sau `VectorDBConnector` (nhất quán với thiết kế Lab 2). | Cao nếu bọc sau `VectorDBConnector`. | Dễ phụ thuộc SDK và tính năng riêng của nhà cung cấp cloud. |
| Kết luận sơ bộ | **Chọn** (tách tải tìm kiếm vector khỏi DB nghiệp vụ, giữ nguyên thiết kế đã chốt ở Lab 2). | Phương án dự phòng hợp lý nếu đội vận hành quá mỏng. | **Loại ngay** vì vi phạm ràng buộc cứng `TC03`. |

### 3.2. Điểm quyết định D2 — Dịch vụ Embedding

| Tiêu chí | Mô hình embedding mã nguồn mở đa ngôn ngữ chạy nội bộ (ví dụ: BGE-M3 / multilingual-e5-base) | API embedding của nhà cung cấp đám mây (OpenAI / Cohere / Vertex) |
| --- | --- | --- |
| Độ trễ truy vấn (QA01) | Thấp và ổn định trong mạng LAN (~15–50 ms/câu hỏi khi chạy ONNX/CPU hoặc chia nhỏ GPU). | Cao hơn và biến động theo mạng Internet (~100–300 ms). |
| Bảo mật & PII (TC03) | Đạt tuyệt đối: câu hỏi bác sĩ và nội dung PDF không bao giờ đi ra ngoài bệnh viện. | **Vi phạm trực tiếp TC03**: phải gửi văn bản thô (phác đồ nội bộ, câu hỏi lâm sàng có thể dính thông tin ca bệnh) ra bên ngoài. |
| Chi phí (BC01) | 0 USD tiền API; tốn một phần RAM/CPU (hoặc ~1–2 GB VRAM nếu đặt cùng GPU). | Tính phí theo số token nạp 5.000 PDF và mỗi lượt truy vấn. |
| Khả năng thay thế (QA-RAG-04) | Cao: đóng gói sau giao diện `EmbeddingService` nội bộ; chỉ cần tái lập chỉ mục khi đổi mô hình. | Dễ đổi qua cấu hình API nhưng vẫn bị ràng buộc bởi mạng ngoài. |
| Mức phù hợp ràng buộc | **Chọn** (phù hợp TC01, TC02, TC03, BC01; nên chạy ONNX quantized trên CPU máy chủ để dành trọn 24GB VRAM RTX 4090 cho LLM chính). | **Loại ngay** vì vi phạm `TC03`. |

### 3.3. Điểm quyết định D3 — Cơ chế phân quyền truy xuất tài liệu

| Tiêu chí | Lọc metadata ngay trong truy vấn vector (Pre-filter / Filterable HNSW) | Lọc sau khi truy xuất (Post-filter) | Tách Collection riêng theo vai trò |
| --- | --- | --- | --- |
| An toàn theo chiến thuật Authorize Actors (QA02) | Cao: chỉ xét các vector thỏa mãn `allowed_role` ngay tại tầng kho dữ liệu; tài liệu không đủ quyền không bao giờ lọt vào tập ứng viên trả về tầng ứng dụng. | Thấp hơn: tài liệu nhạy cảm vẫn được truy xuất lên tầng ứng dụng trước khi lọc bỏ; nếu có lỗi logic lọc ở tầng code rất dễ rò rỉ dữ liệu. | Cao về cô lập vật lý giữa các nhóm quyền đơn giản. |
| Độ đầy đủ kết quả top-k | Bảo đảm trả đủ `k` đoạn phù hợp (nếu kho có đủ `k` đoạn thỏa điều kiện). | Dễ bị trả về ít hơn `k` kết quả (thậm chí 0 kết quả) nếu top-k gần nhất đều thuộc vai trò cao hơn và bị lọc bỏ hết. | Bảo đảm đủ `k` trong từng collection. |
| Độ trễ (QA01) | Thấp khi tạo Payload Index trên `allowed_role` trước khi nạp dữ liệu (Qdrant xây cạnh phụ cho Filterable HNSW). | Nhanh ở bước vector, nhưng nếu thiếu `k` phải truy vấn lại nhiều vòng làm tăng độ trễ bất ổn. | Nhanh nếu chỉ có 2 vai trò cố định. |
| Khả năng mở rộng vai trò (Modifiability) | Rất tốt: khi bệnh viện thêm phân quyền theo khoa (Nội, Nhi, Hồi sức) chỉ cần bổ sung trường metadata (ví dụ `department`), không phải nhân bản dữ liệu. | Dễ thêm điều kiện lọc nhưng càng nhiều điều kiện thì nguy cơ thiếu kết quả càng nặng. | Kém: tài liệu dùng chung cho nhiều vai trò/khoa phải nhân bản sang nhiều collection, khó đồng bộ khi cập nhật phác đồ. |
| Kết luận sơ bộ | **Chọn** (kết hợp xác thực vai trò từ JWT/session ở `AccessPolicy` phía máy chủ). | **Loại** vì rủi ro bảo mật và lỗi thiếu top-k (over-filtering). | **Loại** vì khó mở rộng khi phân quyền thêm theo chuyên khoa và phải nhân bản tài liệu dùng chung. |

### 3.4. Kiểm chứng các khẳng định kỹ thuật của AI (Fact-Checking)

| STT | Khẳng định kỹ thuật do AI đưa ra | Kết quả kiểm chứng | Nguồn tài liệu chính thức & giải thích |
| --- | --- | --- | --- |
| 1 | "pgvector không hỗ trợ lọc metadata kết hợp chỉ mục HNSW, luôn bị mất kết quả khi có mệnh đề `WHERE`." | **Sai (Lỗi thời / không đầy đủ)** | Theo tài liệu chính thức [pgvector README trên GitHub](https://github.com/pgvector/pgvector), từ phiên bản 0.8.0 trở đi pgvector hỗ trợ **Iterative Index Scans** (`SET hnsw.iterative_scan = strict_order` hoặc `relaxed_order`) giúp tự động quét mở rộng trên chỉ mục HNSW/IVFFlat khi bộ lọc `WHERE` làm thiếu kết quả, và còn khuyến nghị dùng partial index cho thuộc tính ít giá trị. Đã sửa lại bảng D1 cho chính xác. |
| 2 | "Qdrant hỗ trợ lọc metadata ngay trong quá trình duyệt đồ thị HNSW nếu tạo Payload Index trước khi nạp dữ liệu, tránh bị đứt gãy đồ thị lọc." | **Đúng** | Theo tài liệu chính thức [Qdrant Documentation — Filtering & Payload Indexing](https://qdrant.tech/documentation/concepts/filtering/), Qdrant dùng **Filterable HNSW**: khi tạo Payload Index (ví dụ kiểu `keyword` cho `allowed_role`) trước khi ingest, Qdrant tạo thêm các cạnh liên kết phụ trong đồ thị HNSW cho từng giá trị payload, đồng thời có cơ chế ACORN cho bộ lọc phức tạp. |
| 3 | "Chiến thuật `Authorize Actors` thuộc nhóm Resist Attacks trong phân loại Security Tactics của Bass, Clements & Kazman." | **Đúng** | Đối chiếu giáo trình *Software Architecture in Practice* (Bass, Clements & Kazman, ấn bản 3 & 4): mục Security Tactics chia thành Detect Attacks, **Resist Attacks** (gồm Identify Actors, Authenticate Actors, **Authorize Actors**, Limit Access, Limit Exposure, Encrypt Data, Separate Entities, Change Default Settings), React to Attacks và Recover from Attacks. |
| 4 | "Mô hình embedding đa ngôn ngữ chạy cục bộ luôn yêu cầu ít nhất 8 GB VRAM trên GPU mới đạt độ trễ dưới 50 ms." | **Sai / Chưa đủ căn cứ** | Các mô hình như `intfloat/multilingual-e5-base` hoặc `bge-m3` lượng tử hóa INT8/ONNX chạy tốt trên CPU máy chủ (chỉ tiêu thụ khoảng 1–2 GB RAM) với độ trễ nhúng một câu hỏi ngắn vài chục ms, không bắt buộc chiếm 8 GB VRAM của RTX 4090. |

### 3.5. Đánh giá khả năng AI tự phát hiện vi phạm ràng buộc PII

Trong lượt prompt đầu tiên cho bảng D1 và D2 (ghi nhận ở mục #2 của `AI_LOG.md`), AI liệt kê ưu/nhược điểm của Pinecone và OpenAI Embedding API nhưng chỉ ghi chung chung là "cần xem xét tuân thủ quyền riêng tư" thay vì gắn nhãn **vi phạm ràng buộc cứng `TC03` — phải loại ngay**. Đây là điểm yếu rõ rệt của AI khi làm thiết kế kiến trúc: AI có xu hướng viết cân bằng giữa các phương án thay vì thực thi nghiêm ràng buộc loại trừ (hard constraint). Tôi đã trực tiếp chỉnh lại bảng để loại thẳng hai phương án đám mây ngay ở vòng sàng lọc đầu tiên.

### 3.6. Giải thích: Vì sao Pre-filter an toàn hơn Post-filter và vì sao Post-filter trả thiếu kết quả?

Với chiến thuật bảo mật **Authorize Actors**, nguyên tắc cốt lõi là mọi hành động truy cập dữ liệu phải được kiểm tra thẩm quyền ở điểm thực thi gần dữ liệu nhất trước khi dữ liệu nhạy cảm đi vào bộ nhớ xử lý của tầng ứng dụng. Khi dùng **Pre-filter** (hoặc Filterable HNSW trên Qdrant), điều kiện `allowed_role` do `AccessPolicy` phía máy chủ suy ra từ phiên đăng nhập được đẩy trực tiếp xuống truy vấn của `VectorDBConnector`. Các đoạn phác đồ chuyên môn mà bệnh nhân không có quyền đọc sẽ bị loại ngay trong lúc duyệt chỉ mục, không bao giờ rời khỏi kho dữ liệu để lên RAM của `QueryOrchestrator`, giảm tối đa bề mặt tấn công nếu xảy ra lỗi lập trình, lỗi cache hay ghi nhầm log ở tầng ứng dụng.

Ngược lại, với **Post-filter**, hệ thống tìm `top-k` (ví dụ `k = 5`) đoạn văn bản có điểm Cosine cao nhất trên toàn bộ kho 5.000 PDF bất kể quyền truy cập, rồi mới mang 5 đoạn đó về tầng ứng dụng để lọc bỏ những đoạn không hợp lệ. Ngoài việc làm lọt dữ liệu nhạy cảm lên tầng ứng dụng trước khi lọc, cách này gặp ngay lỗi **over-filtering (lọc quá mức)**: giả sử bệnh nhân hỏi một triệu chứng có nhiều thuật ngữ giống trong phác đồ điều trị nội bộ của bác sĩ, cả 4 hoặc cả 5 kết quả đầu tiên từ kho vector đều mang nhãn `allowed_role = doctor`. Sau khi post-filter bỏ đi, tập kết quả chỉ còn 1 hoặc 0 đoạn — ít hơn nhiều so với `k = 5` mong muốn — dù thực tế trong kho vẫn có các tài liệu hướng dẫn bệnh nhân phù hợp nằm ở vị trí thứ 6 đến thứ 10.

## 4. Nhiệm vụ 3: Sơ đồ kiến trúc phân hệ RAG (Diagram-as-code)

### 4.1. Sơ đồ luồng Ingestion và Query hoàn chỉnh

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

### 4.3. Danh sách lỗi đã phát hiện và chỉnh sửa trong sơ đồ do AI sinh

| STT | Lỗi trong bản nháp AI sinh ra | Cách rà soát và chỉnh sửa |
| --- | --- | --- |
| 1 | AI đặt tên thành phần là `RAGService`, `PrivacyFilter`, `VectorDB` — không khớp tên đã định nghĩa ở Lab 2–3. | Đổi toàn bộ sang tên thống nhất: `QueryOrchestrator`, `PIIRedactor`, `VectorDBConnector`, `Qdrant`, `PostgreSQL`. |
| 2 | AI đặt `PIIRedactor` **sau** `LLM nội bộ` (chỉ lọc đầu ra) thay vì lọc trước khi đưa câu hỏi và đoạn trích vào prompt. | Di chuyển `PIIRedactor` lên **trước** `PromptBuilder` và trước bước sinh vector câu hỏi để dữ liệu định danh không bị lưu vào cache hay đưa vào ngữ cảnh LLM. |
| 3 | AI cho client truyền trực tiếp tham số `role=doctor` trong JSON body và dùng thẳng tham số đó làm bộ lọc Qdrant. | Sửa sang xác thực JWT ở `API Gateway` và gọi `AccessPolicy` phía máy chủ (`resolveAllowedRoles(user_claims)`), không tin dữ liệu vai trò client tự gửi. |
| 4 | AI tự thêm thành phần `RerankerCloudAPI` không có trong yêu cầu và vi phạm ràng buộc `TC03` (PII không rời mạng nội bộ). | Xóa bỏ hoàn toàn thành phần thừa này khỏi sơ đồ. |
| 5 | Bản nháp Sequence Diagram thiếu nhánh xử lý khi kho không có tài liệu liên quan (dễ khiến LLM tự suy diễn nội dung y khoa) và dùng lẫn mũi tên nét liền cho thông điệp trả về. | Bổ sung nhánh `alt` khi `matched_chunks` rỗng để hệ thống từ chối trả lời an toàn, đồng thời tách rõ mũi tên đồng bộ (`->>`) và phản hồi (`-->>`). |
| 6 | Một số mũi tên trong sơ đồ luồng thiếu nhãn giao thức kết nối. | Bổ sung đầy đủ nhãn `HTTPS/REST`, `gRPC`, `SQL`, `Redis Protocol`, `File I/O nội bộ`. |

## 5. Nhiệm vụ 4: Ghi quyết định kiến trúc (ADR)

Hai tài liệu quyết định kiến trúc chi tiết theo mẫu Michael Nygard được lưu độc lập trong thư mục `adr/`:

- [ADR-0001: Chọn kho lưu trữ vector cho phân hệ RAG](../adr/0001-chon-vector-store.md)
- [ADR-0002: Chọn cơ chế phân quyền truy xuất tài liệu trong phân hệ RAG](../adr/0002-co-che-phan-quyen-truy-xuat.md)

## 6. Mở rộng tùy chọn: Kiểm chứng khái niệm Cosine Similarity và lọc quyền bằng Python thuần

Để kiểm chứng cơ chế tìm kiếm vector kèm lọc `pre-filter` theo `allowed_role` ngay trên máy tính cá nhân mà không cần cài thư viện ngoài, tôi xây dựng và chạy thử script [scripts/rag_demo.py](../scripts/rag_demo.py) chỉ dùng thư viện chuẩn của Python (`math`).

- **Thiết kế mô phỏng:** Kho gồm 5 tài liệu y khoa giả lập (3 phác đồ chuyên môn `allowed_role = "doctor"` và 2 tài liệu hướng dẫn chung `allowed_role = "patient"`). Mỗi văn bản được biểu diễn thành vector 5 chiều theo 5 nhóm từ khóa lâm sàng (`[tăng_huyết_áp, đái_tháo_đường, kháng_sinh, liều_lượng_chuyên_sâu, dinh_dưỡng_tại_nhà]`), sau đó chuẩn hóa chuẩn L2 sao cho độ dài mỗi vector bằng 1.
- **Lọc quyền trước khi chấm điểm (`pre-filter`):** Nếu người dùng có vai trò `patient`, bộ tìm kiếm chỉ duyệt các tài liệu mang nhãn `patient`; bác sĩ (`doctor`) được duyệt cả hai nhóm.

### 6.1. Vì sao Cosine Similarity so sánh hướng của vector chứ không phải độ dài?

Công thức độ tương đồng Cosine giữa hai vector $\vec{u}$ và $\vec{v}$ là:

$$\cos(\theta) = \frac{\vec{u} \cdot \vec{v}}{\|\vec{u}\|_2 \, \|\vec{v}\|_2}$$

Khi chia tích vô hướng cho tích độ dài chuẩn L2 của hai vector (hoặc chuẩn hóa sẵn từng vector về độ dài đơn vị $\|\vec{u}\|_2 = 1$), độ lớn tuyệt đối của vector bị triệt tiêu hoàn toàn, chỉ còn lại giá trị $\cos(\theta)$ phụ thuộc duy nhất vào góc $\theta$ giữa hai hướng trong không gian đặc trưng. Trong bài toán tra cứu phác đồ y khoa, một câu hỏi ngắn của bác sĩ (ví dụ 10 từ) có vector thô độ dài nhỏ hơn rất nhiều so với một đoạn phác đồ dài 300 từ lặp lại thuật ngữ nhiều lần. Nếu dùng khoảng cách Euclid, câu hỏi ngắn sẽ bị coi là "xa" đoạn phác đồ dài chỉ vì chênh lệch độ dài văn bản. Nhờ Cosine Similarity chỉ đo sự trùng khớp về **hướng chủ đề**, câu hỏi ngắn và đoạn tài liệu dài cùng nói về một bệnh lý vẫn đạt điểm tương đồng cao gần 1.

### 6.2. Kết quả chạy thử thực tế với 3 câu hỏi

Chạy lệnh `python scripts/rag_demo.py` trên máy cá nhân cho kết quả như sau:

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

Kết quả câu hỏi #1 và #2 cùng một nội dung truy vấn nhưng khác vai trò (`doctor` so với `patient`) minh họa trực quan hiệu quả của pre-filter: tài khoản bệnh nhân hoàn toàn không nhận được tài liệu phác đồ `DOC-002`, hệ thống trả về thông báo từ chối an toàn thay vì rò rỉ dữ liệu chuyên môn.
