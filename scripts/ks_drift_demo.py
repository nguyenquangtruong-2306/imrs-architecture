"""
Lab 7 (Mở rộng tùy chọn): Minh họa kiểm định Kolmogorov-Smirnov (2 mẫu) phát hiện
trôi lệch dữ liệu (Data Drift) trên độ dài câu hỏi bác sĩ (tính theo số từ).
Tự động dùng scipy.stats.ks_2samp nếu có cài đặt, hoặc công thức tiệm cận Kolmogorov
thuần Python chuẩn nếu chạy trên máy không cài scipy.

Môn học: CMU-SE 403 - Kiến trúc và Thiết kế Phần mềm
Sinh viên: Nguyễn Quang Trường (MSSV: 29212730635)
"""

import math
import random
import statistics
from typing import List, Tuple


def ks_2samp_pure_python(sample1: List[float], sample2: List[float]) -> Tuple[float, float]:
    """Tính thống kê D và xấp xỉ p-value của kiểm định K-S hai mẫu bằng thư viện chuẩn."""
    s1 = sorted(sample1)
    s2 = sorted(sample2)
    n1, n2 = len(s1), len(s2)
    all_vals = sorted(set(s1 + s2))

    i1 = i2 = 0
    max_diff = 0.0
    for val in all_vals:
        while i1 < n1 and s1[i1] <= val:
            i1 += 1
        while i2 < n2 and s2[i2] <= val:
            i2 += 1
        diff = abs(i1 / n1 - i2 / n2)
        if diff > max_diff:
            max_diff = diff

    en = math.sqrt((n1 * n2) / (n1 + n2))
    lam = (en + 0.12 + 0.11 / en) * max_diff
    # Chuỗi Kolmogorov Q_KS(lambda) = 2 * sum_{k=1..inf} (-1)^(k-1) * exp(-2 k^2 lambda^2)
    p_val = 0.0
    for k in range(1, 101):
        term = ((-1) ** (k - 1)) * math.exp(-2.0 * (k * k) * (lam * lam))
        p_val += term
        if abs(term) < 1e-12:
            break
    p_val = max(0.0, min(1.0, 2.0 * p_val))
    return max_diff, p_val


def run_ks_test(sample1: List[float], sample2: List[float]) -> Tuple[float, float, str]:
    try:
        from scipy.stats import ks_2samp  # type: ignore

        res = ks_2samp(sample1, sample2)
        return float(res.statistic), float(res.pvalue), "scipy.stats.ks_2samp"
    except ImportError:
        stat, pval = ks_2samp_pure_python(sample1, sample2)
        return stat, pval, "pure-python Kolmogorov asymptotic"


def main() -> None:
    rng = random.Random(2026)

    # Giai đoạn tham chiếu (tháng 1 - vận hành bình thường): câu hỏi tra cứu ngắn 12-28 từ
    baseline_lengths = [max(5, int(rng.gauss(18, 4.5))) for _ in range(200)]

    # Giai đoạn A (tuần bình thường): phân phối tương đương giai đoạn tham chiếu
    normal_week_lengths = [max(5, int(rng.gauss(18.5, 4.6))) for _ in range(200)]

    # Giai đoạn B (bùng phát đợt cúm mùa / ca bệnh phối hợp): bác sĩ hỏi câu dài 25-50 từ
    drifted_week_lengths = [max(8, int(rng.gauss(34, 8.0))) for _ in range(200)]

    print("=== KIEM DINH KOLMOGOROV-SMIRNOV PHAT HIEN DATA DRIFT (IMRS - LAB 7) ===\n")
    print(
        f"Tap tham chieu (Baseline, n=200): mean={statistics.mean(baseline_lengths):.2f} tu, "
        f"stdev={statistics.stdev(baseline_lengths):.2f}"
    )

    for label, current in [
        ("Tuan binh thuong (khong drift)", normal_week_lengths),
        ("Tuan dich cum mua (co drift)", drifted_week_lengths),
    ]:
        stat, pval, engine = run_ks_test(baseline_lengths, current)
        status = "PHAT HIEN DRIFT -> CANH BAO LLMOPS" if (pval < 0.05 and stat > 0.15) else "ON DINH (KHONG DRIFT)"
        print(f"\n--- {label} ---")
        print(f"  Mean hien tai = {statistics.mean(current):.2f} tu | Engine: {engine}")
        print(f"  KS statistic D = {stat:.4f} | p-value = {pval:.6e}")
        print(f"  Ket luan (nguong p < 0.05 va D > 0.15): {status}")


if __name__ == "__main__":
    main()
