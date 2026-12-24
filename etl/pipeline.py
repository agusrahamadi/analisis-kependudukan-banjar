"""Pipeline ETL data kependudukan Kabupaten Banjar.

Extract  : baca CSV mentah di data/raw (disalin dari Buku Agregat Kependudukan Disdukcapil).
Validate : cek kolom, nilai negatif, duplikat, dan konsistensi total antartabel.
Transform: hitung indikator (persentase, rasio jenis kelamin, jiwa per KK, rasio ketergantungan).
Load     : simpan ke SQLite (data/processed/kependudukan.db) + CSV olahan + laporan kualitas data.

Jalankan:  python -m etl.pipeline
"""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field, asdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
DB = OUT / "kependudukan.db"
PERIODE = "Semester II 2025"

KOLOM_WAJIB = {
    "kecamatan": ["kecamatan", "laki_laki", "perempuan", "jumlah", "kepala_keluarga"],
    "kelompok_umur": ["kelompok_umur", "laki_laki", "perempuan", "jumlah"],
    "pendidikan": ["pendidikan", "laki_laki", "perempuan"],
    "agama": ["agama", "laki_laki", "perempuan"],
}


@dataclass
class Temuan:
    tabel: str
    jenis: str          # "galat" menghentikan pipeline, "peringatan" hanya dicatat
    pesan: str


@dataclass
class LaporanKualitas:
    periode: str
    temuan: list[Temuan] = field(default_factory=list)

    def tambah(self, tabel: str, jenis: str, pesan: str) -> None:
        self.temuan.append(Temuan(tabel, jenis, pesan))

    @property
    def ada_galat(self) -> bool:
        return any(t.jenis == "galat" for t in self.temuan)


def ribuan(n) -> str:
    """600058 -> '600.058' (pemisah ribuan gaya Indonesia)."""
    return f"{int(n):,}".replace(",", ".")


# ---------------------------------------------------------------- extract
def extract(raw_dir: Path = RAW) -> dict[str, pd.DataFrame]:
    return {nama: pd.read_csv(raw_dir / f"{nama}.csv") for nama in KOLOM_WAJIB}


# ---------------------------------------------------------------- validate
def validate(tabel: dict[str, pd.DataFrame]) -> LaporanKualitas:
    lap = LaporanKualitas(PERIODE)
    for nama, kolom in KOLOM_WAJIB.items():
        df = tabel[nama]
        hilang = [k for k in kolom if k not in df.columns]
        if hilang:
            lap.tambah(nama, "galat", f"kolom hilang: {', '.join(hilang)}")
            continue
        angka = df.select_dtypes("number")
        if angka.isna().any().any():
            lap.tambah(nama, "galat", "ada nilai kosong pada kolom angka")
        if (angka < 0).any().any():
            lap.tambah(nama, "galat", "ada nilai negatif")
        kunci = kolom[0]
        if df[kunci].duplicated().any():
            lap.tambah(nama, "galat", f"ada {kunci} ganda: {df.loc[df[kunci].duplicated(), kunci].tolist()}")
        if "jumlah" in df.columns:
            salah = df[df.laki_laki + df.perempuan != df.jumlah]
            for _, b in salah.iterrows():
                lap.tambah(nama, "galat", f"{b[kunci]}: laki-laki + perempuan tidak sama dengan jumlah")

    if lap.ada_galat:
        return lap

    # total tiap tabel harus sama dengan total penduduk per kecamatan
    acuan = tabel["kecamatan"][["laki_laki", "perempuan"]].sum()
    for nama in ("kelompok_umur", "pendidikan", "agama"):
        tot = tabel[nama][["laki_laki", "perempuan"]].sum()
        for jk in ("laki_laki", "perempuan"):
            selisih = int(tot[jk] - acuan[jk])
            if selisih:
                lap.tambah(
                    nama, "peringatan",
                    f"total {jk.replace('_', '-')} {ribuan(tot[jk])} berbeda {selisih:+d} jiwa dari total "
                    f"penduduk {ribuan(acuan[jk])} (selisih ada di dokumen sumber, tidak dikoreksi)",
                )
    return lap


# ---------------------------------------------------------------- transform
def _ringkas_kelompok(df: pd.DataFrame) -> dict:
    awal = df.kelompok_umur.str.extract(r"^(\d+)")[0].astype(int)
    anak = df.loc[awal < 15, "jumlah"].sum()
    lansia = df.loc[awal >= 65, "jumlah"].sum()
    produktif = df.loc[(awal >= 15) & (awal < 65), "jumlah"].sum()
    total = df.jumlah.sum()
    return {
        "usia_0_14": int(anak),
        "usia_15_64": int(produktif),
        "usia_65_plus": int(lansia),
        "persen_usia_produktif": round(produktif / total * 100, 2),
        "rasio_ketergantungan": round((anak + lansia) / produktif * 100, 2),
        "rasio_ketergantungan_anak": round(anak / produktif * 100, 2),
        "rasio_ketergantungan_lansia": round(lansia / produktif * 100, 2),
    }


