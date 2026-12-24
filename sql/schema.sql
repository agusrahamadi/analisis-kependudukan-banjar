-- Skema tabel kependudukan. Ditulis dengan SQL standar supaya jalan di SQLite dan PostgreSQL.
CREATE TABLE kecamatan (
    kecamatan            VARCHAR(60) PRIMARY KEY,
    laki_laki            INTEGER NOT NULL CHECK (laki_laki >= 0),
    perempuan            INTEGER NOT NULL CHECK (perempuan >= 0),
    jumlah               INTEGER NOT NULL,
    kepala_keluarga      INTEGER NOT NULL CHECK (kepala_keluarga > 0),
    persen_penduduk      NUMERIC(6,2),
    rasio_jenis_kelamin  NUMERIC(7,2),
    jiwa_per_kk          NUMERIC(5,2),
    peringkat            INTEGER
);
CREATE INDEX idx_kecamatan_jumlah ON kecamatan (jumlah);

CREATE TABLE kelompok_umur (
    kelompok_umur  VARCHAR(10) PRIMARY KEY,
    laki_laki      INTEGER NOT NULL,
    perempuan      INTEGER NOT NULL,
    jumlah         INTEGER NOT NULL,
    persen         NUMERIC(6,2)
);

CREATE TABLE pendidikan (
    pendidikan  VARCHAR(40) PRIMARY KEY,
    laki_laki   INTEGER NOT NULL,
    perempuan   INTEGER NOT NULL,
    jumlah      INTEGER NOT NULL,
    persen      NUMERIC(6,2)
);

CREATE TABLE agama (
    agama      VARCHAR(30) PRIMARY KEY,
    laki_laki  INTEGER NOT NULL,
    perempuan  INTEGER NOT NULL,
    jumlah     INTEGER NOT NULL,
    persen     NUMERIC(7,3)
);
