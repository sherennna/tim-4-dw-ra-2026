"""Tahap 6: rekonsiliasi seri utama vs pembanding -> data/gold/tabel_rekonsiliasi.csv"""
from __future__ import annotations

from pathlib import Path
import pandas as pd

NASIONAL = Path("data/gold/tabel_nasional_periode_x_seri.csv")
KELUARAN = Path("data/gold/tabel_rekonsiliasi.csv")

KATEGORI = {"definisi berbeda", "metode berbeda", "vintage berbeda",
            "cakupan berbeda", "belum terjelaskan"}
STATUS = {"terdokumentasi", "didukung data", "dugaan"}

KOLOM = ["seri_utama", "pembanding", "periode", "nilai_utama", "nilai_pembanding",
         "selisih", "rasio", "status", "kategori", "status_penjelasan",
         "dasar_kategori", "bukti", "dugaan", "bukti_diperiksa", "proyeksi_pembanding"]

DASAR_CAKUPAN = (
    "Aturan 2 (cakupan). Konstruk sama: insiden kasus baru malaria per 1.000. "
    "Penyebut beda: BPS per 1.000 penduduk (satuan di Silver), pembanding per 1.000 "
    "penduduk berisiko. Beda metode (kasus terlapor vs estimasi yang disesuaikan) "
    "jadi penyebab sekunder.")
DASAR_PATAH = (
    "Aturan 5. Aturan 2 memprediksi rasio pembanding/BPS tetap karena penyebut "
    "konstan, tetapi rasio patah pada 2017.")
DUGAAN_PATAH = (
    "Kelengkapan pelaporan malaria di Indonesia naik sekitar 2016-2017 sehingga "
    "kasus terlapor BPS naik dan faktor penyesuaian underreporting WHO turun; "
    "atau definisi/cakupan seri BPS berubah.")
PERIKSA_PATAH = (
    "Rasio WHO/BPS 4,67 (2016) lalu 2,81 (2017) dan 2,62-3,06 pada 2017-2021. "
    "2016-2017: BPS naik 0,88 ke 0,99 sedangkan WHO turun 4,11 ke 2,78. "
    "Penyebut WHO tetap sepanjang seri (metadata) jadi bukan sumber patahan. ")
BELUM = ("Belum diperiksa: metadata BPS var1393 dan kelengkapan pelaporan "
         "Indonesia di World Malaria Report.")

ATURAN = [
    dict(utama="var1393", banding="MALARIA_EST_INCIDENCE", dari=2010, sampai=2016,
         kategori="cakupan berbeda", status="didukung data", dasar=DASAR_CAKUPAN,
         bukti="Metadata SDG 3.3.3: penyebut WHO = penduduk UN x proporsi berisiko, "
               "proporsi tetap sepanjang seri. Rasio WHO/BPS stabil 4,1-4,7 pada 2010-2016."),
    dict(utama="var1393", banding="MALARIA_EST_INCIDENCE", dari=2017, sampai=2021,
         kategori="belum terjelaskan", status="dugaan", dasar=DASAR_PATAH,
         bukti="Pola data tidak cocok dengan penjelasan penyebut.",
         dugaan=DUGAAN_PATAH, bukti_diperiksa=PERIKSA_PATAH + BELUM),
    dict(utama="var1393", banding="SH.MLR.INCD.P3", dari=2010, sampai=2016,
         kategori="cakupan berbeda", status="didukung data", dasar=DASAR_CAKUPAN,
         bukti="WDI memuat seri WHO; nilainya sama dengan WHO dibulatkan 2 desimal "
               "pada 2010-2018. Rasio pembanding/BPS stabil 4,1-4,7 pada 2010-2016."),
    dict(utama="var1393", banding="SH.MLR.INCD.P3", dari=2017, sampai=2021,
         kategori="belum terjelaskan", status="dugaan", dasar=DASAR_PATAH,
         bukti="Pola data tidak cocok dengan penjelasan penyebut.",
         dugaan=DUGAAN_PATAH,
         bukti_diperiksa=PERIKSA_PATAH +
         "WDI ikut patah pada 2017 sehingga bukan artefak berkas GHO. Dari 2019 WDI "
         "menyimpang dari WHO (1,96 vs 2,84 pada 2019): dugaan rilis WHO berbeda, "
         "belum terbukti. " + BELUM),
    dict(utama="var1435", banding="M_Est_tob_curr_std", dari=0, sampai=9999,
         kategori="definisi berbeda", status="dugaan",
         dasar="Aturan 1 (definisi). WHO: penggunaan tembakau apa pun (rokok, kretek, "
               "tembakau tanpa asap) usia 15+, terstandardisasi usia, hasil model. "
               "BPS var1435: cek apakah hanya merokok.",
         bukti="Definisi WHO dari metadata GHO. Selisih -7,0 sampai -10,0 poin. Arah "
               "beda: BPS 30,08 (2015) ke 28,69 (2020), WHO 37,1 ke 37,8. WHO 2025 "
               "adalah proyeksi."),
    dict(utama="var1480", banding="NCDMORT3070", dari=0, sampai=9999,
         kategori="definisi berbeda", status="terdokumentasi",
         dasar="Aturan 1 (definisi). var1480 prevalensi hipertensi (log-keputusan K-018), "
               "NCDMORT3070 peluang meninggal usia 30-70 dari empat penyakit tidak "
               "menular. Satuan sama-sama persen tetapi konstruk beda.",
         bukti="Definisi WHO dari metadata GHO (SDG 3.4.1). Selisih kecil pada 2013 "
               "(0,5) kebetulan: NCDMORT3070 turun terus (26,2 ke 24,3) sedangkan "
               "var1480 naik-turun (31,7; 25,8; 30,9; 34,1). Titik 2016 var1480 hanya "
               "tingkat nasional (Sirkesnas)."),
]


