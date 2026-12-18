"""Addım 5: eyni aqreqasiya üç üsulla — generator, pandas chunksize, DuckDB.

Hər üsul ayrıca prosesdə işləyir ki, yaddaş ölçmələri bir-birinə qarışmasın.
İki yaddaş göstəricisi yazılır:
  * tracemalloc pik — yalnız Python obyektlərini görür (DuckDB-nin C++ yaddaşını görmür!)
  * proses pik RSS — əməliyyat sisteminin gördüyü real yaddaş
İstifadə: python src/step5_three_methods.py data/sales_<ID>.csv
"""
import json
import subprocess
import sys
import time
import tracemalloc
from collections import defaultdict

from common import AMOUNT_COL, CAT_COL, OUT_DIR, STORE_COL, amount_or_none, csv_path

CHUNK = 100_000


def peak_rss_mb():
    try:
        import resource  # Linux / macOS
        r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return r / 1024 / 1024 if sys.platform == "darwin" else r / 1024
    except ImportError:
        try:
            import psutil  # Windows: pip install psutil
            return psutil.Process().memory_info().peak_wset / 1024 / 1024
        except Exception:
            return float("nan")


def run_generator(path):
    from step3_generator import aggregate
    return dict(aggregate(path)[0])


def run_pandas(path):
    import pandas as pd
    totals = defaultdict(float)
    for chunk in pd.read_csv(path, chunksize=CHUNK, dtype={AMOUNT_COL: str},
                             usecols=[CAT_COL, STORE_COL, AMOUNT_COL], keep_default_na=False):
        chunk[AMOUNT_COL] = chunk[AMOUNT_COL].map(amount_or_none)
        part = chunk.dropna(subset=[AMOUNT_COL]).groupby([CAT_COL, STORE_COL])[AMOUNT_COL].sum()
        for key, v in part.items():
            totals[key] += v
    return dict(totals)


def run_duckdb(path, naive=False):
    import duckdb
    con = duckdb.connect()
    if naive:
        # Sadə yol: TRY_CAST. "12,50" və ya "15 AZN" kimi dəyərlər NULL olur və itir.
        sql = f"""SELECT "{CAT_COL}", "{STORE_COL}", SUM(TRY_CAST("{AMOUNT_COL}" AS DOUBLE))
                  FROM read_csv('{path.as_posix()}', all_varchar=true) GROUP BY ALL"""
    else:
        # Düzgün yol: Python-dakı eyni təmizləmə funksiyasını UDF kimi qeydiyyatdan keçiririk.
        con.create_function("clean_amount", amount_or_none, ["VARCHAR"], "DOUBLE",
                            null_handling="special")
        sql = f"""SELECT "{CAT_COL}", "{STORE_COL}", SUM(clean_amount("{AMOUNT_COL}"))
                  FROM read_csv('{path.as_posix()}', all_varchar=true) GROUP BY ALL"""
    return {(c, s): v for c, s, v in con.sql(sql).fetchall() if v is not None}


METHODS = {"generator": run_generator, "pandas_chunks": run_pandas,
           "duckdb": run_duckdb, "duckdb_naive": lambda p: run_duckdb(p, naive=True)}


def child(method, path):
    from pathlib import Path
    tracemalloc.start()
    t0 = time.perf_counter()
    res = METHODS[method](Path(path))
    sec = time.perf_counter() - t0
    peak = tracemalloc.get_traced_memory()[1] / 1024 / 1024
    tracemalloc.stop()
    (OUT_DIR / f"result_{method}.json").write_text(
        json.dumps({f"{c}|||{s}": v for (c, s), v in res.items()}, ensure_ascii=False))
    print(json.dumps({"sec": sec, "tracemalloc_mb": peak, "rss_mb": peak_rss_mb()}))


def compare(a, b, tol=0.01):
    keys = set(a) | set(b)
    diffs = [(k, a.get(k), b.get(k)) for k in keys
             if a.get(k) is None or b.get(k) is None or abs(a[k] - b[k]) > tol]
    return diffs


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--child":
        child(sys.argv[2], sys.argv[3])
        sys.exit()

    path = csv_path()
    stats = {}
    for m in METHODS:
        # Ölçməni 3 dəfə təkrarlayırıq, ortanı götürürük
        runs = []
        for _ in range(3):
            out = subprocess.run([sys.executable, __file__, "--child", m, str(path)],
                                 capture_output=True, text=True, check=True)
            runs.append(json.loads(out.stdout.strip().splitlines()[-1]))
        stats[m] = {k: sum(r[k] for r in runs) / 3 for k in runs[0]}
        print(f"{m:<14} {stats[m]['sec']:>7.2f} s | tracemalloc {stats[m]['tracemalloc_mb']:>8.2f} MB"
              f" | pik RSS {stats[m]['rss_mb']:>8.1f} MB")

    results = {m: json.loads((OUT_DIR / f"result_{m}.json").read_text()) for m in METHODS}
    base = results["generator"]
    print("\nNəticələrin müqayisəsi (generator ilə, tolerans 0.01):")
    for m in METHODS:
        if m == "generator":
            continue
        d = compare(base, results[m])
        total_diff = sum(results[m].values()) - sum(base.values())
        print(f"  {m:<14} fərqli qrup: {len(d):>4} | ümumi məbləğ fərqi: {total_diff:,.2f}")
        for k, a, b in d[:3]:
            print(f"      {k.replace('|||', ' / ')}: generator={a}, {m}={b}")

    lines = ["| Üsul | Müddət (s) | tracemalloc pik (MB) | Proses pik RSS (MB) |", "|---|---|---|---|"]
    for m, s in stats.items():
        lines.append(f"| {m} | {s['sec']:.2f} | {s['tracemalloc_mb']:.2f} | {s['rss_mb']:.1f} |")
    (OUT_DIR / "step5_methods.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n" + "\n".join(lines))
