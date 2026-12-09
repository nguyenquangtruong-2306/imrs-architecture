# ADR-0003: Cấu hình Dynamic Batching cho LLM Serving Gateway trên 1 GPU RTX 4090

## Status

Accepted (2026-12-09)

## Context

Hệ thống IMRS chạy trên cụm máy chủ nội bộ chỉ có sẵn **1 GPU NVIDIA RTX 4090 (24GB VRAM)** (`TC02`) và phải phục vụ đồng thời hai tính năng LLM (Trợ lý tra cứu phác đồ RAG và Tóm tắt bệnh án) trong ngân sách 15.000 USD (`BC01`).

Theo kịch bản chất lượng `QA01` (Lab 1), giờ cao điểm có 100 bác sĩ truy cập đồng thời (ước lượng trung bình 1 câu hỏi mỗi 30 giây, tức tải đến $\lambda = 3,33\text{ req/s}$) và thời gian bắt đầu phản hồi TTFT phải dưới 1,5 giây. Kết quả tính toán từ `lab5/IMRS_Capacity_Estimation.xlsx` cho thấy xử lý đơn lẻ (`BATCH_SIZE = 1`, 0,40 s/lô) chỉ đạt thông lượng 2,50 req/s ($\rho = 1,33 > 1$) nên chắc chắn quá tải. Gom lô 4 (`0,60 s/lô`) đạt thông lượng 6,67 req/s ($\rho = 0,50$) với độ trễ cơ sở khoảng 0,80 s; còn gom lô 8 (`0,90 s/lô`) đạt 8,89 req/s ($\rho = 0,375$) nhưng thời gian chạy một lô đã chiếm 0,90 s.

## Decision

Áp dụng chiến thuật `Schedule Resources` bằng **Dynamic Batching** trong `BatchScheduler` của `LLM Serving Gateway` với cấu hình khởi điểm: `MAX_BATCH_SIZE = 4`, `MAX_WAIT_TIME = 50 ms` (nếu hàng đợi đã có sẵn từ 4 yêu cầu trở lên trong lúc GPU bận thì lập tức gom lô 4 mà không chờ thêm), `MAX_QUEUE_SIZE = 64` (chiến thuật `Bound Queue Sizes` để trả `503` sớm khi quá tải thay vì làm treo RAM) và bật **SSE Streaming** để gửi ngay token đầu tiên cho bác sĩ.

## Alternatives Considered

1. **Không gom lô (`BATCH_SIZE = 1`, xử lý tuần tự 1-1):** Loại bỏ vì thông lượng tối đa 2,50 req/s thấp hơn tải đến giờ cao điểm 3,33 req/s ($\rho = 1,33 > 1$), hàng đợi tăng vô hạn và phá vỡ yêu cầu `QA01`.
2. **Gom lô lớn (`BATCH_SIZE = 8`, `MAX_WAIT_TIME = 50 ms` hoặc `500 ms`):** Loại bỏ vì ở mức chờ 50 ms, tải thực tế hiếm khi gom đủ 8 yêu cầu; còn nếu nâng thời gian chờ lên 500 ms thì độ trễ trung bình vượt ngưỡng 1,5 giây (1,85 s trong mô phỏng `asyncio`). Ngoài ra, chạy đồng thời 8 ngữ cảnh trên 24GB VRAM làm tăng nhanh dung lượng KV-cache và nguy cơ tràn bộ nhớ GPU (CUDA OOM).
3. **Mua thêm GPU thứ hai để chạy song song không cần gom lô:** Loại bỏ vì chi phí phần cứng, nguồn và tản nhiệt ảnh hưởng mạnh tới trần ngân sách 15.000 USD (`BC01`) và thời gian mua sắm khó đảm bảo mốc 4 tháng (`BC02`).

## Consequences

### Hệ quả tích cực

- Khắc phục được tình trạng quá tải của `B = 1`, đưa hệ số sử dụng GPU ở tải đỉnh 100 bác sĩ xuống mức 50%.
- Giữ độ trễ trung bình dưới 1,5 giây (`QA01`) mà không phát sinh chi phí mua thêm phần cứng (`BC01`).
- Giới hạn hàng đợi `MAX_QUEUE_SIZE = 64` giúp bảo vệ bộ nhớ máy chủ khi tải tăng đột biến.

### Hệ quả tiêu cực và rủi ro

- Dễ xảy ra hiện tượng chắn đầu hàng (head-of-line blocking) khi trộn chung các yêu cầu có độ dài khác nhau: nếu một lô 4 gồm 3 câu hỏi RAG ngắn và 1 yêu cầu tóm tắt bệnh án dài nhiều trang, 3 câu hỏi ngắn phải chờ bước prefill nặng của yêu cầu dài, làm tăng độ trễ p95.
- Hệ thống lập lịch và giám sát phức tạp hơn; vào khung giờ ít người dùng (như ca trực đêm), cửa sổ `50 ms` vẫn cộng thêm một độ trễ nhỏ vào từng yêu cầu đơn lẻ.

### Việc cần làm tiếp theo

- Tách riêng hai hàng đợi trong `RequestRouter` cho luồng hỏi đáp ngắn (RAG) và luồng tóm tắt bệnh án dài để giảm ảnh hưởng head-of-line blocking.
- Hiệu chỉnh thực tế `MAX_WAIT_TIME` trong khoảng 50-80 ms trong đợt kiểm thử tải lâm sàng tháng thứ 3.
