-- Contoh kueri analisis. Jalankan:  sqlite3 data/processed/kependudukan.db < sql/analisis.sql

-- 1. Lima kecamatan terpadat beserta porsi kumulatifnya
SELECT kecamatan, jumlah, persen_penduduk,
       SUM(persen_penduduk) OVER (ORDER BY jumlah DESC) AS persen_kumulatif
FROM kecamatan
ORDER BY jumlah DESC
LIMIT 5;

-- 2. Kecamatan dengan ukuran keluarga di atas rata-rata kabupaten
SELECT kecamatan, jiwa_per_kk
FROM kecamatan
WHERE jiwa_per_kk > (SELECT 1.0 * SUM(jumlah) / SUM(kepala_keluarga) FROM kecamatan)
ORDER BY jiwa_per_kk DESC;

-- 3. Kecamatan dengan rasio jenis kelamin paling timpang
SELECT kecamatan, rasio_jenis_kelamin, ROUND(ABS(rasio_jenis_kelamin - 100), 2) AS selisih_dari_seimbang
FROM kecamatan
ORDER BY selisih_dari_seimbang DESC
LIMIT 5;

-- 4. Pengelompokan kecamatan berdasarkan ukuran penduduk
SELECT CASE WHEN jumlah >= 40000 THEN 'Besar (>= 40 rb)'
            WHEN jumlah >= 15000 THEN 'Sedang (15-40 rb)'
            ELSE 'Kecil (< 15 rb)' END AS kelas,
       COUNT(*) AS jumlah_kecamatan,
       SUM(jumlah) AS total_penduduk
FROM kecamatan
GROUP BY kelas
ORDER BY total_penduduk DESC;
