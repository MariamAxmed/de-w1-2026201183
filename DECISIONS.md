# Qərar jurnalı — ID 2026201183

## 1. CSV-ni `csv` modulu ilə oxudum, `split(",")` ilə yox
- **Rədd edilən alternativ:** `line.strip().split(",")`, çünki bu üsul daha sadə və bir az tezdir.
- **Niyə:** `store` sütununda `"Bakı, Nərimanov"` dəyəri var. 3 418 məbləğ də vergüllüdür (`"12,35"`) və dırnaq içində saxlanılıb.
  `split` bu sətirləri artıq sütunlara bölür və sütunlar sürüşür. `csv` modulu isə dırnaqları tanıyır.
  Nəticədə generator pandas və DuckDB ilə tam eyni cəmi verdi (24/24 qrup).

## 2. Vergüllü məbləğləri atmadım, nöqtəyə çevirdim
- **Rədd edilən alternativ:** çevrilməyən sətirləri atmaq (`TRY_CAST` / `errors="coerce"` belə edir).
- **Niyə:** mənim datamda 3 418 sətir (0,29%) yalnız onluq ayırıcısına görə "səhv" idi, dəyərin özü düzgündür.
  Onları atsaydım, ümumi məbləğ 112 134,01 az olardı və 24 qrupun hamısı səhv çıxardı.
  Data səhv deyil, formatı fərqlidir, ona görə düzəltmək atmaqdan doğrudur.

## 3. Saxlama formatı üçün Parquet zstd, snappy deyil
- **Rədd edilən alternativ:** Parquet snappy (Parquet-in default sıxışdırması) və JSON Lines.
- **Niyə:** mənim ölçmələrimdə zstd 7,91 MB, snappy 11,49 MB-dır (31% kiçik). Yazma müddəti eynidir (0,269 s), tam oxuma isə daha tezdir (0,086 və 0,102 s).
  Yalnız `amount` oxunması zstd-də bir az yavaşdır (0,005 və 0,003 s), amma bu fərq millisaniyələrlədir.
  JSON Lines-ı rədd etdim: 125,95 MB-dır, yəni CSV-dən də 2,6 dəfə böyük, oxunması isə 3,6 s çəkir.

## 4. DuckDB-də TRY_CAST əvəzinə Python UDF
- **Rədd edilən alternativ:** `TRY_CAST(amount AS DOUBLE)`. Bu yol 12 dəfə tezdir (0,16 və 1,89 s).
- **Niyə:** TRY_CAST `"12,35"` dəyərini NULL edir və nəticə 112 134,01 az çıxır. Səhv nəticəni tez almağın mənası yoxdur.
  UDF ilə üç üsul eyni funksiyanı (`parse_amount`) istifadə edir və nəticələr tam üst-üstə düşür.
  Alternativ olaraq SQL-də `REPLACE(amount, ',', '.')` yazmaq olardı: bu daha tez olardı, amma təmizləmə məntiqi iki yerdə saxlanılardı.