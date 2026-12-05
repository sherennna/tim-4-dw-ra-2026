@"
# Kasus 04 — Penyakit Menular dan Faktor Risiko (SDG 3)

Repositori proyek **Capstone Data Wrangling: Indikator SDG Indonesia dari Banyak Sumber** oleh **Kelompok 4 (Kelas RA 2026)**, Program Studi Sains Data, Institut Teknologi Sumatera (ITERA). Proyek ini membangun *pipeline* pemrosesan data yang dapat direproduksi sepenuhnya dari data mentah (Bronze) hingga tabel panel siap analisis (Gold), penyimpanan basis data relasional (DuckDB SQL), serta rekonsiliasi lintas sumber.

## Pertanyaan yang Dijawab
1. Bagaimana tren dan ketimpangan antarprovinsi pada insidens malaria, prevalensi hipertensi, dan prevalensi merokok di Indonesia?
2. Bagaimana posisi angka provinsi/nasional BPS jika direkonsiliasikan dengan estimasi pembanding internasional dari World Bank (WDI) dan WHO Global Health Observatory (GHO)?
3. Seberapa besar selisih antar-sumber tersebut dipengaruhi oleh perbedaan cakupan populasi (*penduduk* vs *penduduk berisiko*), definisi indikator, dan pergeseran metode/tahun survei?

