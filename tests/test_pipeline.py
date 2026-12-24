import shutil

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from etl import pipeline


@pytest.fixture(scope="module")
def hasil():
    return pipeline.run()


def test_total_penduduk_sesuai_dokumen(hasil):
    r = hasil["ringkasan"]
    assert r["jumlah_penduduk"] == 600_058
    assert r["laki_laki"] + r["perempuan"] == r["jumlah_penduduk"]
    assert r["jumlah_kecamatan"] == 20


def test_persentase_kecamatan_berjumlah_100(hasil):
    assert hasil["kecamatan"].persen_penduduk.sum() == pytest.approx(100, abs=0.05)


def test_rasio_ketergantungan(hasil):
    r = hasil["ringkasan"]
    assert r["usia_0_14"] + r["usia_15_64"] + r["usia_65_plus"] == r["jumlah_penduduk"]
    assert r["rasio_ketergantungan"] == pytest.approx(
        (r["usia_0_14"] + r["usia_65_plus"]) / r["usia_15_64"] * 100, abs=0.01)


def test_selisih_sumber_dicatat_bukan_dikoreksi(hasil):
    lap = pipeline.validate(pipeline.extract())
    assert not lap.ada_galat
    assert any(t.tabel == "pendidikan" and "-3" in t.pesan for t in lap.temuan)


def test_validasi_menolak_data_rusak(tmp_path):
    shutil.copytree(pipeline.RAW, tmp_path / "raw")
    f = tmp_path / "raw" / "kecamatan.csv"
    df = pd.read_csv(f)
    df.loc[0, "jumlah"] += 1          # rusak satu baris
    df.to_csv(f, index=False)
    lap = pipeline.validate(pipeline.extract(tmp_path / "raw"))
    assert lap.ada_galat


def test_api(hasil):
    c = TestClient(__import__("api.main", fromlist=["app"]).app)
    assert c.get("/ringkasan").json()["jumlah_penduduk"] == 600_058
    data = c.get("/kecamatan", params={"limit": 3}).json()
    assert [d["kecamatan"] for d in data] == ["Martapura", "Sungai Tabuk", "Gambut"]
    assert c.get("/kecamatan/sungai-tabuk").json()["jumlah"] == 64_492
    assert c.get("/kecamatan/tidak-ada").status_code == 404
    assert c.get("/kecamatan", params={"urut": "jumlah; DROP TABLE x"}).status_code == 422
