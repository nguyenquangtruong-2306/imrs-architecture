# IMRS Architecture: Intelligent Medical Record System (CMU-SE 403)

Kho tài liệu kiến trúc phần mềm theo phương pháp **Docs-as-code** cho hệ thống **Intelligent Medical Record System (IMRS, Hệ thống Bệnh án Thông minh)**, tổng hợp đầy đủ 7 bài thực hành môn **CMU-SE 403: Kiến trúc và Thiết kế Phần mềm (Tích hợp AI/ML)** tại Trường Đào tạo Quốc tế, Đại học Duy Tân.

- Sinh viên thực hiện: Nguyễn Quang Trường (MSSV: 29212730635)
- Phạm vi hạ tầng ràng buộc: On-premise bệnh viện, 1 GPU NVIDIA RTX 4090 (24GB VRAM), dữ liệu bệnh nhân (PII) không rời mạng nội bộ, ngân sách tối đa 15.000 USD, thời hạn 4 tháng.

## Cấu trúc kho tài liệu

```text
imrs-architecture/
├── README.md                                 # Tổng quan dự án và chỉ mục 7 bài Lab
├── context-pack.md                           # Gói ngữ cảnh tóm tắt từ Lab 1-3 dùng cho Lab 4-7
├── AI_LOG.md                                 # Nhật ký sử dụng AI (21 mục) và bài phản tư tổng kết
├── .markdownlint.jsonc                       # Cấu hình quy tắc kiểm tra Markdown
├── .github/workflows/docs-check.yml          # GitHub Actions kiểm tra Markdown, cấu trúc ADR và lộ API key
├── adr/                                      # Architecture Decision Records (mẫu Michael Nygard)
│   ├── 0001-chon-vector-store.md
│   ├── 0002-co-che-phan-quyen-truy-xuat.md
│   ├── 0003-cau-hinh-dynamic-batching.md
│   ├── 0004-guardrails-cho-he-da-tac-nhan.md
│   └── 0005-chien-luoc-quan-ly-phien-ban-va-rollback-llmops.md
├── lab1/LAB1_REPORT.md                       # Lab 1: Architectural Drivers & 3 kịch bản ASR chuẩn 6 thành phần
├── lab2/LAB2_DIAGRAMS.md                     # Lab 2: C4 Container, 5-Layer View, MVC, Class & Data Model
├── lab3/LAB3_DYNAMIC.md                      # Lab 3: C&C View (RabbitMQ), Sequence Diagram & phân tích độ trễ
├── lab4/LAB4_RAG_DESIGN.md                   # Lab 4: Thiết kế phân hệ RAG, kiểm chứng AI & sơ đồ Mermaid
├── lab5/
│   ├── LAB5_C4_SERVING.md                    # Lab 5: Tactics Mapping, C4 Level 1-3, Deployment, Circuit Breaker
│   └── IMRS_Capacity_Estimation.xlsx         # Bảng tính ước lượng năng lực Dynamic Batching có công thức Excel
├── lab6/LAB6_EVALUATION_REPORT.md            # Lab 6: Đánh giá ATAM rút gọn cho hệ đa tác nhân CAAN & Guardrails
├── lab7/LAB7_DOCSAS_CODE_EVIDENCE.md         # Lab 7: Minh chứng Docs-as-code CI (đỏ -> xanh) & PR #1 review
├── docs/SAD.md                               # Lab 7: Hồ sơ kiến trúc phần mềm (SAD) theo arc42 & LLMOps
├── scripts/                                  # Các script Python kiểm chứng (thư viện chuẩn)
│   ├── rag_demo.py                           # Mô phỏng Rule-Based Embedder, Cosine Similarity & pre-filter (Lab 4)
│   ├── batching_sim.py                       # Mô phỏng Dynamic Batching bằng asyncio (Lab 5)
│   ├── execution_governor.py                 # Mô phỏng máy trạng thái Execution Governor (Lab 6)
│   └── ks_drift_demo.py                      # Minh họa kiểm định Kolmogorov-Smirnov phát hiện Data Drift (Lab 7)
├── exports/                                  # Bản xuất Word tổng hợp đầy đủ 7 bài Lab
└── assets/                                   # Hình ảnh sơ đồ đã kết xuất và ảnh chụp GitHub Actions/PR
```

## Chỉ mục nhanh sản phẩm từng bài Lab

| Bài Lab | Chủ đề trọng tâm | Sản phẩm chính |
| --- | --- | --- |
| Lab 1 | Architectural Drivers & ASR Scenarios | [lab1/LAB1_REPORT.md](lab1/LAB1_REPORT.md), [context-pack.md](context-pack.md) |
| Lab 2 | Static Structural Modeling (PlantUML) | [lab2/LAB2_DIAGRAMS.md](lab2/LAB2_DIAGRAMS.md) |
| Lab 3 | Runtime C&C View & Asynchronous Processing | [lab3/LAB3_DYNAMIC.md](lab3/LAB3_DYNAMIC.md) |
| Lab 4 | AI-Assisted RAG Design & ADRs | [lab4/LAB4_RAG_DESIGN.md](lab4/LAB4_RAG_DESIGN.md), [ADR-0001](adr/0001-chon-vector-store.md), [ADR-0002](adr/0002-co-che-phan-quyen-truy-xuat.md) |
| Lab 5 | C4 Model, LLM Serving & Capacity Estimation | [lab5/LAB5_C4_SERVING.md](lab5/LAB5_C4_SERVING.md), [IMRS_Capacity_Estimation.xlsx](lab5/IMRS_Capacity_Estimation.xlsx), [ADR-0003](adr/0003-cau-hinh-dynamic-batching.md) |
| Lab 6 | ATAM Evaluation (Multi-Agent CAAN) & Guardrails | [lab6/LAB6_EVALUATION_REPORT.md](lab6/LAB6_EVALUATION_REPORT.md), [ADR-0004](adr/0004-guardrails-cho-he-da-tac-nhan.md) |
| Lab 7 | arc42 SAD, LLMOps & Docs-as-code CI | [docs/SAD.md](docs/SAD.md), [AI_LOG.md](AI_LOG.md), [docs-check.yml](.github/workflows/docs-check.yml), [LAB7_DOCSAS_CODE_EVIDENCE.md](lab7/LAB7_DOCSAS_CODE_EVIDENCE.md), [ADR-0005](adr/0005-chien-luoc-quan-ly-phien-ban-va-rollback-llmops.md) |

## Hướng dẫn kiểm tra cục bộ

Chạy bộ kiểm tra tài liệu giống quy trình GitHub Actions:

```bash
npx --yes markdownlint-cli2 "**/*.md"
```

Chạy các script Python kiểm chứng (không yêu cầu cài thư viện ngoài):

```bash
python scripts/rag_demo.py
python scripts/batching_sim.py
python scripts/execution_governor.py
python scripts/ks_drift_demo.py
```
