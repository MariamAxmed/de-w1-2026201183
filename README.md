# de-w1-<ID> — Həftə 1: Mühit, formatlar və böyük fayllar

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt

mkdir data
python gen_w1.py <ID>                # yaranan sales_<ID>.csv faylını data/ qovluğuna köçürün

python src/step2_info.py        data/sales_<ID>.csv
python src/step3_generator.py   data/sales_<ID>.csv
python src/step4_formats.py     data/sales_<ID>.csv
python src/step5_three_methods.py data/sales_<ID>.csv
```

Nəticələr `output/` qovluğuna yazılır (git-ə düşmür).
Sütun adları fərqlidirsə: `src/common.py` → `CAT_COL`, `STORE_COL`, `AMOUNT_COL`.
