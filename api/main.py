"""REST API data kependudukan Kabupaten Banjar (FastAPI).

Jalankan:  uvicorn api.main:app --reload
Dokumentasi interaktif: http://localhost:8000/docs
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "processed" / "kependudukan.db"
PROC = ROOT / "data" / "processed"

app = FastAPI(
    title="API Kependudukan Kabupaten Banjar",
    version="1.0.0",
    description="Data agregat kependudukan Kabupaten Banjar Semester II 2025 (sumber: Disdukcapil Kab. Banjar).",
)

URUTAN = {"jumlah", "kecamatan", "rasio_jenis_kelamin", "jiwa_per_kk", "kepala_keluarga"}


def _query(sql: str, params: tuple = ()) -> list[dict]:
    if not DB.exists():
        raise HTTPException(503, "Database belum dibuat. Jalankan: python -m etl.pipeline")
    with sqlite3.connect(DB) as con:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute(sql, params).fetchall()]


@app.get("/", tags=["info"])
def beranda():
    return {"nama": app.title, "dokumentasi": "/docs", "endpoint": ["/ringkasan", "/kecamatan", "/kecamatan/{nama}",
                                                                   "/kelompok-umur", "/pendidikan", "/agama", "/kualitas-data"]}


@app.get("/ringkasan", tags=["kabupaten"])
def ringkasan():
    return json.loads((PROC / "ringkasan.json").read_text())


@app.get("/kecamatan", tags=["kecamatan"])
def daftar_kecamatan(
    urut: str = Query("jumlah", description="Kolom pengurutan: " + ", ".join(sorted(URUTAN))),
    arah: Literal["asc", "desc"] = "desc",
    min_penduduk: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    if urut not in URUTAN:
        raise HTTPException(422, f"urut harus salah satu dari: {', '.join(sorted(URUTAN))}")
    # nama kolom berasal dari daftar putih di atas, bukan dari input mentah
    return _query(
        f"SELECT * FROM kecamatan WHERE jumlah >= ? ORDER BY {urut} {arah.upper()} LIMIT ?",
        (min_penduduk, limit),
    )


@app.get("/kecamatan/{nama}", tags=["kecamatan"])
def detail_kecamatan(nama: str):
    baris = _query("SELECT * FROM kecamatan WHERE LOWER(kecamatan) = LOWER(?)", (nama.replace("-", " "),))
    if not baris:
        raise HTTPException(404, f"Kecamatan '{nama}' tidak ditemukan")
    return baris[0]


@app.get("/kelompok-umur", tags=["kabupaten"])
def kelompok_umur():
    return _query("SELECT * FROM kelompok_umur")


@app.get("/pendidikan", tags=["kabupaten"])
def pendidikan():
    return _query("SELECT * FROM pendidikan")


@app.get("/agama", tags=["kabupaten"])
def agama():
    return _query("SELECT * FROM agama ORDER BY jumlah DESC")


@app.get("/kualitas-data", tags=["info"])
def kualitas_data():
    return json.loads((PROC / "laporan_kualitas.json").read_text())
