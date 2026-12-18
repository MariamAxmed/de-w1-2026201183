"""Bütün addımlar üçün ortaq ayarlar və məbləğ təmizləmə funksiyası.

Sütun adları sizin generatorunuzun yaratdığı başlıqdan fərqlidirsə,
aşağıdakı CAT_COL / STORE_COL / AMOUNT_COL dəyərlərini dəyişin
(başlığa baxmaq üçün: head -1 data/sales_<ID>.csv).
"""
import re
import sys
from pathlib import Path

CAT_COL = "category"
STORE_COL = "store"
AMOUNT_COL = "amount"

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_DIR = ROOT / "output"
OUT_DIR.mkdir(exist_ok=True)


def csv_path() -> Path:
    """CSV faylının yolu: ilk arqument, yoxsa data/ qovluğundakı yeganə sales_*.csv."""
    if len(sys.argv) > 1:
        return Path(sys.argv[1])
    files = sorted(DATA_DIR.glob("sales_*.csv"))
    if len(files) != 1:
        sys.exit("CSV faylını arqument kimi verin: python src/xxx.py data/sales_<ID>.csv")
    return files[0]


_CURRENCY = re.compile(r"(AZN|USD|EUR|₼|\$|€|manat)", re.IGNORECASE)


def parse_amount(raw):
    """Mətn məbləği float-a çevirir.

    Qaytarır: (dəyər, səbəb). Uğurlu olanda səbəb None-dur.
    Uğursuz olanda dəyər None, səbəb isə xətanın növüdür (hesabat üçün).
    Qərar: təmizlənə bilən formatları (valyuta, boşluq, '12,50' kimi vergüllü onluq,
    '1,234.50' kimi minlik ayırıcı) çeviririk; qalanlarını atıb sayırıq.
    """
    if raw is None:
        return None, "missing"
    s = str(raw).strip()
    if s == "" or s.lower() in {"na", "n/a", "nan", "null", "none", "-", "?"}:
        return None, "empty/NA"
    try:
        return float(s), None
    except ValueError:
        pass
    t = _CURRENCY.sub("", s).replace(" ", "").replace("\u00a0", "")
    if "," in t and "." in t:          # 1,234.50  -> minlik ayırıcı
        t = t.replace(",", "")
    elif t.count(",") == 1:             # 12,50     -> vergüllü onluq
        t = t.replace(",", ".")
    try:
        return float(t), "cleaned"
    except ValueError:
        return None, "unparseable"


def amount_or_none(raw):
    """pandas/DuckDB üçün: yalnız dəyəri qaytarır (eyni məntiq)."""
    return parse_amount(raw)[0]


def show_table(result: dict, top: int = 10):
    """{(category, store): sum} lüğətini oxunaqlı çap edir."""
    items = sorted(result.items(), key=lambda kv: -kv[1])
    for (c, st), v in items[:top]:
        print(f"  {c:<20} {st:<35} {v:>15,.2f}")
    print(f"  ... cəmi {len(result)} qrup, ümumi məbləğ = {sum(result.values()):,.2f}")
