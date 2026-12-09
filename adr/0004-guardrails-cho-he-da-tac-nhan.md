# ADR-0004: Thiết kế Guardrails đa lớp ở tầng hạ tầng và điều phối cho hệ đa tác nhân CAAN

## Status

Accepted (2026-12-09)

## Context

Tính năng mở rộng "Trợ lý hành chính lâm sàng đa tác nhân" (CAAN) của IMRS sử dụng một `OrchestratorAgent` điều phối 4 agent chuyên biệt (`SummaryAgent`, `DrugInteractionAgent`, `SchedulingAgent`, `DataAnalysisAgent`) cùng bộ nhớ trạng thái `Redis`. Quá trình đánh giá kiến trúc theo ATAM rút gọn ở Lab 6 chỉ ra 4 chủ đề rủi ro nghiêm trọng (`RT-01` đến `RT-04`):

- Vòng lặp ReAct không có giới hạn cứng dễ gây treo và tràn 24GB VRAM trên 1 GPU RTX 4090 duy nhất (`TC02`, `QA01`).
- Tài liệu RAG đưa nguyên văn vào prompt tạo lỗ hổng Indirect Prompt Injection (`QA02`, `TC03`).
- `CodeExecutionTool` chạy mã Python trực tiếp bằng tài khoản backend tạo lỗ hổng RCE đe dọa toàn bộ hệ thống bệnh viện (`QA02`, `TC03`).
- `SchedulingAgent` tự ý ghi lịch khám trực tiếp vào HIS thiếu xác nhận bác sĩ và `Redis` dùng khóa phẳng `task:<id>` gây nguy cơ rò rỉ dữ liệu giữa các phiên.

Mọi giải pháp bảo vệ phải khả thi trong hạ tầng on-premise của bệnh viện (`TC01`), không gọi dịch vụ đám mây (`TC03`), không vượt ngân sách 15.000 USD (`BC01`) và kịp tiến độ 4 tháng (`BC02`).

## Decision

Áp dụng mô hình **Guardrails xác định ở tầng hạ tầng và mã điều phối (Defense-in-Depth)** thay vì chỉ dựa vào lời dặn trong prompt, bao gồm 4 trụ cột bắt buộc:

1. **Execution Governor:** Bọc ngoài `OrchestratorAgent` bằng máy trạng thái có ngưỡng cứng: `MAX_GOVERNOR_LOOPS = 6`, `MAX_TOKEN_BUDGET = 8000`, `GLOBAL_TIMEOUT_S = 25`, `MAX_TOOL_RETRIES = 2` (có exponential backoff), ngắt ngay nếu lặp công cụ lỗi giống hệt nhau 2 lần, chuyển trạng thái `FAILED` có thông báo rõ ràng.
2. **Container Sandbox cho `CodeExecutionTool`:** Mọi đoạn mã Python do `DataAnalysisAgent` sinh ra phải chạy trong container độc lập ngắn hạn (`--user sandbox`, `--network none`, `--read-only`, `--tmpfs /tmp:rw,noexec,nosuid,size=32m`, `--memory=256m`, `--cpus=0.5`, `--pids-limit=32`, `--cap-drop=ALL`, `--security-opt=no-new-privileges:true`, `timeout 5s`). Đầu vào chỉ nhận chỉ số xét nghiệm dạng JSON đã khử PII qua `stdin`.
3. **Human-in-the-loop (HITL) cho mọi hành động ghi:** Tước quyền ghi trực tiếp của `SchedulingAgent`; agent chỉ tạo bản nháp `DraftProposal` đẩy vào `ApprovalQueue`. Hành động ghi vào HIS chỉ thực thi sau khi bác sĩ xác nhận từ giao diện web với phiên JWT và `approval_token` dùng một lần.
4. **Least Privilege, Scoped State và Audit Trail:** `ToolProxy` tiêm cứng `doctor_id`/`patient_id` từ phiên máy chủ (không lấy từ tham số LLM sinh); tách khóa `Redis` thành `caan:{doctor_id}:{patient_id}:{session_id}:{step}` có `TTL = 15 phút`; đóng gói dữ liệu RAG là đầu vào không tin cậy; lưu vết 100% lời gọi công cụ và quyết định duyệt vào bảng `AuditLog` trên `PostgreSQL`.

