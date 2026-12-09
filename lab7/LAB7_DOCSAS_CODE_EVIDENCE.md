# Lab 7: Minh chứng Docs-as-code, GitHub Actions và Rà soát Pull Request

- **Sinh viên thực hiện:** Nguyễn Quang Trường — MSSV: 29212730635
- **Repository GitHub:** <https://github.com/nguyenquangtruong-2306/imrs-architecture>
- **Pull Request kiểm chứng:** <https://github.com/nguyenquangtruong-2306/imrs-architecture/pull/1>
- **Tệp workflow CI:** [.github/workflows/docs-check.yml](../.github/workflows/docs-check.yml)
- **Cấu hình Markdownlint:** [.markdownlint.jsonc](../.markdownlint.jsonc)

## 1. Cấu trúc quy trình kiểm tra tự động (GitHub Actions)

Workflow `Docs Quality Check` chạy tự động trên môi trường `ubuntu-latest` mỗi khi có thao tác `push` lên `main` hoặc mở/cập nhật `pull_request`, gồm 3 cổng kiểm soát độc lập:

1. **Lint Markdown (`npx --yes markdownlint-cli2 "**/*.md"`):** Rà soát định dạng tiêu đề, bảng, khối mã và danh sách trên toàn bộ tệp `.md` (bỏ qua giới hạn độ dài dòng `MD013` theo `.markdownlint.jsonc`).
2. **Kiểm tra cấu trúc ADR (`adr/*.md`):** Bắt buộc mỗi tệp ADR phải chứa đủ 4 mục chuẩn Michael Nygard (`## Status`, `## Context`, `## Decision`, `## Consequences`). Nếu thiếu bất kỳ mục nào, bước kiểm tra xuất lỗi và trả mã thoát `1`.
3. **Quét lộ khóa bí mật (`sk-[A-Za-z0-9_-]{20,}`):** Rà soát toàn bộ tệp `.md` và `.py` để ngăn tình trạng dán nhầm API key vào tài liệu kiến trúc hoặc script kiểm chứng.

## 2. Minh chứng chạy thử thất bại (Đỏ) và khắc phục thành công (Xanh)

Trên nhánh `docs/adr-0005-llmops-rollback`, tôi tạo bản nháp [ADR-0005](../adr/0005-chien-luoc-quan-ly-phien-ban-va-rollback-llmops.md) (commit `cd6c5a2`) cố ý bỏ trống mục `## Consequences` và mở [Pull Request #1](https://github.com/nguyenquangtruong-2306/imrs-architecture/pull/1).

### 2.1. Trạng thái báo lỗi (Màu đỏ — commit `cd6c5a2`)

Workflow `Docs Quality Check / docs-check` lập tức phát hiện thiếu mục `## Consequences` và đánh dấu `All checks have failed` sau 11 giây:

![GitHub Actions Docs Quality Check Failed Red](../assets/lab7/ci_failed_red.png)

### 2.2. Trạng thái khắc phục thành công (Màu xanh — commit `bf14b5c`)

Sau khi bổ sung đầy đủ mục `## Consequences` (kèm phân tích rủi ro dung lượng RAID-10 và thời gian tải lại VRAM 30–60 giây) và cập nhật liên kết trong `docs/SAD.md` và `README.md`, workflow chạy lại và đạt `All checks have passed` (`Successful in 17s`):

![GitHub Actions Docs Quality Check Passed Green](../assets/lab7/ci_passed_green.png)

## 3. Minh chứng rà soát Pull Request và so sánh với AI Review

Trên [Pull Request #1](https://github.com/nguyenquangtruong-2306/imrs-architecture/pull/1), năm nội dung rà soát trọng điểm đã được ghi nhận, phản hồi và xác nhận trước khi gộp vào `main` (commit `601cca0`):

| STT | Nội dung rà soát trên PR #1 | AI Review có phát hiện không? | Kết quả xử lý |
| --- | --- | --- | --- |
| 1 | Kiểm chứng CI bắt lỗi thiếu `## Consequences` ở `cd6c5a2` và xác nhận `bf14b5c` đạt cấu trúc chuẩn Michael Nygard. | Có (qua CI script) | Đạt `All checks have passed`. |
| 2 | Mâu thuẫn thực tế giữa cam kết rollback `< 2 phút` và thời gian nạp lại tệp trọng số LLM 10–14 GB lên 24GB VRAM (tốn 30–60 giây). | **Không (AI bỏ sót)** | Bổ sung vào `ADR-0005`: chủ động chuyển tạm lưu lượng sang `Fallback LLM Worker` CPU qua `CircuitBreaker` trong lúc tải lại VRAM. |
| 3 | Chưa quy định giới hạn số phiên bản trọng số LLM cũ giữ trên Data Server nội bộ khi giữ song song collection Qdrant 14 ngày. | **Không (AI bỏ sót)** | Bổ sung quy tắc giữ tối đa 2 bản trọng số LLM cũ gần nhất và tự động dọn collection quá 14 ngày. |
| 4 | Đối chiếu thống nhất 12 tên container giữa Lab 2, Lab 4, Lab 5 và mục 5–6 của `docs/SAD.md`, không còn `[CẦN BỔ SUNG]`. | Có (một phần) | Chuẩn hóa đồng bộ tên thành phần và Glossary. |
| 5 | Xác minh Ma trận truy vết `ASR -> ADR -> Thành phần -> Sơ đồ` và tính ẩn danh của bộ Golden Set 120 câu hỏi theo `TC03`. | Có | Đầy đủ liên kết `QA01`–`QA03`, `SAF-01`, `REL-01` -> `ADR-0001`..`0005`. |

![Pull Request #1 Review Comments and Merge](../assets/lab7/pr_review_comments.png)