def _aturan(utama, banding, periode):
    for a in ATURAN:
        if a["utama"] == utama and a["banding"] == banding and a["dari"] <= periode <= a["sampai"]:
            return a
    raise ValueError(f"Tidak ada aturan kategori untuk {utama} vs {banding} {periode}")


def _periode_proyeksi(silver: pd.DataFrame) -> set:
    p = silver[silver["tandai_proyeksi_who"]]
    return set(zip(p["seri_kode"], pd.to_numeric(p["periode"]).astype(int)))


def susun_rekonsiliasi(nasional: pd.DataFrame, silver: pd.DataFrame) -> pd.DataFrame:
    proyeksi = _periode_proyeksi(silver)
    bagian = []
    for utama, banding in dict.fromkeys((a["utama"], a["banding"]) for a in ATURAN):
        d = nasional[["periode", utama, banding]].rename(
            columns={utama: "nilai_utama", banding: "nilai_pembanding"})
        # periode tanpa pasangan tetap tampil; hanya buang periode kosong di keduanya
        d = d[d[["nilai_utama", "nilai_pembanding"]].notna().any(axis=1)].copy()
        ada_u, ada_p = d["nilai_utama"].notna(), d["nilai_pembanding"].notna()
        d.insert(0, "seri_utama", utama)
        d.insert(1, "pembanding", banding)
        d["selisih"] = d["nilai_utama"] - d["nilai_pembanding"]  # utama - pembanding, tidak dibulatkan
        d["rasio"] = (d["nilai_pembanding"] / d["nilai_utama"]).where(ada_u & ada_p).round(3)
        d["status"] = "berpasangan"
        d.loc[ada_u & ~ada_p, "status"] = "hanya_utama"
        d.loc[~ada_u & ada_p, "status"] = "hanya_pembanding"
        for kol in ["kategori", "status_penjelasan", "dasar_kategori", "bukti",
                    "dugaan", "bukti_diperiksa"]:
            d[kol] = None
        for i, r in d[d["status"] == "berpasangan"].iterrows():
            a = _aturan(utama, banding, int(r["periode"]))
            d.at[i, "kategori"] = a["kategori"]
            d.at[i, "status_penjelasan"] = a["status"]
            d.at[i, "dasar_kategori"] = a["dasar"]
            d.at[i, "bukti"] = a.get("bukti")
            d.at[i, "dugaan"] = a.get("dugaan")
            d.at[i, "bukti_diperiksa"] = a.get("bukti_diperiksa")
        d["proyeksi_pembanding"] = [(banding, int(p)) in proyeksi for p in d["periode"]]
        bagian.append(d)
    hasil = pd.concat(bagian, ignore_index=True)[KOLOM]
    _validasi(hasil)
    return hasil


def _validasi(rek: pd.DataFrame) -> None:
    p = rek[rek["status"] == "berpasangan"]
    assert p["kategori"].isin(KATEGORI).all(), "ada baris berpasangan tanpa kategori valid"
    assert p["status_penjelasan"].isin(STATUS).all(), "status penjelasan tidak valid"
    assert p["dasar_kategori"].notna().all() and p["bukti"].notna().all()
    bt = p[p["kategori"] == "belum terjelaskan"]
    assert bt["dugaan"].notna().all() and bt["bukti_diperiksa"].notna().all(), \
        "belum terjelaskan wajib punya dugaan dan bukti_diperiksa"


def ringkas(rek: pd.DataFrame) -> dict:
    p = rek[rek["status"] == "berpasangan"]
    return {"pasangan_rekonsiliasi": int(len(p)),
            "selisih_median": round(float(p["selisih"].median()), 3)}


def jalankan(silver: pd.DataFrame) -> pd.DataFrame:
    nasional = pd.read_csv(NASIONAL)
    rek = susun_rekonsiliasi(nasional, silver)
    KELUARAN.parent.mkdir(parents=True, exist_ok=True)
    rek.to_csv(KELUARAN, index=False)
    r = ringkas(rek)
    print(f"rekonsiliasi: {len(rek)} baris, {r['pasangan_rekonsiliasi']} berpasangan, "
          f"selisih median {r['selisih_median']} -> {KELUARAN}")
    per_kat = rek[rek["status"] == "berpasangan"].groupby("kategori").size()
    print("rekonsiliasi: " + ", ".join(f"{k} {v}" for k, v in per_kat.items()))
    return rek