def transform(tabel: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame | dict]:
    kec = tabel["kecamatan"].copy()
    total = kec.jumlah.sum()
    kec["persen_penduduk"] = (kec.jumlah / total * 100).round(2)
    kec["rasio_jenis_kelamin"] = (kec.laki_laki / kec.perempuan * 100).round(2)
    kec["jiwa_per_kk"] = (kec.jumlah / kec.kepala_keluarga).round(2)
    kec["peringkat"] = kec.jumlah.rank(ascending=False, method="min").astype(int)
    kec = kec.sort_values("peringkat").reset_index(drop=True)

    umur = tabel["kelompok_umur"].copy()
    umur["persen"] = (umur.jumlah / umur.jumlah.sum() * 100).round(2)

    pend = tabel["pendidikan"].copy()
    pend["jumlah"] = pend.laki_laki + pend.perempuan
    pend["persen"] = (pend.jumlah / pend.jumlah.sum() * 100).round(2)

    agm = tabel["agama"].copy()
    agm["jumlah"] = agm.laki_laki + agm.perempuan
    agm["persen"] = (agm.jumlah / agm.jumlah.sum() * 100).round(3)

    lima = kec.head(5)
    ringkasan = {
        "periode": PERIODE,
        "jumlah_kecamatan": int(len(kec)),
        "jumlah_penduduk": int(total),
        "laki_laki": int(kec.laki_laki.sum()),
        "perempuan": int(kec.perempuan.sum()),
        "kepala_keluarga": int(kec.kepala_keluarga.sum()),
        "rasio_jenis_kelamin": round(kec.laki_laki.sum() / kec.perempuan.sum() * 100, 2),
        "jiwa_per_kk": round(total / kec.kepala_keluarga.sum(), 2),
        "kecamatan_terbesar": kec.iloc[0].kecamatan,
        "kecamatan_terkecil": kec.iloc[-1].kecamatan,
        "persen_lima_kecamatan_terbesar": round(lima.jumlah.sum() / total * 100, 2),
        "lima_kecamatan_terbesar": lima.kecamatan.tolist(),
        "persen_pendidikan_tinggi": round(
            pend.loc[pend.pendidikan.str.startswith(("Diploma", "Strata")), "jumlah"].sum() / pend.jumlah.sum() * 100, 2
        ),
        **_ringkas_kelompok(umur),
    }
    return {"kecamatan": kec, "kelompok_umur": umur, "pendidikan": pend, "agama": agm, "ringkasan": ringkasan}


# ---------------------------------------------------------------- load
def load(hasil: dict, lap: LaporanKualitas, out_dir: Path = OUT) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    db = out_dir / "kependudukan.db"
    if db.exists():
        db.unlink()
    schema = (ROOT / "sql" / "schema.sql").read_text()
    with sqlite3.connect(db) as con:
        con.executescript(schema)
        for nama in ("kecamatan", "kelompok_umur", "pendidikan", "agama"):
            hasil[nama].to_sql(nama, con, if_exists="append", index=False)
            hasil[nama].to_csv(out_dir / f"{nama}.csv", index=False)
    (out_dir / "ringkasan.json").write_text(json.dumps(hasil["ringkasan"], indent=2, ensure_ascii=False))
    (out_dir / "laporan_kualitas.json").write_text(
        json.dumps({"periode": lap.periode, "temuan": [asdict(t) for t in lap.temuan]}, indent=2, ensure_ascii=False)
    )
    return db


def run(raw_dir: Path = RAW, out_dir: Path = OUT) -> dict:
    tabel = extract(raw_dir)
    lap = validate(tabel)
    for t in lap.temuan:
        print(f"[{t.jenis.upper()}] {t.tabel}: {t.pesan}")
    if lap.ada_galat:
        raise SystemExit("Pipeline berhenti: ada galat validasi.")
    hasil = transform(tabel)
    db = load(hasil, lap, out_dir)
    print(f"Selesai: {ribuan(hasil['ringkasan']['jumlah_penduduk'])} jiwa, {len(hasil['kecamatan'])} kecamatan -> {db}")
    return hasil


if __name__ == "__main__":
    run()
