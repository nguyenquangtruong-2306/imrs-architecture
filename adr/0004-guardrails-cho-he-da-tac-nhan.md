# ADR-0004: Thiết kế Guardrails đa lớp ở tầng hạ tầng và điều phối cho hệ đa tác nhân CAAN

## Status

Accepted (2026-12-09)

## Context

Tính năng mở rộng "Trợ lý hành chính lâm sàng đa tác nhân" (CAAN) của IMRS sử dụng `OrchestratorAgent` để điều phối bốn agent con (`SummaryAgent`, `DrugInteractionAgent`, `SchedulingAgent`, `DataAnalysisAgent`) cùng bộ nhớ trạng thái `Redis`. Quá trình đánh giá theo phương pháp ATAM rút gọn ở Lab 6 chỉ ra bốn nhóm rủi ro nghiêm trọng (`RT-01` đến `RT-04`): vòng lặp ReAct không có điều kiện dừng cứng dễ làm treo và tràn 24GB VRAM trên 1 GPU RTX 4090 (`TC02`, `QA01`); văn bản RAG nối nguyên văn vào prompt tạo lỗ hổng Indirect Prompt Injection (`QA02`, `TC03`); `CodeExecutionTool` chạy mã Python trực tiếp bằng tài khoản backend tạo lỗ hổng RCE; và `SchedulingAgent` ghi thẳng lịch khám vào HIS không qua bác sĩ duyệt trong khi `Redis` dùng khóa phẳng `task:<id>` dễ đọc chéo giữa các phiên.

Giải pháp bảo vệ phải triển khai hoàn toàn trong mạng nội bộ bệnh viện (`TC01`, `TC03`), nằm trong ngân sách 15.000 USD (`BC01`) và kịp tiến độ 4 tháng (`BC02`).

## Decision

Áp dụng mô hình **Guardrails xác định ở tầng hạ tầng và mã điều phối** thay vì chỉ dựa vào lời dặn trong prompt, gồm 4 lớp bảo vệ bắt buộc:

1. **Execution Governor:** Bọc ngoài `OrchestratorAgent` bằng máy trạng thái có ngưỡng cứng `MAX_GOVERNOR_LOOPS = 6`, `MAX_TOKEN_BUDGET = 8000`, `GLOBAL_TIMEOUT_S = 25`, `MAX_TOOL_RETRIES = 2` (có exponential backoff), ngắt sớm nếu lặp cùng một công cụ lỗi 2 lần liên tiếp và chuyển sang `FAILED` kèm thông báo rõ cho bác sĩ.
2. **Container Sandbox cho `CodeExecutionTool`:** Mọi đoạn mã Python do `DataAnalysisAgent` sinh ra phải chạy trong container tạm cô lập (`--user sandbox`, `--network none`, `--read-only`, `--tmpfs /tmp:rw,noexec,nosuid,size=32m`, `--memory=256m`, `--cpus=0.5`, `--pids-limit=32`, `--cap-drop=ALL`, `--security-opt=no-new-privileges:true`, `timeout 5s`), chỉ nhận dữ liệu xét nghiệm JSON đã khử PII qua `stdin`.
3. **Human-in-the-loop (HITL) cho hành động ghi:** Tước quyền ghi trực tiếp của `SchedulingAgent`; agent chỉ tạo đề xuất `DraftProposal` đẩy vào `ApprovalQueue`. Lệnh ghi sang HIS chỉ chạy sau khi bác sĩ xác nhận từ giao diện web với JWT và `approval_token` dùng một lần.
4. **Least Privilege, Scoped State và Audit Trail:** `ToolProxy` tiêm cứng `doctor_id` và `patient_id` từ phiên máy chủ (không lấy từ tham số LLM); đổi khóa `Redis` sang `caan:{doctor_id}:{patient_id}:{session_id}:{step}` với `TTL = 15 phút`; đánh dấu dữ liệu RAG là nguồn không tin cậy; lưu 100% lời gọi công cụ và thao tác duyệt vào `AuditLog` trên `PostgreSQL`.

## Alternatives Considered

1. **Chỉ phòng thủ bằng Prompt Engineering (System Prompt Guardrails):** Loại bỏ vì LLM vận hành theo xác suất và không tách biệt giữa kênh chỉ dẫn với kênh dữ liệu. Indirect Prompt Injection vẫn có thể vượt qua câu dặn dò, đồng thời prompt không thể cưỡng chế giới hạn RAM/CPU, ngắt mạng hay bảo vệ tệp `.env` ở mức hệ điều hành.
2. **Dùng dịch vụ kiểm duyệt hoặc sandbox trên đám mây (E2B Cloud, OpenAI Moderation API):** Loại bỏ vì vi phạm trực tiếp ràng buộc `TC01` và `TC03` khi phải đẩy dữ liệu xét nghiệm, văn bản bệnh án và prompt ra ngoài mạng bệnh viện, lại tốn thêm chi phí hàng tháng (`BC01`).
3. **Bỏ hẳn `DataAnalysisAgent` và `SchedulingAgent` để tránh rủi ro:** Loại bỏ vì làm mất phần lớn giá trị hỗ trợ hành chính lâm sàng mà bệnh viện kỳ vọng ở CAAN, trong khi các rủi ro đều kiểm soát được bằng Docker sandbox nội bộ và luồng xác nhận HITL gọn nhẹ.

## Consequences

### Hệ quả tích cực

- Ngăn chặn lỗ hổng RCE trên máy chủ ứng dụng, cô lập hoàn toàn mã thực thi khỏi mạng nội bộ và tệp cấu hình.
- Ngăn vòng lặp vô hạn chiếm cạn 24GB VRAM của RTX 4090, bảo vệ độ trễ cho các bác sĩ đang tra cứu RAG.
- Giữ an toàn lâm sàng đối với việc đặt lịch nhờ bác sĩ là người xác nhận cuối cùng, có đầy đủ nhật ký kiểm toán phục vụ đợt đánh giá chuẩn quốc tế.

### Hệ quả tiêu cực và rủi ro

- Khởi tạo container sandbox cho mỗi lần phân tích chỉ số tốn thêm khoảng 200-500 ms (nếu chưa duy trì container ấm), và bước HITL khiến bác sĩ phải bấm xác nhận thêm 1 lần cho mỗi đề xuất lịch hẹn.
- Đội CNTT bệnh viện cần bảo mật quyền truy cập Docker daemon (dùng rootless Docker hoặc giới hạn quyền socket Docker cho tiến trình ứng dụng) và cập nhật định kỳ ảnh nền `python:3.12-alpine` nội bộ.

### Việc cần làm tiếp theo

- Bổ sung bộ kiểm thử an toàn cho cả 4 kịch bản `(H, H)` vào quy trình nghiệm thu lâm sàng tháng thứ 4.
- Cân nhắc duy trì 2-3 container ấm không mạng nếu kiểm thử tải cho thấy thời gian cold-start của sandbox gây cảm giác chậm cho bác sĩ.
