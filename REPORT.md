# Həftə 1 — Hesabat

**Ad, soyad:** Məryəm Əhmədova · **Tələbə ID:** 2026201183 · **Qrup:** M656a4

Bütün ölçmələr mənim kompüterimdə (MacBook Pro, `.venv`) aparılıb. Hər müddət 3 ölçmənin ortasıdır.

## Data
`sales_2026201183.csv`: **47,74 MB**, **1 168 177 sətir** (başlıqsız). Mənbə: `python src/step2_info.py`.
Sütunlar: `id, category, store, amount, sold_at`.

## Generatorla emal (addım 3)
Kateqoriya × mağaza üzrə **24 qrup** (6 kateqoriya × 4 mağaza), ümumi məbləğ **38 654 729,94**.
Müddət: 7,61 s. Maksimum yaddaş (tracemalloc): **0,07 MB**. Səbəbi: 47,74 MB-lıq fayl `yield` ilə sətir-sətir oxunur, yaddaşda yalnız bir sətir və 24 qrupun cəmi saxlanılır.

## (a) Hansı format ən səmərəlidir?
| Format | Ölçü (MB) | Yazma (s) | Tam oxuma (s) | Yalnız amount (s) |
|---|---|---|---|---|
| CSV (orijinal) | 47,74 | — | 0,465 | 0,310 |
| JSON Lines | 125,95 | 1,399 | 3,611 | 3,191 |
| Parquet snappy | 11,49 | 0,269 | 0,102 | 0,003 |
| Parquet zstd | 7,91 | 0,269 | 0,086 | 0,005 |

Mənim datamda Parquet zstd CSV-dən **6 dəfə** kiçikdir (7,91 MB / 47,74 MB). JSON Lines isə CSV-dən **2,6 dəfə** böyükdür (125,95 MB), çünki hər sətirdə sütun adları təkrarlanır.
Yalnız `amount` sütununun oxunması Parquet-də 0,003–0,005 s, CSV-də 0,310 s çəkir (60–100 dəfə fərq). Səbəbi: Parquet sütunlarla saxlanılır və lazım olmayan sütunlar diskdən oxunmur.
Nəticə: **saxlama üçün Parquet zstd**. Yazma müddəti snappy ilə eynidir (0,269 s), fayl 31% kiçikdir və tam oxunması da daha tezdir (0,086 s / 0,102 s). Snappy yalnız tək sütun oxunmasında 2 ms qabaqdadır.

## Üç üsulun müqayisəsi (addım 5)
| Üsul | Müddət (s) | tracemalloc pik (MB) | Proses pik RSS (MB) |
|---|---|---|---|
| generator | 7,61 | 0,21 | 12,4 |
| pandas_chunks | 2,70 | 44,06 | 214,2 |
| duckdb (UDF) | 1,89 | 31,87 | 181,6 |
| duckdb_naive (TRY_CAST) | 0,16 | 2,49 | 101,1 |

Generator, pandas chunksize və DuckDB eyni nəticəni verdi: fərqli qrup 0, ümumi fərq 0,00, yalnız float yuvarlaqlaşdırma qalığı var.
`TRY_CAST` ilə yazılan sadə DuckDB sorğusu isə 24 qrupun hamısında fərqli məbləğ verdi və ümumi cəmdən **112 134,01** itirdi. Səbəbi: `"12,35"` kimi vergüllü dəyərləri NULL edib atır.
Buna görə DuckDB-də də Python-dakı eyni təmizləmə funksiyasını UDF kimi istifadə etdim.
Generator ən yavaşdır, amma ən az yaddaş işlədir: pandas-dan 17 dəfə az (12,4 / 214,2 MB). DuckDB isə ən tezdir.
Qeyd: tracemalloc DuckDB-nin C++ yaddaşını görmür, buna görə proses pik RSS-i də ölçdüm.

## (b) Vergüllü `store` dəyəri CSV-də necə saxlanılıb?
Məsələn, faylımda `5,avto,"Bakı, Nərimanov",19.64,2026-06-16`. Vergüllü dəyər qoşa dırnaq içindədir (RFC 4180). Bunu generatordakı `csv.writer` avtomatik edir.
`csv` modulu və pandas dırnaq içindəki vergülü ayırıcı saymır, buna görə sütunlar sürüşmür.
Sadə `line.split(",")` istifadə etsəydim, bu sətirlər 5 əvəzinə **6 sütuna** bölünərdi və `amount` yerinə `"19.64"` deyil, `" Nərimanov"` oxunardı.

## (c) Ədədə çevrilməyən sətirlər
| Növ | Say | Nümunə | Qərar |
|---|---|---|---|
| Vergüllü onluq | 3 418 | `'12,35'`, `'63,07'` | vergül nöqtə ilə əvəz edildi, hesaba daxil |
| Boş / N/A | 0 | — | — |
| Çevrilmir | 0 | — | — |

Təsiri: təmizləməsəydim, ümumi məbləğ **112 134,01** az olardı (ümuminin **0,29%-i**) və 24 qrupun hamısı səhv çıxardı.
Məsələn, `kitab / Sumqayıt` qrupu 1 608 712,63 yerinə 1 603 419,42 olardı.
Atılan sətir yoxdur, çünki 3 418 sətrin hamısı düzgün çevrildi.

## Maraqlı məsləhətlər (ən azı 2)
- `wc -l`, `head`, `du -h`: faylı açmadan 1 168 178 sətir və 47,74 MB olduğunu, vergüllü mağazanın dırnaq içində saxlandığını gördüm.
- `pyarrow.parquet.ParquetFile(...).metadata`: Parquet faylım 2 row group-a bölünüb (1 168 177 sətir, 6 sütun). Hər blokda sütunların min/max statistikası saxlanılır.