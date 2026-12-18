"""Addım 2: faylın sətir sayı və ölçüsü (MB)."""
from common import csv_path

path = csv_path()
size_mb = path.stat().st_size / 1024 / 1024
with open(path, "rb") as f:
    lines = sum(1 for _ in f)

print(f"Fayl         : {path.name}")
print(f"Ölçü         : {size_mb:.2f} MB")
print(f"Fiziki sətir : {lines:,} (başlıq daxil)")
print("Qeyd: dırnaq içində yeni sətir varsa, data sətri sayı fərqli ola bilər — step3 dəqiq sayı verir.")
