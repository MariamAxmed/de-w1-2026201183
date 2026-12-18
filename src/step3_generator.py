"""Addım 3: pandas olmadan, generator funksiyası ilə sətir-sətir aqreqasiya.

csv modulu (standart kitabxana) dırnaq içindəki vergülləri düzgün oxuyur:
"Baku, 28 May" kimi store dəyəri bir sütun sayılır. line.split(",") belə etməz!
"""
import csv
import json
import time
import tracemalloc
from collections import Counter, defaultdict

from common import AMOUNT_COL, CAT_COL, OUT_DIR, STORE_COL, csv_path, parse_amount, show_table


def read_rows(path):
    """Generator: faylı yaddaşa tam yükləmədən, hər dəfə bir sətir qaytarır."""
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            yield row


def aggregate(path):
    totals = defaultdict(float)
    reasons = Counter()
    bad_examples = defaultdict(list)
    n = 0
    for row in read_rows(path):
        n += 1
        value, reason = parse_amount(row[AMOUNT_COL])
        if reason:
            reasons[reason] += 1
            if len(bad_examples[reason]) < 5:
                bad_examples[reason].append(row[AMOUNT_COL])
        if value is None:
            continue
        totals[(row[CAT_COL], row[STORE_COL])] += value
    return totals, n, reasons, bad_examples


if __name__ == "__main__":
    path = csv_path()
    tracemalloc.start()
    t0 = time.perf_counter()
    totals, n, reasons, examples = aggregate(path)
    elapsed = time.perf_counter() - t0
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    print(f"Data sətri: {n:,}")
    print("Məbləğ sütununun vəziyyəti:")
    for r, c in reasons.most_common():
        print(f"  {r:<12} {c:>8,}   nümunə: {examples[r]}")
    print(f"Müddət: {elapsed:.2f} s | tracemalloc pik: {peak/1024/1024:.2f} MB")
    print("Ən böyük qruplar:")
    show_table(totals)

    # Digər üsullarla müqayisə üçün nəticəni saxlayırıq
    out = {f"{c}|||{s}": v for (c, s), v in totals.items()}
    (OUT_DIR / "result_generator.json").write_text(json.dumps(out, ensure_ascii=False))
    (OUT_DIR / "step3_stats.json").write_text(json.dumps(
        {"rows": n, "reasons": dict(reasons), "examples": examples,
         "seconds": elapsed, "peak_mb": peak / 1024 / 1024}, ensure_ascii=False, indent=2))
