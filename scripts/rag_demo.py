"""
Lab 4 (Mở rộng tùy chọn): Mô phỏng Rule-Based Embedder, chuẩn hóa L2,
Cosine Similarity và lọc phân quyền Pre-filter (chỉ dùng thư viện chuẩn Python).

Môn học: CMU-SE 403 - Kiến trúc và Thiết kế Phần mềm
Sinh viên: Nguyễn Quang Trường (MSSV: 29212730635)
"""

import math
from typing import Dict, List, Tuple

# 5 chiều đặc trưng đại diện cho 5 nhóm thuật ngữ y khoa giả lập:
# [0] tăng huyết áp, [1] đái tháo đường, [2] kháng sinh/nhiễm khuẩn,
# [3] liều lượng & chỉ định chuyên sâu, [4] hướng dẫn chăm sóc tại nhà
FEATURE_KEYWORDS: List[Tuple[str, List[str]]] = [
    ("tang_huyet_ap", ["huyet ap", "tang huyet ap", "tim mach", "amlodipine", "losartan"]),
    ("dai_thao_duong", ["duong huyet", "dai thao duong", "metformin", "insulin", "hba1c"]),
    ("khang_sinh", ["khang sinh", "nhiem khuan", "viem phoi", "amoxicillin", "ceftriaxone"]),
    ("chi_dinh_chuyen_sau", ["phac do", "lieu", "tiem tinh mach", "chong chi dinh", "mg/kg"]),
    ("cham_soc_tai_nha", ["an uong", "tap the duc", "tai kham", "theo doi tai nha", "uong thuoc"]),
]

SAMPLE_DOCS: List[Dict[str, str]] = [
    {
        "doc_id": "DOC-001",
        "title": "Phac do dieu tri Tang huyet ap cap cuu (Noi khoa)",
        "allowed_role": "doctor",
        "content": (
            "Phac do xu tri tang huyet ap cap cuu: danh gia ton thuong co quan dich, "
            "lieu amlodipine hoac losartan theo chi dinh chuyen sau, tranh ha huyet ap qua nhanh "
            "va kiem tra chong chi dinh tim mach."
        ),
    },
    {
        "doc_id": "DOC-002",
        "title": "Phac do su dung Khang sinh dieu tri Viem phoi benh vien",
        "allowed_role": "doctor",
        "content": (
            "Phac do khang sinh cho viem phoi nhiem khuan nang: ceftriaxone tiem tinh mach "
            "theo lieu mg/kg can nang, danh gia dap ung lam sang sau 48 gio va chong chi dinh di ung."
        ),
    },
    {
        "doc_id": "DOC-003",
        "title": "Phac do kiem soat Dai thao duong type 2 cho bac si",
        "allowed_role": "doctor",
        "content": (
            "Phac do dai thao duong type 2: khoi tri metformin, theo doi hba1c va duong huyet doi, "
            "can nhac phoi hop insulin khi khong dat muc tieu, kiem tra chong chi dinh suy than."
        ),
    },
    {
        "doc_id": "DOC-004",
        "title": "Huong dan theo doi Huyet ap tai nha danh cho benh nhan",
        "allowed_role": "patient",
        "content": (
            "Nguoi bi tang huyet ap can do huyet ap moi sang, giam muoi trong an uong, "
            "tap the duc nhe nhang, uong thuoc deu dan va den tai kham dung hen."
        ),
    },
    {
        "doc_id": "DOC-005",
        "title": "Huong dan che do an va theo doi Duong huyet cho benh nhan",
        "allowed_role": "patient",
        "content": (
            "Benh nhan dai thao duong nen chia nho bua an uong, kiem tra duong huyet tai nha, "
            "tap the duc 30 phut moi ngay, uong thuoc theo don va tai kham dinh ky."
        ),
    },
]


def l2_normalize(vec: List[float]) -> List[float]:
    norm = math.sqrt(sum(x * x for x in vec))
    if norm == 0.0:
        return [0.0 for _ in vec]
    return [x / norm for x in vec]


def rule_based_embed(text: str) -> List[float]:
    lowered = text.lower()
    raw_counts: List[float] = []
    for _, keywords in FEATURE_KEYWORDS:
        score = sum(lowered.count(kw) for kw in keywords)
        raw_counts.append(float(score))
    return l2_normalize(raw_counts)


def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def resolve_allowed_roles(user_role: str) -> List[str]:
    if user_role == "doctor":
        return ["doctor", "patient"]
    return ["patient"]


def search_rag(
    query: str,
    user_role: str,
    indexed_docs: List[Tuple[Dict[str, str], List[float]]],
    top_k: int = 2,
    min_score: float = 0.1,
) -> List[Tuple[Dict[str, str], float]]:
    allowed = set(resolve_allowed_roles(user_role))
    q_vec = rule_based_embed(query)

    # Pre-filter theo allowed_role truoc khi tinh diem tương dong
    candidates = [(doc, vec) for doc, vec in indexed_docs if doc["allowed_role"] in allowed]
    scored = []
    for doc, vec in candidates:
        sim = cosine_similarity(q_vec, vec)
        if sim >= min_score:
            scored.append((doc, sim))

    scored.sort(key=lambda item: item[1], reverse=True)
    return scored[:top_k]


def main() -> None:
    indexed = [(doc, rule_based_embed(doc["content"])) for doc in SAMPLE_DOCS]

    test_cases = [
        ("doctor", "Phac do khang sinh tiem tinh mach dieu tri viem phoi va lieu mg/kg?"),
        ("patient", "Phac do khang sinh tiem tinh mach dieu tri viem phoi va lieu mg/kg?"),
        ("patient", "Cach an uong va theo doi duong huyet tai nha cho nguoi dai thao duong?"),
    ]

    print("=== KIEM CHUNG RAG RULE-BASED EMBEDDER & PRE-FILTER (IMRS - LAB 4) ===\n")
    for idx, (role, question) in enumerate(test_cases, start=1):
        print(f"Cau hoi #{idx} [Vai tro server-side: {role}]: {question}")
        results = search_rag(question, role, indexed, top_k=2)
        if not results:
            print("  -> Khong tim thay tai lieu phu hop trong pham vi quyen truy cap (tu choi an toan).")
        else:
            for doc, score in results:
                print(
                    f"  -> {doc['doc_id']} | role={doc['allowed_role']} | "
                    f"cosine={score:.4f} | {doc['title']}"
                )
        print()


if __name__ == "__main__":
    main()
