# ADR-0002: Chọn cơ chế phân quyền truy xuất tài liệu trong phân hệ RAG

## Status

Accepted (2026-12-09)

## Context

Kho 5.000 tài liệu PDF nội bộ của IMRS chứa hai nhóm tài liệu có phạm vi truy cập khác nhau: phác đồ điều trị chuyên môn (chỉ bác sĩ được xem) và tài liệu hướng dẫn phổ thông (dành cho bệnh nhân). Theo kịch bản bảo mật `QA02` (Lab 1), hệ thống phải đảm bảo **0% rò rỉ dữ liệu trái phép**, kể cả khi người dùng cố ý gửi Prompt Injection hoặc sửa tham số yêu cầu để đọc tài liệu vượt quyền.

Trong kiến trúc RAG, thời điểm áp dụng bộ lọc quyền (`allowed_role`) ảnh hưởng trực tiếp đến cả tính bảo mật (`Authorize Actors`), độ chính xác của danh sách `top-k` kết quả, lẫn khả năng bảo trì khi bệnh viện mở rộng phân quyền theo từng chuyên khoa.

## Decision

Chọn cơ chế **lọc metadata ngay trong truy vấn vector (Pre-filter / Filterable HNSW trên Qdrant)** kết hợp bắt buộc với **xác định quyền ở phía máy chủ thông qua `AccessPolicy`**.

Cụ thể:

1. Mọi đoạn văn bản khi nạp qua luồng Ingestion đều phải gắn trường metadata bắt buộc `allowed_role` (và tùy chọn `department`). Tài liệu thiếu metadata quyền sẽ bị `DocumentParser` từ chối lập chỉ mục.
2. Khi truy vấn, `API Gateway` xác thực JWT; `QueryOrchestrator` gọi `AccessPolicy` để suy ra tập vai trò hợp lệ từ thông tin phiên trên máy chủ (tuyệt đối bỏ qua bất kỳ trường `role` nào do trình duyệt tự gửi lên).
3. `VectorDBConnector` truyền bộ lọc `Filter(must=[FieldCondition(key="allowed_role", match=MatchAny(any=allowed_roles))])` trực tiếp xuống Qdrant.

## Alternatives Considered

1. **Lọc sau khi truy xuất (Post-filter ở tầng ứng dụng):**
   - *Lý do loại bỏ:* Không an toàn cho chiến thuật `Authorize Actors` vì dữ liệu vượt quyền vẫn bị kéo từ Qdrant vào bộ nhớ của `IMRS Backend` trước khi lọc, làm tăng rủi ro rò rỉ nếu code lọc hoặc lớp cache có lỗi. Đồng thời gây hiện tượng lọc quá mức (over-filtering): nếu top-k đoạn gần nhất đều là phác đồ của bác sĩ, bệnh nhân sẽ nhận về 0 hoặc rất ít kết quả dù trong kho vẫn có tài liệu hướng dẫn phù hợp ở thứ hạng thấp hơn.
2. **Tách collection riêng theo từng vai trò (ví dụ collection `protocols_doctor` và `guides_patient`):**
   - *Lý do loại bỏ:* Chỉ gọn khi hệ thống chỉ có đúng 2 vai trò tách biệt hoàn toàn. Thực tế tại bệnh viện, tài liệu hướng dẫn chung cần dùng cho cả bệnh nhân và bác sĩ; nếu tách collection sẽ phải lưu trùng lặp dữ liệu, khó đảm bảo đồng bộ khi sửa đổi tài liệu. Khi bệnh viện mở rộng phân quyền theo 10–15 chuyên khoa, số lượng collection phình to làm phức tạp việc vận hành và tăng tiêu thụ bộ nhớ.

## Consequences

### Hệ quả tích cực

- Dữ liệu ngoài thẩm quyền bị chặn ngay tại tầng cơ sở dữ liệu vector, không bao giờ lọt vào ngữ cảnh gửi cho `PromptBuilder` và `LLM nội bộ`.
- Đảm bảo luôn trả đủ `top-k` đoạn phù hợp (khi kho có đủ dữ liệu) mà không cần truy vấn lặp lại nhiều vòng.
- Dễ mở rộng phân quyền đa chiều (vai trò + chuyên khoa + mức bảo mật) mà không phải thay đổi cấu trúc collection hay nhân bản tài liệu.

### Hệ quả tiêu cực và rủi ro (phân tích bổ sung)

- **Phụ thuộc chặt vào chất lượng gán nhãn lúc Ingestion:** Nếu nhân viên quản trị tải nhầm một phác đồ nội bộ nhưng gắn sai nhãn `allowed_role = patient` khi nạp dữ liệu, bộ lọc pre-filter vẫn hoạt động đúng quy tắc kỹ thuật nhưng sẽ để lọt tài liệu đó cho bệnh nhân.
- **Chi phí bộ nhớ và thời gian lập chỉ mục tăng nhẹ:** Việc tạo Payload Index trước khi nạp dữ liệu khiến Qdrant phải lưu thêm các cạnh phụ trong đồ thị HNSW và cần xây lại chỉ mục nếu sau này bổ sung trường lọc mới chưa khai báo từ đầu.

### Việc cần làm tiếp theo

- Bổ sung quy trình duyệt hai bước (kiểm tra metadata `allowed_role` trước khi publish) trong công cụ nạp tài liệu PDF của bệnh viện.
- Viết bộ kiểm thử bảo mật tự động (integration test) xác minh tài khoản `patient` không bao giờ truy xuất được tài liệu có nhãn `doctor`, kể cả khi chứa từ khóa trùng khớp 100%.
