# ADR-0002: Chọn cơ chế phân quyền truy xuất tài liệu trong phân hệ RAG

## Status

Accepted (2026-12-09)

## Context

Kho 5.000 tài liệu PDF nội bộ của IMRS chứa hai nhóm tài liệu có phạm vi truy cập khác nhau: phác đồ điều trị chuyên môn (chỉ bác sĩ được xem) và tài liệu hướng dẫn phổ thông (dành cho bệnh nhân). Theo kịch bản bảo mật `QA02` (Lab 1), hệ thống phải đảm bảo **0% rò rỉ dữ liệu trái phép**, kể cả khi người dùng gửi Prompt Injection hoặc sửa tham số yêu cầu để đọc tài liệu vượt quyền.

Trong hệ thống RAG, thời điểm áp dụng bộ lọc quyền (`allowed_role`) quyết định trực tiếp độ an toàn của chiến thuật `Authorize Actors`, số lượng kết quả `top-k` trả về và khả năng mở rộng khi bệnh viện cần phân quyền chi tiết hơn theo từng chuyên khoa.

## Decision

Chọn cơ chế **lọc metadata ngay trong truy vấn vector (Pre-filter / Filterable HNSW trên Qdrant)** kết hợp với **xác định quyền ở phía máy chủ thông qua `AccessPolicy`**.

Cụ thể, mọi đoạn văn bản khi nạp qua luồng Ingestion đều phải có trường metadata `allowed_role` (và tùy chọn `department`); tài liệu thiếu nhãn quyền sẽ bị `DocumentParser` từ chối lập chỉ mục. Khi có truy vấn, `API Gateway` xác thực JWT và `QueryOrchestrator` gọi `AccessPolicy` để suy ra danh sách vai trò hợp lệ từ phiên trên máy chủ (bỏ qua bất kỳ trường `role` nào trình duyệt tự gửi lên). Sau đó `VectorDBConnector` truyền điều kiện lọc `allowed_role` trực tiếp xuống truy vấn của Qdrant.

## Alternatives Considered

1. **Lọc sau khi truy xuất (Post-filter ở tầng ứng dụng):** Loại bỏ vì tài liệu vượt quyền vẫn bị kéo từ Qdrant vào bộ nhớ của `IMRS Backend` trước khi lọc, làm tăng rủi ro rò rỉ nếu có lỗi ở mã lọc hoặc lớp cache. Ngoài ra, cách này gây lỗi lọc quá mức (over-filtering): nếu top-k đoạn gần nhất đều là phác đồ của bác sĩ, bệnh nhân sẽ nhận về 0 hoặc rất ít kết quả dù trong kho vẫn có tài liệu hướng dẫn phù hợp ở thứ hạng thấp hơn.
2. **Tách collection riêng theo từng vai trò (ví dụ `protocols_doctor` và `guides_patient`):** Loại bỏ vì chỉ gọn khi chỉ có 2 vai trò hoàn toàn rời nhau. Thực tế tài liệu hướng dẫn chung cần dùng cho cả bác sĩ và bệnh nhân, nếu tách collection sẽ phải nhân bản dữ liệu và khó đồng bộ khi sửa đổi. Khi bệnh viện mở rộng phân quyền theo 10-15 chuyên khoa, số lượng collection tăng nhanh sẽ gây phức tạp vận hành và tốn thêm RAM.

## Consequences

### Hệ quả tích cực

- Dữ liệu ngoài thẩm quyền bị chặn ngay tại tầng kho vector, không đi vào ngữ cảnh gửi cho `PromptBuilder` và `LLM nội bộ`.
- Đảm bảo trả đủ `top-k` đoạn phù hợp (khi kho có đủ dữ liệu) mà không phải truy vấn lặp lại nhiều vòng.
- Dễ mở rộng phân quyền đa chiều (vai trò, chuyên khoa, mức mật) mà không phải nhân bản tài liệu hay đổi cấu trúc collection.

### Hệ quả tiêu cực và rủi ro

- Độ an toàn phụ thuộc trực tiếp vào bước gán nhãn lúc Ingestion: nếu quản trị viên tải nhầm một phác đồ nội bộ nhưng gắn sai nhãn `allowed_role = patient`, bộ lọc pre-filter vẫn chạy đúng quy tắc kỹ thuật nhưng sẽ để lộ tài liệu đó cho bệnh nhân.
- Tạo Payload Index trước lúc nạp dữ liệu khiến Qdrant tốn thêm một phần bộ nhớ cho các cạnh phụ trong đồ thị HNSW và cần xây lại chỉ mục nếu về sau bổ sung trường lọc mới chưa khai báo từ đầu.

### Việc cần làm tiếp theo

- Thiết lập quy trình duyệt hai bước (kiểm tra metadata `allowed_role` trước khi công bố) trong công cụ nạp tài liệu PDF của bệnh viện.
- Viết bộ kiểm thử tích hợp tự động xác minh tài khoản `patient` không bao giờ truy xuất được tài liệu mang nhãn `doctor`, kể cả khi trùng khớp từ khóa hoàn toàn.
