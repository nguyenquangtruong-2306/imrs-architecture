# Lab 7: Minh chứng Docs-as-code, GitHub Actions và Rà soát Pull Request

Kho tài liệu được quản lý tại <https://github.com/nguyenquangtruong-2306/imrs-architecture> và quy trình kiểm tra tự động cùng rà soát tài liệu được thực hiện trên Pull Request #1 tại <https://github.com/nguyenquangtruong-2306/imrs-architecture/pull/1>.

## 1. Cấu trúc quy trình kiểm tra tự động (GitHub Actions)

Workflow `Docs Quality Check` (`.github/workflows/docs-check.yml`) chạy tự động trên `ubuntu-latest` mỗi khi đẩy mã lên nhánh `main` hoặc mở `pull_request`, gồm 3 bước kiểm tra:

1. Kiểm tra định dạng Markdown bằng `npx --yes markdownlint-cli2 "**/*.md"` kết hợp cấu hình `.markdownlint.jsonc` (`{ "MD013": false }`).
2. Kiểm tra cấu trúc ADR trong `adr/*.md`, bắt buộc mỗi tệp phải có đủ 4 mục `## Status`, `## Context`, `## Decision` và `## Consequences`; thiếu bất kỳ mục nào sẽ dừng quy trình với mã lỗi `1`.
3. Quét lộ khóa bí mật (`sk-[A-Za-z0-9_-]{20,}`) trên toàn bộ tệp `.md` và `.py` để tránh dán nhầm API key vào tài liệu hoặc script.

## 2. Minh chứng chạy thử thất bại (Đỏ) và khắc phục thành công (Xanh)

Trên nhánh `docs/adr-0005-llmops-rollback`, bản nháp đầu của `ADR-0005` (commit `cd6c5a2`) được tạo thiếu mục `## Consequences` và mở Pull Request #1 để kiểm chứng khả năng bắt lỗi của workflow.

### 2.1. Trạng thái báo lỗi (Màu đỏ, commit `cd6c5a2`)

Workflow `Docs Quality Check / docs-check` phát hiện ngay việc thiếu mục `## Consequences` và báo `All checks have failed` sau 11 giây:

![GitHub Actions Docs Quality Check Failed Red](../assets/lab7/ci_failed_red.png)

### 2.2. Trạng thái khắc phục thành công (Màu xanh, commit `bf14b5c`)

Sau khi bổ sung đầy đủ mục `## Consequences` (kèm phân tích dung lượng đĩa RAID-10 và thời gian tải lại VRAM 30-60 giây) và cập nhật liên kết trong `docs/SAD.md` cùng `README.md`, workflow chạy lại và đạt `All checks have passed` (`Successful in 17s`):

![GitHub Actions Docs Quality Check Passed Green](../assets/lab7/ci_passed_green.png)

## 3. Minh chứng rà soát Pull Request và so sánh với AI Review

Trên Pull Request #1 (<https://github.com/nguyenquangtruong-2306/imrs-architecture/pull/1>), năm bình luận rà soát trọng điểm đã được ghi nhận và xử lý trước khi gộp vào `main` (commit `601cca0`):

| STT | Nội dung rà soát trên PR #1 | AI Review có phát hiện không? | Kết quả xử lý |
| --- | --- | --- | --- |
| 1 | Kiểm chứng CI bắt lỗi thiếu `## Consequences` ở `cd6c5a2` và xác nhận `bf14b5c` đủ cấu trúc chuẩn Michael Nygard. | Có (qua CI script) | Đạt `All checks have passed`. |
| 2 | Mâu thuẫn thực tế giữa cam kết rollback `< 2 phút` và thời gian tải lại trọng số LLM 10-14 GB lên 24GB VRAM (30-60 giây). | **Không (AI bỏ sót)** | Bổ sung vào `ADR-0005`: chuyển tạm lưu lượng sang `Fallback LLM Worker` CPU qua `CircuitBreaker` trong lúc tải lại VRAM. |
| 3 | Chưa quy định giới hạn số phiên bản trọng số LLM cũ lưu trên Data Server nội bộ khi giữ song song collection Qdrant 14 ngày. | **Không (AI bỏ sót)** | Bổ sung quy tắc giữ tối đa 2 bản trọng số LLM cũ gần nhất và dọn tự động collection quá 14 ngày. |
| 4 | Đối chiếu thống nhất 12 tên container giữa Lab 2, Lab 4, Lab 5 và mục 5-6 của `docs/SAD.md`, không còn đánh dấu cần bổ sung. | Có (một phần) | Chuẩn hóa đồng bộ tên thành phần và Glossary. |
| 5 | Xác minh Ma trận truy vết `ASR -> ADR -> Thành phần -> Sơ đồ` và tính ẩn danh của bộ Golden Set 120 câu hỏi theo `TC03`. | Có | Đầy đủ liên kết `QA01`-`QA03`, `SAF-01`, `REL-01` tới `ADR-0001`-`0005`. |

![Pull Request #1 Review Comments and Merge](../assets/lab7/pr_review_comments.png)