## Sumber Data
Paket mentah \`k04-penyakit-faktor-risiko.zip\` (16 berkas, *snapshot* 17–20 Oktober 2026, diverifikasi dengan \`sha256\` terhadap \`MANIFEST.csv\`):
* **Seri Utama Provinsi (BPS):**
  * \`var1393\` — Angka Kesakitan Malaria per 1.000 penduduk (2010–2021)
  * \`var1480\` — Prevalensi Tekanan Darah Tinggi / Hipertensi pada penduduk usia ≥18 tahun (2007–2018)
  * \`var1435\` — Persentase Merokok pada penduduk usia ≥15 tahun (2015–2025)
* **Pembanding Nasional (WDI & WHO GHO):**
  * World Bank WDI \`SH.MLR.INCD.P3\` — *Incidence of malaria per 1,000 population at risk* (2000–2024)
  * WHO GHO \`MALARIA_EST_INCIDENCE\` — *Estimated malaria incidence per 1,000 population at risk* (2000–2023)
  * WHO GHO \`NCDMORT3070\` — *Probability of dying between ages 30 and 70 from cardiovascular diseases, cancer, diabetes, or chronic respiratory diseases* (2000–2021)
  * WHO GHO \`M_Est_tob_curr_std\` — *Age-standardized prevalence of current tobacco use among persons aged 15 years and older* (2000–2030, memuat proyeksi 2025 & 2030)

## Alur Pipeline Data
\`Bronze (data/raw/)\` → \`Silver (data/silver/silver.parquet)\` → \`Gold (data/gold/)\` → \`DuckDB SQL (data/db/capstone.duckdb)\` → \`Rekonsiliasi & Validasi\`

1. **Ekstraksi & Lineage (\`src/ekstraksi/\`):** Membaca berkas JSON multi-halaman BPS, CSV WDI, dan CSV WHO GHO, lalu menyematkan kolom \`_berkas_raw\` dan \`_sha256_raw\` secara otomatis.
2. **Pembersihan & Penyeragaman Silver (\`src/silver/\`):** Deduplikasi catatan, penyeragaman kode wilayah 38 provinsi susunan 2025 (\`wilayah_kode = 9999\` untuk Indonesia), normalisasi format periode, serta validasi kontrak skema (\`1.058\` baris, 7 seri).
3. **Transformasi Lapisan Gold (\`src/gold/bangun.py\`):** Membentuk \`panel_provinsi.parquet\` (\`886\` baris untuk 3 seri utama provinsi lengkap dengan penanda status sel) dan \`nasional.parquet\` (\`172\` baris dengan kolom pelacakan \`asal_angka_nasional\`).
4. **Penyimpanan Relasional SQL (\`sql/schema.sql\`, \`src/muat_sql.py\`):** Memuat seluruh tabel Silver dan Gold ke basis data analitik **DuckDB** dengan kunci primer terdefinisi.
5. **Integrasi & Rekonsiliasi Nasional (\`src/gold/rekonsiliasi.py\`):** Menyusun \`rekonsiliasi_nasional.parquet\` dan \`tabel_rekonsiliasi.csv\` (\`87\` baris total; \`33\` baris berpasangan) yang mengklasifikasikan penyebab selisih tanpa menghapus data.
6. **Validasi Lintas Tahap (\`src/validasi/gold.py\`):** Memeriksa keunikan kunci panel, konsistensi satuan per indikator, keterlacakan sel Gold ke Silver, dan validitas kategori rekonsiliasi.

## Temuan Utama
* **Ketimpangan Spasial Malaria:** Beban malaria terkonsentrasi sangat tinggi di kawasan timur Indonesia (terutama Papua dan Papua Barat) dibanding provinsi lainnya, sehingga penanganan *outlier* mempertahankan nilai ekstrem sebagai fakta epidemiologis.
* **Selisih Malaria BPS vs WDI/WHO:** Angka insidens malaria WDI/WHO lebih tinggi dibanding BPS (kategori \`cakupan berbeda\`) karena BPS memakai penyebut *1.000 penduduk total*, sedangkan WDI dan WHO memakai *1.000 penduduk berisiko* (wilayah endemis).
* **Perbedaan Definisi Hipertensi vs PTM WHO:** Indikator BPS \`var1480\` mengukur prevalensi tekanan darah tinggi berbasis survei nasional (dengan titik 2016 hanya tersedia pada tingkat Indonesia), sedangkan \`NCDMORT3070\` WHO mengukur probabilitas kematian dini akibat empat kelompok penyakit tidak menular (kategori \`definisi berbeda\`).
* **Perbandingan Prevalensi Merokok:** Perbedaan angka BPS \`var1435\` dan WHO \`M_Est_tob_curr_std\` disebabkan oleh cakupan seluruh produk tembakau serta pembobotan standardisasi umur (*age-standardized*) pada estimasi WHO.
* **Hasil Rekonsiliasi:** Dari \`87\` baris ringkasan nasional (\`33\` baris berpasangan lintas sumber), selisih median tercatat sebesar \`-3.229\` dengan rincian kategori \`cakupan berbeda\` (14 baris), \`belum terjelaskan\` (10 baris), dan \`definisi berbeda\` (9 baris), serta \`9/9\` aturan validasi Gold lulus.

## Struktur Folder
\`\`\`text
├── data/
│   ├── silver/silver.parquet                # Tabel Silver terstandar (1.058 baris)
│   └── gold/
│       ├── panel_provinsi.parquet           # Panel provinsi Gold (886 baris)
│       ├── nasional.parquet                 # Ringkasan nasional Gold (172 baris)
│       ├── rekonsiliasi_nasional.parquet    # Tabel rekonsiliasi nasional (87 baris)
│       └── tabel_rekonsiliasi.csv           # Ekspor CSV rekonsiliasi nasional
├── docs/
│   └── data-dictionary.md                   # Kamus data lengkap Silver dan Gold
├── reports/
│   ├── tim.md                               # Laporan terpadu Kelompok 4
│   ├── kelengkapan-panel.md                 # Analisis kelengkapan matriks panel
│   └── individu/<nim>.md                    # Laporan kontribusi masing-masing anggota
├── results/<nim>/metrics.json               # Metrik kuantitatif per komponen anggota
├── sql/
│   └── schema.sql                           # DDL DuckDB berkunci primer
├── src/
│   ├── common/                              # Utilitas starter (manifest, skema, hasil)
│   ├── ekstraksi/                           # Pembaca data mentah BPS, WDI, WHO GHO
│   ├── silver/                              # Pembersihan, deduplikasi, dan penyeragaman
│   ├── gold/                                # Pembentukan panel Gold dan rekonsiliasi
│   └── validasi/                            # Aturan validasi skema Silver dan Gold
├── tests/                                   # Pengujian otomatis SQL dan validasi Gold
├── AI_LOG.md                                # Log penggunaan asisten AI secara transparan
├── log-keputusan.csv                        # Catatan keputusan wrangling dan dampaknya
├── pipeline.py                              # Orkestrator satu perintah dari mentah ke Gold
├── requirements.txt                         # Daftar dependensi Python
└── unduh_data.py                            # Pengunduh paket data mentah terverifikasi sha256
\`\`\`

## Anggota Tim (Kelompok 4)
| Nama | NIM | Peran |
| :--- | :--- | :--- |
| **DJOFY PRIANDA BANU** | \`124450117\` | Koordinator · Validasi dan dokumentasi |
| **SHERENA FLORENCIA** | \`124450023\` | Penjaga Data & Evaluasi · Ekstraksi, profil, dan pembersihan |
| **JACINDA KESYA ALVARA** | \`124450027\` | Integrator · Transformasi dan panel Gold |
| **TALITHA JUSTINE** | \`124450076\` | Analis Utama · Integrasi, penyimpanan SQL, dan rekonsiliasi |
| **JIHAN PUTRI YANI** | \`121450161\` | Reproduksi & Demo · Profil, pembersihan, dan uji reproduksi |

## Dokumentasi & Laporan
* [Laporan Utama Tim (\`reports/tim.md\`)](reports/tim.md)
* [Analisis Kelengkapan Panel (\`reports/kelengkapan-panel.md\`)](reports/kelengkapan-panel.md)
* [Kamus Data Silver & Gold (\`docs/data-dictionary.md\`)](docs/data-dictionary.md)
* [Log Keputusan Wrangling (\`log-keputusan.csv\`)](log-keputusan.csv)
* [Log Penggunaan AI (\`AI_LOG.md\`)](AI_LOG.md)

## Cara menjalankan ulang
\`\`\`bash
git clone https://github.com/sherennna/tim-4-dw-ra-2026.git && cd tim-4-dw-ra-2026
python -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python unduh_data.py --kasus 4
python pipeline.py
python -m src.common.skema data/silver/silver.parquet
\`\`\`

## Lisensi
Kode sumber menggunakan lisensi **MIT** (\`LICENSE\`). Data sumber dan tabel turunan mengikuti ketentuan atribusi BPS, World Bank (WDI), dan WHO Global Health Observatory (ODbL 1.0).
"@ | Set-Content -Encoding utf8 README.md