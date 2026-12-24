"""Dashboard Kependudukan Kabupaten Banjar (Streamlit + Plotly).

Jalankan:  streamlit run dashboard/app.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from etl import pipeline  # noqa: E402

PROC = ROOT / "data" / "processed"
SUMBER = ("https://ppid.banjarkab.go.id/uploads/dokumen/"
          "1779427515_BUKU-AGREGAT-KEPENDUDUKAN-SEMESTER-II-TAHUN-2025.pdf")
NAVY, TEAL, AMBER, ABU = "#16324F", "#0F6E8C", "#E39B2D", "#8A99A8"
LK, PR = "#0F6E8C", "#E39B2D"

st.set_page_config(page_title="Dashboard Kependudukan Kab. Banjar", page_icon="📊", layout="wide")


@st.cache_data
def muat():
    if not (PROC / "kependudukan.db").exists():
        pipeline.run()
    baca = lambda n: pd.read_csv(PROC / f"{n}.csv")  # noqa: E731
    return (baca("kecamatan"), baca("kelompok_umur"), baca("pendidikan"), baca("agama"),
            json.loads((PROC / "ringkasan.json").read_text()),
            json.loads((PROC / "laporan_kualitas.json").read_text()))


kec, umur, pend, agm, R, kualitas = muat()
rb = lambda n: f"{int(round(n)):,}".replace(",", ".")  # noqa: E731
dec = lambda x, d=2: f"{x:.{d}f}".replace(".", ",")  # noqa: E731


def gaya(fig, tinggi=380):
    fig.update_layout(height=tinggi, margin=dict(l=8, r=8, t=36, b=8), paper_bgcolor="white",
                      plot_bgcolor="white", font=dict(family="Inter, Segoe UI, sans-serif", color="#1B2733", size=13),
                      legend=dict(orientation="h", y=1.08, x=0), separators=",.")
    fig.update_xaxes(gridcolor="#E6EBF0", zeroline=False)
    fig.update_yaxes(gridcolor="#E6EBF0", zeroline=False)
    return fig


st.markdown("""
<style>
.block-container{padding-top:1.6rem;max-width:1280px}
.kartu{background:#fff;border:1px solid #E3E8EE;border-radius:12px;padding:14px 16px;min-height:122px}
.kartu .l{font-size:.78rem;color:#5B6B7B;text-transform:uppercase;letter-spacing:.04em}
.kartu .v{font-size:1.6rem;font-weight:700;color:#16324F;line-height:1.25;margin-top:2px}
.kartu .s{font-size:.8rem;color:#5B6B7B}
.temuan{background:#fff;border-left:4px solid #0F6E8C;border-radius:8px;padding:14px 18px;margin:6px 0 4px}
.temuan ul{padding-left:1.1rem;margin:6px 0 0}.temuan li{margin:3px 0}
h3{color:#16324F}
</style>""", unsafe_allow_html=True)

# ---------------------------------------------------------------- kepala
st.markdown(f"## Dashboard Kependudukan Kabupaten Banjar")
st.caption(f"Data agregat {R['periode']} · Sumber: [Buku Agregat Kependudukan, Disdukcapil Kab. Banjar]({SUMBER})")

kartu = [
    ("Jumlah penduduk", rb(R["jumlah_penduduk"]), f"{R['jumlah_kecamatan']} kecamatan"),
    ("Kepala keluarga", rb(R["kepala_keluarga"]), f"{dec(R['jiwa_per_kk'])} jiwa per KK"),
    ("Rasio jenis kelamin", dec(R["rasio_jenis_kelamin"], 1), "laki-laki per 100 wanita"),
    ("Usia produktif", dec(R["persen_usia_produktif"], 1) + "%", "penduduk usia 15–64"),
    ("Ketergantungan", dec(R["rasio_ketergantungan"], 1), "per 100 usia produktif"),
    ("Lulusan D1–S3", dec(R["persen_pendidikan_tinggi"], 1) + "%", "dari seluruh penduduk"),
]
for kol, (l, v, s) in zip(st.columns(6), kartu):
    kol.markdown(f'<div class="kartu"><div class="l">{l}</div><div class="v">{v}</div><div class="s">{s}</div></div>',
                 unsafe_allow_html=True)

top = kec.iloc[0]
kk_max = kec.sort_values("jiwa_per_kk", ascending=False).iloc[0]
rjk_max = kec.sort_values("rasio_jenis_kelamin", ascending=False).iloc[0]
kecil = kec[kec.jumlah < 15000]
st.markdown(f"""<div class="temuan"><b>Temuan utama</b><ul>
<li><b>{top.kecamatan}</b> menampung <b>{dec(top.persen_penduduk, 1)}%</b> penduduk, dan 5 kecamatan terbesar
({", ".join(R["lima_kecamatan_terbesar"])}) menampung <b>{dec(R["persen_lima_kecamatan_terbesar"], 1)}%</b>.</li>
<li><b>{len(kecil)} dari {len(kec)}</b> kecamatan berpenduduk di bawah 15 ribu jiwa, totalnya hanya
<b>{dec(kecil.jumlah.sum() / R["jumlah_penduduk"] * 100, 1)}%</b> penduduk.</li>
<li>Rasio jenis kelamin paling timpang di <b>{rjk_max.kecamatan}</b> ({dec(rjk_max.rasio_jenis_kelamin, 1)});
ukuran keluarga terbesar di <b>{kk_max.kecamatan}</b> ({dec(kk_max.jiwa_per_kk)} jiwa per KK).</li>
<li>Rasio ketergantungan <b>{dec(R["rasio_ketergantungan"], 1)}</b>, didominasi anak usia 0–14
({dec(R["rasio_ketergantungan_anak"], 1)}) dibanding lansia ({dec(R["rasio_ketergantungan_lansia"], 1)}).</li>
</ul></div>""", unsafe_allow_html=True)

# ---------------------------------------------------------------- kecamatan
st.markdown("### Perbandingan antarkecamatan")
METRIK = {"Jumlah penduduk": "jumlah", "Kepala keluarga": "kepala_keluarga",
          "Rasio jenis kelamin": "rasio_jenis_kelamin", "Jiwa per KK": "jiwa_per_kk"}
k1, k2 = st.columns([1, 2])
pilih = k1.selectbox("Indikator", list(METRIK))
saring = k2.multiselect("Saring kecamatan", kec.kecamatan.tolist(), placeholder="Semua kecamatan")
kol = METRIK[pilih]
d = (kec[kec.kecamatan.isin(saring)] if saring else kec).sort_values(kol)
rata = (R["jiwa_per_kk"] if kol == "jiwa_per_kk" else R["rasio_jenis_kelamin"] if kol == "rasio_jenis_kelamin"
        else d[kol].mean())

a, b = st.columns([3, 2])
fig = px.bar(d, x=kol, y="kecamatan", orientation="h", text=kol,
             color_discrete_sequence=[TEAL], labels={kol: pilih, "kecamatan": ""})
fig.update_traces(texttemplate="%{text:,.2f}" if kol in ("rasio_jenis_kelamin", "jiwa_per_kk") else "%{text:,}",
                  textposition="outside", cliponaxis=False)
fig.add_vline(x=rata, line_dash="dot", line_color=AMBER,
              annotation_text="Kabupaten" if kol in ("rasio_jenis_kelamin", "jiwa_per_kk") else "Rata-rata",
              annotation_font_color=AMBER)
if kol == "rasio_jenis_kelamin":
    fig.update_xaxes(range=[90, d[kol].max() + 4])
else:
    fig.update_xaxes(range=[0, d[kol].max() * 1.16])
fig.update_xaxes(tickformat=",")
a.plotly_chart(gaya(fig, max(380, 26 * len(d) + 60)), width="stretch")

tm = px.treemap(kec, path=[px.Constant("Kabupaten Banjar"), "kecamatan"], values="jumlah", color="jumlah",
                color_continuous_scale=["#D8EDF3", TEAL, NAVY])
tm.update_traces(root_color="white", pathbar_visible=False, tiling_pad=2, marker=dict(line=dict(color="white", width=2)), texttemplate="<b>%{label}</b><br>%{percentRoot:.1%}", insidetextfont=dict(size=13), hovertemplate="%{label}: %{value:,} jiwa")
tm.update_layout(coloraxis_showscale=False, title=dict(text="Porsi penduduk per kecamatan", font_size=14))
b.plotly_chart(gaya(tm, max(380, 26 * len(d) + 60)), width="stretch")

# ---------------------------------------------------------------- umur & pendidikan
c1, c2 = st.columns(2)
with c1:
    st.markdown("### Piramida penduduk")
    py = go.Figure()
    py.add_bar(y=umur.kelompok_umur, x=-umur.laki_laki, orientation="h", name="Laki-laki", marker_color=LK,
               customdata=umur.laki_laki, hovertemplate="%{y}: %{customdata:,}<extra>Laki-laki</extra>")
    py.add_bar(y=umur.kelompok_umur, x=umur.perempuan, orientation="h", name="Perempuan", marker_color=PR,
               hovertemplate="%{y}: %{x:,}<extra>Perempuan</extra>")
    m = int(umur[["laki_laki", "perempuan"]].max().max() * 1.1)
    tick = [-25000, -15000, -5000, 5000, 15000, 25000]
    py.update_layout(barmode="relative", bargap=0.08)
    py.update_xaxes(range=[-m, m], tickvals=tick, ticktext=[rb(abs(t)) for t in tick])
    st.plotly_chart(gaya(py, 430), width="stretch")
with c2:
    st.markdown("### Pendidikan tertinggi")
    pl = pend.melt(id_vars="pendidikan", value_vars=["laki_laki", "perempuan"], var_name="jk", value_name="jiwa")
    pl["jk"] = pl.jk.map({"laki_laki": "Laki-laki", "perempuan": "Perempuan"})
    pf = px.bar(pl, x="jiwa", y="pendidikan", color="jk", orientation="h", barmode="group",
                color_discrete_map={"Laki-laki": LK, "Perempuan": PR}, labels={"jiwa": "Jiwa", "pendidikan": "", "jk": ""},
                category_orders={"pendidikan": pend.pendidikan.tolist()})
    pf.update_yaxes(autorange="reversed")
    pf.update_xaxes(tickformat=",")
    st.plotly_chart(gaya(pf, 430), width="stretch")

# ---------------------------------------------------------------- tabel
st.markdown("### Tabel data kecamatan")
tampil = kec.rename(columns={"peringkat": "Peringkat", "kecamatan": "Kecamatan", "laki_laki": "Laki-laki",
                             "perempuan": "Perempuan", "jumlah": "Jumlah", "kepala_keluarga": "KK",
                             "persen_penduduk": "% Penduduk", "rasio_jenis_kelamin": "Rasio JK", "jiwa_per_kk": "Jiwa/KK"})
tampil = tampil[["Peringkat", "Kecamatan", "Laki-laki", "Perempuan", "Jumlah", "KK", "% Penduduk", "Rasio JK", "Jiwa/KK"]]
st.dataframe(tampil, hide_index=True, width="stretch",
             column_config={**{k: st.column_config.NumberColumn(format="localized") for k in
                             ["Laki-laki", "Perempuan", "Jumlah", "KK"]},
                            "% Penduduk": st.column_config.ProgressColumn(format="%.2f%%", min_value=0,
                                                                          max_value=float(kec.persen_penduduk.max()))})
st.download_button("Unduh CSV", kec.to_csv(index=False).encode(), "kependudukan_kecamatan_banjar.csv", "text/csv")

with st.expander("Kualitas data & metodologi"):
    if kualitas["temuan"]:
        for t in kualitas["temuan"]:
            st.warning(f"**{t['tabel']}**: {t['pesan']}")
    st.markdown("""
- **Rasio jenis kelamin** = laki-laki ÷ perempuan × 100.
- **Rasio ketergantungan** = (penduduk 0–14 + 65 ke atas) ÷ penduduk 15–64 × 100.
- **Jiwa per KK** = jumlah penduduk ÷ jumlah kepala keluarga.
- Pipeline memvalidasi kolom, nilai kosong/negatif, data ganda, dan kecocokan total antartabel sebelum memuat data.
""")
    st.dataframe(agm.rename(columns={"agama": "Agama", "laki_laki": "Laki-laki", "perempuan": "Perempuan",
                                     "jumlah": "Jumlah", "persen": "%"}), hide_index=True)
