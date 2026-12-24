# Analisis Kependudukan Kabupaten Banjar

Pipeline data, REST API, dan dashboard interaktif untuk data agregat kependudukan **Kabupaten Banjar Semester II 2025**, bersumber dari Buku Agregat Kependudukan Dinas Kependudukan dan Pencatatan Sipil Kabupaten Banjar.

**Demo langsung: https://kependudukan-banjar.streamlit.app**

![Dashboard](docs/dashboard.jpg)

## Temuan utama

| Indikator | Nilai |
|---|---|
| Jumlah penduduk | 600.058 jiwa di 20 kecamatan |
| Kepala keluarga | 207.143 (rata-rata 2,90 jiwa per KK) |
| Rasio jenis kelamin | 102,0 laki-laki per 100 perempuan |
| Penduduk usia produktif (15–64) | 70,3% |
| Rasio ketergantungan | 42,3 (anak 33,3 · lansia 9,1) |
| Lulusan Diploma–S3 | 5,0% dari seluruh penduduk |

- **Penduduk sangat terpusat.** Martapura menampung 21,9% penduduk. Lima kecamatan terbesar (Martapura, Sungai Tabuk, Gambut, Kertak Hanyar, Karang Intan) menampung 54,3%.
- **7 dari 20 kecamatan** berpenduduk di bawah 15 ribu jiwa, totalnya hanya 11,8% penduduk.
- Rasio jenis kelamin paling timpang di **Paramasan** (111,7). Ukuran keluarga terbesar di **Sambung Makmur** (3,18 jiwa per KK).
- Beban ketergantungan didominasi **anak usia 0–14**, bukan lansia, jadi kebutuhan layanan pendidikan dasar dan kesehatan anak masih besar.
- **Kualitas data:** total penduduk laki-laki pada tabel pendidikan di dokumen sumber 3 jiwa lebih sedikit dari total penduduk (302.991 vs 302.994). Pipeline mencatat selisih ini di laporan kualitas data dan tidak mengoreksinya diam-diam.

## Arsitektur

```
data/raw/*.csv ──► etl/pipeline.py ──► data/processed/kependudukan.db (SQLite)
  (sumber resmi)    extract → validate         ├──► api/main.py        (FastAPI, REST)
                    → transform → load         └──► dashboard/app.py   (Streamlit + Plotly)
                         └──► laporan_kualitas.json
```

| Folder | Isi |
|---|---|
| `data/raw/` | CSV salinan tabel dari dokumen sumber, beserta `SUMBER.md` |
| `etl/` | Pipeline ETL dengan pandas: validasi kolom, nilai kosong/negatif, data ganda, dan kecocokan total antartabel |
| `sql/` | `schema.sql` (SQL standar, jalan di SQLite dan PostgreSQL) dan `analisis.sql` (contoh kueri window function, subquery, CASE) |
| `api/` | REST API FastAPI dengan dokumentasi otomatis di `/docs` |
| `dashboard/` | Dashboard Streamlit: indikator utama, temuan otomatis, perbandingan antarkecamatan, piramida penduduk, pendidikan, tabel, unduh CSV |
| `tests/` | Uji pytest untuk pipeline, validasi data rusak, dan API |

## Menjalankan

```bash
pip install -r requirements.txt
python -m etl.pipeline                 # bangun database + laporan kualitas
streamlit run dashboard/app.py         # dashboard  -> http://localhost:8501
uvicorn api.main:app --reload          # REST API   -> http://localhost:8000/docs
pytest                                 # jalankan uji
```

Atau dengan Docker:

```bash
docker compose up --build              # dashboard :8501, API :8000
```

## Endpoint API

| Metode | Endpoint | Keterangan |
|---|---|---|
| GET | `/ringkasan` | Indikator utama kabupaten |
| GET | `/kecamatan?urut=jumlah&arah=desc&min_penduduk=0&limit=20` | Daftar kecamatan, bisa diurutkan dan disaring |
| GET | `/kecamatan/{nama}` | Detail satu kecamatan, misal `/kecamatan/sungai-tabuk` |
| GET | `/kelompok-umur` | Penduduk per kelompok umur 5 tahunan |
| GET | `/pendidikan` | Penduduk per pendidikan tertinggi |
| GET | `/agama` | Penduduk per agama |
| GET | `/kualitas-data` | Hasil validasi data |

## Metodologi

- **Rasio jenis kelamin** = laki-laki ÷ perempuan × 100
- **Rasio ketergantungan** = (penduduk 0–14 + 65 ke atas) ÷ penduduk 15–64 × 100
- **Jiwa per KK** = jumlah penduduk ÷ jumlah kepala keluarga

## Sumber data

Dinas Kependudukan dan Pencatatan Sipil Kabupaten Banjar, *Buku Agregat Kependudukan Semester II Tahun 2025*, dipublikasikan melalui [PPID Kabupaten Banjar](https://ppid.banjarkab.go.id/uploads/dokumen/1779427515_BUKU-AGREGAT-KEPENDUDUKAN-SEMESTER-II-TAHUN-2025.pdf).

---
Dibuat oleh **Muhamad Agus Rahmadi** · [agusrahmadi.com](https://agusrahmadi.com) · [LinkedIn](https://www.linkedin.com/in/muhamad-agus-rahmadi-4155a515b/)
