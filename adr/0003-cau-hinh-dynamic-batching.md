# ADR-0003: Cấu hình Dynamic Batching cho LLM Serving Gateway trên 1 GPU RTX 4090

## Status

Accepted (2026-12-09)

## Context

Hệ thống IMRS vận hành trên cụm máy chủ nội bộ chỉ có sẵn **1 GPU NVIDIA RTX 4090 (24GB VRAM)** (`TC02`) và phải phục vụ đồng thời hai tính năng sử dụng LLM (Trợ lý tra cứu phác đồ RAG và Tóm tắt bệnh án) trong ngân sách tối đa 15.000 USD (`BC01`).

Theo kịch bản chất lượng `QA01` (Lab 1), giờ cao điểm có 100 bác sĩ truy cập đồng thời (ước lượng trung bình 1 câu hỏi mỗi 30 giây, tương đương tải đến $\lambda = 3,33\text{ req/s}$) và thời gian bắt đầu phản hồi (TTFT) phải nhỏ hơn 1,5 giây. Kết quả ước lượng năng lực tại [lab5/IMRS_Capacity_Estimation.xlsx](../lab5/IMRS_Capacity_Estimation.xlsx) cho thấy:

- Xử lý đơn lẻ (`BATCH_SIZE = 1`, thời gian GPU 0,40 s/lô) chỉ đạt thông lượng tối đa 2,50 req/s, dẫn tới hệ số sử dụng $\rho = 1,33 > 1$ — hàng đợi tăng vô hạn và chắc chắn không đáp ứng được tải cao điểm.
- Gom lô `BATCH_SIZE = 4` (0,60 s/lô) đạt thông lượng tối đa 6,67 req/s ($\rho = 0,50$), thời gian xử lý cộng gom lô khoảng 0,65 s (cộng phụ trợ RAG ~0,15 s ra ~0,80 s, còn nhiều biên an toàn dưới ngưỡng 1,5 s).
- Gom lô `BATCH_SIZE = 8` (0,90 s/lô) đạt thông lượng tối đa 8,89 req/s ($\rho = 0,375$) nhưng thời gian xử lý một lô đã chiếm 0,90 s, làm tăng độ trễ đơn lẻ lên sát ngưỡng 1,5 s.

## Decision

Áp dụng chiến thuật `Schedule Resources` bằng cơ chế **Dynamic Batching** trong thành phần `BatchScheduler` của `LLM Serving Gateway` với cấu hình khởi điểm:

- `MAX_BATCH_SIZE = 4`
- `MAX_WAIT_TIME = 50 ms` (chờ tối đa 50 ms sau yêu cầu đầu tiên nếu lô chưa đủ 4; khi hàng đợi đã có sẵn >= 4 yêu cầu trong lúc GPU đang bận, lập tức gom lô 4 mà không chờ thêm).
- `MAX_QUEUE_SIZE = 64` (chiến thuật `Bound Queue Sizes`: từ chối sớm bằng mã `503 Service Unavailable` hoặc chuyển chế độ suy giảm khi hàng đợi chạm trần, tránh treo bộ nhớ).
- Bật chế độ **SSE Streaming** để trả ngay token đầu tiên cho bác sĩ nhằm tối ưu trực tiếp chỉ số TTFT.

## Alternatives Considered

1. **Không gom lô (`BATCH_SIZE = 1`, xử lý tuần tự 1-1):**
   - *Lý do loại bỏ:* Thông lượng tối đa 2,50 req/s nhỏ hơn tải đến giờ cao điểm 3,33 req/s ($\rho = 1,33 > 1$), gây tồn đọng hàng đợi không giới hạn và phá vỡ hoàn toàn cam kết `QA01`.
2. **Gom lô lớn (`BATCH_SIZE = 8`, `MAX_WAIT_TIME = 50 ms` hoặc `500 ms`):**
   - *Lý do loại bỏ:* Nếu giữ `MAX_WAIT_TIME = 50 ms`, tải thực tế hiếm khi lấp đầy lô 8; còn nếu nâng `MAX_WAIT_TIME` lên 500 ms để gom được lô lớn hơn thì tổng độ trễ cơ sở ($0,90 + 0,50 + 0,15 = 1,55\text{ s}$) vượt ngay ngưỡng 1,5 giây của `QA01`. Ngoài ra, lô 8 yêu cầu đồng thời làm tăng mạnh dung lượng KV-cache trên 24GB VRAM, tăng nguy cơ tràn bộ nhớ GPU (CUDA OOM).
3. **Mua thêm GPU thứ hai để chạy song song không cần gom lô:**
   - *Lý do loại bỏ:* Chi phí mua thêm phần cứng GPU, nâng cấp nguồn và tản nhiệt cho máy chủ nội bộ làm vượt hoặc bào mòn nghiêm trọng ngân sách 15.000 USD (`BC01`) và kéo dài tiến độ mua sắm vượt mốc 4 tháng (`BC02`).

## Consequences

### Hệ quả tích cực

- Giải quyết triệt để điểm nghẽn quá tải của `B = 1`, hạ hệ số sử dụng GPU xuống mức an toàn 50% ở tải đỉnh 100 bác sĩ.
- Giữ độ trễ TTFT trung bình dưới 1,0 giây (thỏa mãn `QA01 < 1,5 s`) mà không phát sinh thêm chi phí phần cứng (`BC01`).
- Kết hợp `Bound Queue Sizes` bảo vệ máy chủ trước các đợt tăng tải bất thường.

### Hệ quả tiêu cực và rủi ro (phân tích bổ sung)

- **Ảnh hưởng của yêu cầu có độ dài ngữ cảnh không đồng đều (Padding Overhead / Head-of-line blocking):** Nếu trong cùng một lô 4 yêu cầu có 3 câu hỏi RAG ngắn và 1 yêu cầu tóm tắt bệnh án rất dài (nhiều trang PDF), cả 3 câu hỏi ngắn có thể phải chờ bước prefill nặng của yêu cầu dài, làm tăng độ trễ p95 bất ngờ.
- **Tăng độ phức tạp lập lịch và giám sát:** Cần theo dõi liên tục hai chỉ số `avg_batch_size` và `queue_wait_ms` trên `MetricsExporter` vì nếu lưu lượng giảm xuống ban đêm, thời gian chờ `50 ms` vẫn cộng thêm nhẹ vào mỗi yêu cầu đơn lẻ.

### Việc cần làm tiếp theo

- Tách hai hàng đợi ưu tiên (hoặc hai hàng đợi riêng trong `RequestRouter`) cho luồng hỏi đáp ngắn (RAG) và luồng tóm tắt bệnh án dài để giảm hiện tượng head-of-line blocking.
- Hiệu chỉnh thực nghiệm `MAX_WAIT_TIME` trong dải 50–80 ms trong giai đoạn kiểm thử tải lâm sàng tháng thứ 3.
