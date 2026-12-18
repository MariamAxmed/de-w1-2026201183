"""Addım 4: CSV -> JSON Lines, Parquet (snappy), Parquet (zstd).

Hər format üçün ölçülür (3 ölçmənin ortası):
  fayl ölçüsü, yazma müddəti, tam oxunma müddəti, yalnız amount sütununun oxunması.
"""
import statistics
import time

import pandas as pd
import pyarrow.parquet as pq

from common import AMOUNT_COL, OUT_DIR, csv_path, amount_or_none

REPEATS = 3


def timeit(fn):
    times = []
    for _ in range(REPEATS):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    return statistics.mean(times), statistics.stdev(times)


path = csv_path()
# amount-u mətn kimi oxuyuruq, sonra step3-dəki eyni funksiya ilə təmizləyirik.
df = pd.read_csv(path, dtype={AMOUNT_COL: str})
df[AMOUNT_COL + "_raw"] = df[AMOUNT_COL]
df[AMOUNT_COL] = df[AMOUNT_COL].map(amount_or_none).astype("float64")

targets = {
    "CSV (orijinal)": None,
    "JSON Lines": OUT_DIR / "sales.jsonl",
    "Parquet snappy": OUT_DIR / "sales_snappy.parquet",
    "Parquet zstd": OUT_DIR / "sales_zstd.parquet",
}

writers = {
    "JSON Lines": lambda p: df.to_json(p, orient="records", lines=True, force_ascii=False),
    "Parquet snappy": lambda p: df.to_parquet(p, compression="snappy", index=False),
    "Parquet zstd": lambda p: df.to_parquet(p, compression="zstd", index=False),
}

readers_full = {
    "CSV (orijinal)": lambda p: pd.read_csv(p, dtype={AMOUNT_COL: str}),
    "JSON Lines": lambda p: pd.read_json(p, lines=True),
    "Parquet snappy": lambda p: pd.read_parquet(p),
    "Parquet zstd": lambda p: pd.read_parquet(p),
}

readers_amount = {
    # CSV sətir formatıdır: usecols olsa da bütün fayl oxunub parse edilir
    "CSV (orijinal)": lambda p: pd.read_csv(p, usecols=[AMOUNT_COL], dtype=str),
    # JSON Lines-da sütun seçimi yoxdur: hamısını oxuyub sonra seçirik
    "JSON Lines": lambda p: pd.read_json(p, lines=True)[AMOUNT_COL],
    # Parquet sütun formatıdır: yalnız lazımi sütun diskdən oxunur
    "Parquet snappy": lambda p: pq.read_table(p, columns=[AMOUNT_COL]),
    "Parquet zstd": lambda p: pq.read_table(p, columns=[AMOUNT_COL]),
}

rows = []
for name, p in targets.items():
    if p is None:
        p, w = path, (float("nan"), 0.0)
    else:
        w = timeit(lambda: writers[name](p))
    rf = timeit(lambda: readers_full[name](p))
    ra = timeit(lambda: readers_amount[name](p))
    size = p.stat().st_size / 1024 / 1024
    rows.append([name, round(size, 2), round(w[0], 3), round(rf[0], 3), round(ra[0], 3),
                 f"±{w[1]:.3f} / ±{rf[1]:.3f} / ±{ra[1]:.3f}"])
    print(f"{name} hazırdır")

table = pd.DataFrame(rows, columns=["Format", "Ölçü (MB)", "Yazma (s)", "Tam oxuma (s)",
                                    "Yalnız amount (s)", "Std. sapma (y/t/a)"])


def to_markdown(t: pd.DataFrame) -> str:
    head = "| " + " | ".join(t.columns) + " |"
    sep = "|" + "---|" * len(t.columns)
    body = ["| " + " | ".join(str(v) for v in r) + " |" for r in t.itertuples(index=False)]
    return "\n".join([head, sep, *body])


md = to_markdown(table)
print("\n" + md)
(OUT_DIR / "step4_formats.md").write_text(md + "\n", encoding="utf-8")

meta = pq.ParquetFile(targets["Parquet zstd"]).metadata
print(f"\nParquet metadata: {meta.num_rows:,} sətir, {meta.num_row_groups} row group, "
      f"{meta.num_columns} sütun")