## Alternatives Considered

1. **Chỉ tăng cường phòng thủ bằng Prompt Engineering (System Prompt Guardrails):**
   - *Lý do loại bỏ:* LLM hoạt động theo xác suất và không tách biệt giữa kênh chỉ dẫn và kênh dữ liệu. Indirect Prompt Injection vẫn có thể vượt qua câu dặn dò trong prompt, đồng thời prompt không thể cưỡng chế giới hạn RAM/CPU, ngắt kết nối mạng hay bảo vệ tệp `.env` trên hệ điều hành.
2. **Dùng dịch vụ kiểm duyệt/sandbox thương mại trên đám mây (ví dụ E2B Cloud, OpenAI Moderation API):**
   - *Lý do loại bỏ:* Vi phạm trực tiếp ràng buộc `TC01` và `TC03` vì phải gửi dữ liệu xét nghiệm, văn bản bệnh án và prompt ra ngoài mạng nội bộ bệnh viện; đồng thời phát sinh chi phí thuê bao hàng tháng ảnh hưởng đến `BC01`.
3. **Loại bỏ hoàn toàn `DataAnalysisAgent` và `SchedulingAgent` để tránh rủi ro:**
   - *Lý do loại bỏ:* Làm mất phần lớn giá trị tự động hóa hành chính lâm sàng mà bệnh viện kỳ vọng ở phân hệ CAAN, trong khi các rủi ro hoàn toàn kiểm soát được bằng Docker sandbox nội bộ và luồng xác nhận HITL gọn nhẹ.

## Consequences

### Hệ quả tích cực

- Triệt tiêu lỗ hổng RCE trên máy chủ ứng dụng và cô lập hoàn toàn mã thực thi khỏi mạng nội bộ cũng như tệp cấu hình.
- Ngăn chặn vòng lặp vô hạn làm cạn kiệt 24GB VRAM của RTX 4090, bảo vệ độ trễ cho các bác sĩ đang tra cứu RAG.
- Đảm bảo an toàn lâm sàng tuyệt đối với thao tác ghi lịch nhờ bác sĩ là người ra quyết định cuối cùng, kèm đầy đủ dấu vết kiểm toán cho đợt đánh giá chuẩn quốc tế.

### Hệ quả tiêu cực và rủi ro (phân tích bổ sung)

- **Tăng độ trễ khởi tạo ở `CodeExecutionTool` và thêm thao tác thủ công cho bác sĩ:** Khởi chạy container sandbox mỗi lần phân tích tốn thêm khoảng 200–500 ms (nếu không duy trì pool container ấm), còn bước HITL buộc bác sĩ phải bấm xác nhận thêm 1 lần cho mỗi đề xuất lịch hẹn.
- **Rủi ro cấu hình sai hoặc bảo trì ảnh container sandbox:** Đội CNTT bệnh viện cần giữ cấu hình Docker daemon an toàn (rootless Docker hoặc hạn chế quyền socket Docker đối với tiến trình ứng dụng) và cập nhật định kỳ ảnh nền `python:3.12-alpine` nội bộ để tránh lỗ hổng bảo mật mới ở tầng nhân/runtime.

### Việc cần làm tiếp theo

- Tích hợp kiểm thử đỏ (red-team automated test) cho 4 kịch bản `(H, H)` vào quy trình kiểm thử trước khi nghiệm thu lâm sàng tháng thứ 4.
- Nghiên cứu duy trì một pool nhỏ (2–3 container ấm đã khởi động sẵn nhưng không có mạng) nếu kiểm thử tải cho thấy thời gian cold-start của sandbox ảnh hưởng trải nghiệm bác sĩ.
