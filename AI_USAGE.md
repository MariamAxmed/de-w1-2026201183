# Süni intellektdən istifadə

**Alət:** Claude (Anthropic), söhbət interfeysi.

## Harada istifadə etdim
- **Kod (`src/`):** `common.py`, `step2_info.py`, `step3_generator.py`, `step4_formats.py` və `step5_three_methods.py` skriptlərinin ilkin versiyasını AI yazdı. AI kodu öz test datası ilə yoxlamışdı, mən isə müəllimin generatoru ilə yaratdığım öz datamda işlətdim.
- **Sənədlər:** `REPORT.md` və `DECISIONS.md` şablonunu AI hazırladı. Sonra mənim terminal çıxışlarımdakı rəqəmlərlə birlikdə doldurduq.
- **Git və mühit:** git əmrlərini, addım-addım commit etməyi, `remote` ünvanını düzəltməyi və virtual mühitdə paket quraşdırma xətasını həll etməyi AI-dan soruşdum.

## Özüm nə etdim
- Virtual mühiti qurdum, `gen_w1.py 2026201183` ilə datanı yaratdım və bütün skriptləri öz kompüterimdə işlətdim.
- Hesabatdakı bütün rəqəmlər (ölçülər, müddətlər, yaddaş, 3 418 vergüllü sətir, 112 134,01 fərq) mənim ölçmələrimdir və ekran görüntülərində görünür.
- Ekran görüntülərini çəkdim, commit-ləri etdim və nəticələri yoxladım.

## Nəyi anladım
- Generator (`yield`) faylı sətir-sətir oxuduğu üçün yaddaş 0,07 MB-da qalır, amma Python döngüsü olduğu üçün yavaşdır.
- `csv` modulu dırnaq içindəki vergülü ayırıcı saymır, ona görə `"Bakı, Nərimanov"` dəyərində sütunlar sürüşmür.
- `parse_amount` vergüllü onluğu (`"12,35"`) nöqtəyə çevirir. Eyni funksiya pandas-da `map`, DuckDB-də isə UDF kimi istifadə olunur, ona görə üç nəticə eynidir.
- `TRY_CAST` bu dəyərləri NULL edir, buna görə sadə DuckDB sorğusu 112 134,01 az nəticə verir.
- Parquet sütunlarla saxlandığı üçün tək sütunun oxunması CSV-dən 60–100 dəfə tezdir.
- tracemalloc yalnız Python yaddaşını ölçür, DuckDB-nin C++ yaddaşını görmür. Buna görə RSS-i də ölçdük.