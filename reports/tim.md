# Laporan tim — Kelompok 4 (Kelas RA), Kasus 04 Kesehatan SDG (Malaria, Hipertensi/PTM, dan Tembakau)

Satu dokumen bersama, enam bagian. Angka harus dapat ditarik ulang dari `data/silver`, `data/gold`,
dan `log-keputusan.csv` yang sudah di-*commit*.

## Ringkasan
Proyek ini mengerjakan **Kasus 04 — Penyakit Menular dan Faktor Risiko (SDG 3)** untuk 38 provinsi Indonesia menggunakan tiga seri utama BPS (\\var1393\ insidens malaria 2010–2021, \ar1480\ prevalensi tekanan darah tinggi 2007–2018, dan \ar1435\ persentase merokok usia ≥15 tahun 2015–2025) serta empat seri pembanding nasional dari World Bank WDI (\SH.MLR.INCD.P3\) dan WHO Global Health Observatory (\MALARIA_EST_INCIDENCE\, \NCDMORT3070\, dan \M_Est_tob_curr_std\). Temuan utama kualitas data menunjukkan bahwa seluruh selisih besar dan nilai ekstrem lintas sumber—seperti lonjakan insidens malaria di kawasan timur Indonesia serta selisih 2,6–4,7 kali lipat antara angka malaria BPS dan estimasi WHO/WDI—merupakan konsekuensi perbedaan penyebut populasi (*penduduk total* vs *penduduk berisiko*), definisi indikator, dan pemekaran wilayah administratif sehingga wajib dipertahankan dan dijelaskan secara eksplisit melalui tabel rekonsiliasi alih-alih dihapus sebagai *outlier*.

## Data dan lineage
- **Sumber dan format mentah (Bronze):** 16 berkas mentah di `data/raw/` yang diunduh pada 17-20 Oktober 2026 dari tiga sumber resmi: BPS Web API (format JSON dan CSV untuk `var1393`, `var1480`, `var1435`), WHO Global Health Observatory / GHO (format JSON untuk `MALARIA_EST_INCIDENCE`, `NCDMORT3070`, `M_Est_tob_curr_std`), dan World Bank WDI (format CSV dan SDMX-XML untuk `SH.MLR.INCD.P3`). Tidak dilakukan penarikan ulang API di luar snapshot resmi agar seluruh tim bekerja pada *freeze* data yang identik.
- **Pelacakan lineage (`_berkas_raw` dan `_sha256_raw`):** Setiap berkas di `data/raw/` diverifikasi terhadap `MANIFEST.csv` menggunakan hash SHA-256 sebelum diekstrak. Kolom `_berkas_raw` menyimpan jalur relatif berkas asal dan `_sha256_raw` menyimpan sidik jari SHA-256 berkas tersebut di setiap baris Silver, lalu diteruskan ke panel Gold (`silver_row_id`, `berkas_raw`, `sha256_raw`) sehingga setiap angka analisis dapat dilacak kembali hingga berkas mentahnya.
- **Pemilihan basis data relasional SQL (DuckDB) vs penyimpanan dokumen JSON mentah:**
  - **Lapis Bronze (Dokumen JSON/CSV/XML mentah):** Menyimpan respons API BPS dan WHO GHO apa adanya sebagai dokumen (`data/raw/`) sangat cocok pada lapis mentah karena struktur bersarang (*nested JSON* metadata variabel, dimensi, dan catatan kaki) belum seragam antar-sumber, sehingga penyimpanan berbasis dokumen menjaga keaslian bukti audit tanpa kehilangan atribut sebelum pembersihan.
  - **Lapis Silver & Gold (Basis data relasional SQL - DuckDB):** Setelah data dinormalisasi menjadi skema tabular tetap, penyimpanan relasional dipilih karena: (1) **penegakan integritas skema dan kunci primer komposit** secara otomatis (`(sumber, seri_kode, wilayah_kode, periode, rincian)` di Silver, `(provinsi_kode, periode, indikator)` di `panel_provinsi`, `(sumber, indikator, rincian, periode)` di `nasional`, dan `(pasangan, periode)` di `rekonsiliasi_nasional`) mencegah duplikasi sel; (2) **kueri analitik lintas tabel (*JOIN*, agregasi panel, dan filter indikator)** jauh lebih cepat dan ringkas dibandingkan memindai ulang dokumen JSON; serta (3) **DuckDB bersifat *embedded* (tanpa server terpisah)** dan membaca/menulis Parquet secara langsung, sehingga *pipeline* `python pipeline.py` dapat direproduksi penuh oleh seluruh anggota tim hanya dengan dependensi Python standar.

## Masalah data dan penanganannya

Selama proses ekstraksi, pemprofilan, validasi skema, dan rekonsiliasi pada **Sprint 1** (total **1.058 baris** bersih pada tabel Silver yang terdiri atas **913 baris** seri utama BPS dan **145 baris** seri pembanding WHO GHO serta World Bank WDI), ditemukan beberapa kategori masalah kualitas dan struktur data sebagai berikut:

| Kategori Masalah | Seri Terdampak | Temuan & Jumlah Baris Terdampak | Keputusan Penanganan | Alternatif yang Ditolak | ID Log |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Nilai Hilang (*Missing Values*)** | `SH.MLR.INCD.P3` (WDI) | **41 baris** bernilai `null` dari total 66 observasi mentah (menyisakan **25 baris** valid tahun 2000–2024). | Membuang baris dengan `nilai = null` saat ekstraksi ke Silver karena seri sudah terwakili utuh 1 observasi per tahun (2000–2024). | Mengisi nilai kosong dengan nol (`0`) atau interpolasi buatan yang dapat mendistorsi tren historis. | — *(Ekstraksi)* |
| **Outlier Ekstrem Asli (Epidemiologis & Regional)** | `var1393`, `var1480`, `var1435` | Deteksi awal IQR/z-score menandai **140 titik** dari 1.826 rekaman mentah dua snapshot (`reports/calon-anomali-seri-utama.csv`). Pada Silver kanonik: **416 baris** `var1393` (maks Papua `80,05` dan Papua Barat `73,21` per 1.000 penduduk; 33 baris `0,00`), **104 baris** `var1480` (rentang `24,65%–44,1%`, maks Kalimantan Selatan `44,1%`), dan **393 baris** `var1435` (rentang `17,91%–36,56%`, maks Gorontalo `36,56%`). | Seluruh nilai asli **dipertahankan tanpa perubahan**; khusus insidens malaria dengan nilai `> 20,0` ditandai melalui kolom boolean `tandai_outlier = True` pada validasi Silver. | Menghapus observasi ekstrem atau melakukan pemotongan (*winsorizing*) di atas persentil ke-95. | `K-001`, `K-002`, `K-003` |
| **Patahan Seri Administratif (Pemekaran Provinsi)** | `var1393`, `var1480`, `var1435` | Memengaruhi seluruh **913 baris** panel BPS akibat penambahan entitas wilayah administratif: dari **34 menjadi 35 wilayah** mulai 2014 (pemekaran Kalimantan Utara) dan dari **35 menjadi 39 wilayah** mulai 2024 pada `var1435` (4 Daerah Otonomi Baru Papua). | Menandai tahun transisi pemekaran sebagai patahan seri struktural agar analisis deret waktu tingkat provinsi tidak keliru menganggap kemunculan entitas baru sebagai lonjakan data. | Membuang provinsi hasil pemekaran atau menganggap kemunculan entitas baru sebagai galat input. | `K-004` |
| **Patahan Seri Cakupan Survei** | `var1480` | **1 baris** khusus pada tahun **2016** yang hanya memuat agregat nasional (`INDONESIA = 30,9%`, bersumber dari Sirkesnas), berbeda dari panel lengkap **34–35 wilayah** pada tahun Riskesdas (`2007`, `2013`, `2018` yang berjumlah 103 baris). | Mempertahankan baris tahun 2016 sebagai titik agregat nasional dan menandainya sebagai patahan cakupan agar tidak dicampur dalam analisis panel tingkat provinsi. | Menghapus titik tahun 2016 atau melakukan imputasi mundur/maju untuk 34 provinsi dari angka nasional. | `K-005` |
| **Duplikasi Antar-Snapshot & Revisi Rilis** | Semua seri (`913 baris` BPS) | Berkas mentah BPS tersimpan dalam dua snapshot (CSV dan JSON, total **1.826 baris** mentah untuk 913 observasi unik). | Menerapkan deduplikasi berdasarkan kunci primer `(sumber, seri_kode, wilayah_kode, periode, rincian)`: nilai identik dipertahankan **1 baris kanonik** (`0` baris nilai diubah), sedangkan perbedaan nilai antar-tanggal rilis dicatat sebagai revisi dan dipilih snapshot terbaru. | Membiarkan baris ganda masuk ke tabel Silver atau menghapus seluruh rekaman yang muncul dua kali. | `K-007` |
| **Audit Galat Input & Validasi Domain** | `var1393`, `var1480`, `var1435` | Pemeriksaan batas domain pada **913 baris** BPS menemukan **0 baris** galat input (tidak ada nilai negatif, persentase `> 100%`, atau salah ketik satuan). | Tidak melakukan perubahan nilai observasi; aturan batas domain (`0–100` untuk prevalensi, `>= 0` untuk malaria) dikunci dalam skema validasi `pandera`. | Melakukan koreksi nilai secara manual tanpa bukti galat pencatatan sumber. | `K-006` |
| **Titik Proyeksi Masa Depan & Celah Panel Tahunan** | `M_Est_tob_curr_std`, `var1480`, `var1435` | • `M_Est_tob_curr_std` (WHO GHO) memiliki **30 baris** pada 10 tahun diskrit (`2000–2030`), termasuk **3 baris** proyeksi tahun **2030** (`TOTAL`, `MALE`, `FEMALE`).<br>• Panel BPS tidak seragam tahunannya: `var1393` kontinu 12 tahun (`2010–2021`), `var1435` kontinu 11 tahun (`2015–2025`), sedangkan `var1480` hanya tersedia pada **4 titik survei** (`2007`, `2013`, `2016`, `2018`). | Menandai baris WHO dengan `periode > 2025` menggunakan `tandai_proyeksi_who = True` agar tidak masuk ke rekonsiliasi historis, serta membatasi tabel rekonsiliasi nasional hanya pada **15 tahun unik yang benar-benar beririsan** (`2007`, `2010–2022`, `2025`). | Mengikutsertakan proyeksi tahun 2030 ke perbandingan historis atau melakukan interpolasi linear pada celah tahun survei Riskesdas (`var1480`). | — *(Validasi & Rekonsiliasi)* |
| **Perbedaan Definisi & Granularitas Antar-Sumber** | `var1480` vs `NCDMORT3070`; `var1435` vs `M_Est_tob_curr_std` | • `var1480` mengukur prevalensi tekanan darah tinggi (`%`), sedangkan `NCDMORT3070` mengukur probabilitas kematian dini akibat 4 PTM utama usia 30–70 tahun (`%`).<br>• `var1435` merupakan prevalensi kasar (*crude*), sedangkan `M_Est_tob_curr_std` terstandardisasi umur (*age-standardized*). | Mengelompokkan pasangan ke dalam kategori keterbandingan eksplisit (`definisi berbeda` untuk PTM dan `metode berbeda` untuk tembakau) pada `reports/pasangan_rekonsiliasi.md` dan memfilter rincian agregat `TOTAL` / `TOTAL|YEARS30-69`. | Membandingkan nilai mentah secara langsung sebagai indikator yang identik tanpa catatan metodologi. | — *(Rekonsiliasi)* |

Seluruh angka pada tabel di atas dapat ditarik ulang secara otomatis dari lapisan Silver (`src.extract.ekstrak_semua()` dan `src.validasi.aturan.tandai_silver()`) serta `log-keputusan.csv` dengan menjalankan `python -m src.ringkasan_sprint1`.

## Integrasi dan rekonsiliasi

### Bahan dan cara menggabungkan
Kasus 04 memakai 7 seri nasional: tiga dari BPS (var1393, var1435, var1480), tiga dari WHO GHO (MALARIA_EST_INCIDENCE, M_Est_tob_curr_std, NCDMORT3070), dan satu dari WDI (SH.MLR.INCD.P3). Silver berisi 1058 baris setelah baris kembar dari berkas JSON dan CSV BPS dibuang (sebelumnya 1971 baris, lihat K-020 di `log-keputusan.csv`). Tabel nasional `data/gold/tabel_nasional_periode_x_seri.csv` memuat 27 periode (2000-2025 dan 2030) untuk ketujuh seri, berkunci `periode`.

Sebelum dibandingkan, tiga hal disamakan: kode wilayah (9999 untuk Indonesia di ketiga sumber), bentuk periode (tahun, empat digit), dan satuan baku per seri di Silver. Periode yang hanya ada di satu sisi tetap tampil dengan status `hanya_utama` atau `hanya_pembanding`. Selisih dihitung sebagai nilai seri utama dikurangi pembanding, tidak dibulatkan, dan tidak dipaksa sama.

### Pasangan yang dibandingkan
Tabel lengkap ada di `data/gold/tabel_rekonsiliasi.csv` (87 baris, 33 berpasangan).

| Seri utama vs pembanding | Berpasangan | Tanpa pasangan (hanya utama / hanya pembanding) | Selisih min / median / maks | Kategori |
|---|---|---|---|---|
| var1393 vs MALARIA_EST_INCIDENCE | 12 (2010-2021) | 0 / 12 | -6.125 / -3.175 / -1.614 | cakupan berbeda 7, belum terjelaskan 5 |
| var1393 vs SH.MLR.INCD.P3 | 12 (2010-2021) | 0 / 13 | -6.13 / -3.175 / -0.44 | cakupan berbeda 7, belum terjelaskan 5 |
| var1435 vs M_Est_tob_curr_std | 5 (2015, 2020, 2021, 2022, 2025) | 6 / 5 | -10.02 / -9.11 / -7.02 | definisi berbeda 5 |
| var1480 vs NCDMORT3070 | 4 (2007, 2013, 2016, 2018) | 0 / 18 | 0.5 / 5.85 / 9.8 | definisi berbeda 4 |

Selisih median seluruh 33 pasangan adalah -3.229. Angka ini hanya ringkasan: ia mencampur satuan persen dan per 1.000 penduduk sehingga bukan ukuran kualitas. Di dalam jendela analisis bersama 2015-2021 (K-019) jatuh 7 pasangan untuk tiap pembanding var1393, 3 untuk var1435, dan 2 untuk var1480.

### Penjelasan tiap kategori
Kategori ditetapkan dengan urutan: definisi, cakupan, metode, vintage, lalu belum terjelaskan bila tidak ada yang cocok. Setiap baris menyimpan dasar, bukti, dan status penjelasan (terdokumentasi 4, didukung data 14, dugaan 15).

**Cakupan berbeda (14 baris: var1393 vs WHO dan vs WDI, 2010-2016).** Konstruknya sama, yaitu insiden kasus baru malaria per 1.000, tetapi penyebutnya berbeda. Seri BPS dibagi seluruh penduduk, sedangkan WHO dan WDI membagi dengan penduduk berisiko dan memakai estimasi kasus yang sudah disesuaikan untuk pelaporan yang tidak lengkap. Pada 2010-2016 nilai WHO selalu 4.125 sampai 4.671 kali nilai BPS (WDI: 4.128 sampai 4.671), dengan selisih -6.125 sampai -3.120. Rasio yang stabil sesuai dengan perbedaan penyebut yang tetap, karena WHO memakai proporsi penduduk berisiko yang sama sepanjang seri. Statusnya didukung data: metadata WHO mendukung penjelasan penyebut, sedangkan penyebut BPS var1393 kami ambil dari satuan di Silver dan belum dikonfirmasi lewat metadata BPS. Beda metode (kasus terlapor vs estimasi) menjadi penyebab sekunder yang tidak bisa dipisahkan dari beda penyebut dengan data yang ada.

**Belum terjelaskan (10 baris: var1393 vs WHO dan vs WDI, 2017-2021).** Setelah 2016 rasionya patah. WHO/BPS turun dari 4.669 (2016) ke 2.812 (2017) dan berada di 2.618 sampai 3.056 pada 2017-2021 (WDI/BPS: 1.393 sampai 2.917). Selisih WHO menyempit ke -1.912 sampai -1.614. Beda penyebut tidak cukup menjelaskan hal ini, karena penyebutnya tetap. Pada 2016-2017 BPS naik dari 0.88 ke 0.99 sementara WHO turun dari 4.109 ke 2.784, dan WDI ikut patah di 2017, jadi patahan ini bukan akibat satu berkas unduhan.
- *Dugaan:* kelengkapan pelaporan malaria di Indonesia membaik sekitar 2016-2017 sehingga kasus terlapor BPS naik dan faktor penyesuaian underreporting WHO turun. Alternatifnya, definisi atau cakupan seri BPS berubah.
- *Belum diperiksa:* metadata BPS var1393 dan catatan kelengkapan pelaporan Indonesia di World Malaria Report.

Catatan WDI vs WHO: nilai WDI sama dengan WHO yang dibulatkan dua desimal pada 2000-2018 (19 periode), lalu menyimpang mulai 2019. WDI/WHO bernilai 0.690 (2019), 0.689 (2020), 0.532 (2021), 0.480 (2022), dan 0.467 (2023). WDI juga punya nilai 2024 (2.23), sedangkan berkas WHO kami berakhir di 2023. Dugaan kami WDI memuat rilis WHO yang berbeda dari berkas GHO kami, tetapi tanggal rilisnya belum ditemukan, sehingga kami tidak mengategorikannya sebagai vintage berbeda.

**Definisi berbeda (9 baris).**
- *var1435 vs M_Est_tob_curr_std (5 baris).* WHO menghitung penggunaan tembakau apa pun (termasuk rokok, kretek, dan tembakau tanpa asap) pada usia 15 tahun ke atas, terstandardisasi usia, hasil model. [Tulis definisi var1435 dari metadata BPS di sini.] WHO selalu lebih tinggi, dengan selisih -10.02 sampai -7.02 (median -9.11) dan rasio WHO/BPS 1.233 sampai 1.352. Arahnya juga berbeda: BPS turun dari 30.08 (2015) ke 28.69 (2020), WHO naik dari 37.1 ke 37.8. Nilai WHO 2025 adalah proyeksi.
- *var1480 vs NCDMORT3070 (4 baris).* var1480 adalah prevalensi hipertensi, sedangkan NCDMORT3070 adalah peluang meninggal pada usia 30-70 dari penyakit kardiovaskular, kanker, diabetes, dan penyakit pernapasan kronis. Keduanya berupa persen tetapi mengukur hal yang berbeda. Selisihnya 5.5 (2007), 0.5 (2013), 6.2 (2016), dan 9.8 (2018). Selisih 0.5 pada 2013 kebetulan dan bukan tanda keduanya setara: NCDMORT3070 turun terus (26.2 ke 24.3), sedangkan var1480 naik-turun (31.7, 25.8, 30.9, 34.1), dan titik 2016 var1480 hanya tersedia di tingkat nasional (K-018).

**Metode berbeda dan vintage berbeda (0 baris).** Dua kategori ini tidak dipakai sebagai kategori utama karena bukti yang ada belum cukup memisahkannya dari penyebab lain. Keduanya hanya muncul sebagai penyebab sekunder (metode, pada pasangan malaria) dan sebagai dugaan (vintage, WDI vs WHO).

### Keterbatasan
- Rekonsiliasi hanya di tingkat nasional, karena WHO dan WDI tidak punya angka provinsi.
- Kategori *didukung data* dan *dugaan* belum dikonfirmasi lewat metadata BPS.

### Menarik ulang angka
- Semua jumlah baris, selisih, rasio, kategori, dan status: `data/gold/tabel_rekonsiliasi.csv`, dicetak ulang oleh `python src/cek_angka_laporan.py`.
- Nilai WDI vs WHO dan jumlah periode: `data/gold/tabel_nasional_periode_x_seri.csv`.
- Silver 1971 menjadi 1058 baris: `log-keputusan.csv` K-020 (dampak_baris 913).
- Jendela analisis 2015-2021: K-019. Grid var1480: K-018.

Sumber metadata: [WDI SH.MLR.INCD.P3](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SH.MLR.INCD.P3), [SDG 3.3.3](https://unstats.un.org/sdgs/metadata/files/Metadata-03-03-03.pdf), [WHO tembakau (definisi)](https://www.who.int/data/gho/indicator-metadata-registry/imr-details/5584), [WHO NCD 30-70](https://www.who.int/data/gho/data/indicators/indicator-details/GHO/probability-of-dying-between-exact-ages-30-and-70-from-any-of-cardiovascular-disease-cancer-diabetes-or-chronic-respiratory-(-)).

## Validasi dan reproduksibilitas
- **Skema validasi otomatis (\src/validasi/silver.py\ dan \src/validasi/gold.py\):** Seluruh **9 dari 9 aturan validasi lolos 100%** (5 aturan pada lapis Silver untuk **1.058 baris** dan 4 aturan pada lapis Gold untuk **886 baris** \panel_provinsi\, **172 baris** \\nasional\, serta **87 baris** \rekonsiliasi_nasional\ dengan **33 baris** berpasangan):
  - \S1–S5\ (Validasi Silver & \src.common.skema\): kelengkapan kolom wajib, ketiadaan nilai \NaN\ pada kunci primer, keunikan kunci komposit \(sumber, seri_kode, wilayah_kode, periode, rincian, _berkas_raw)\, keterlacakan hash \_sha256_raw\ terhadap \MANIFEST.csv\, serta penandaan boolean \\tandai_outlier\ tanpa menghapus nilai asli.
  - \G1_kunci_panel_gold_unik\: **LULUS** (\panel_provinsi = 886\ baris, duplikat = \ \; \\nasional = 172\ baris, duplikat = \ \).
  - \G2_satu_satuan_per_indikator_gold\: **LULUS** (\7\ indikator diperiksa, pelanggaran satuan = \ \).
  - \G3_keterlacakan_sel_gold_ke_silver\: **LULUS** (\886/886\ sel panel Gold terlacak ke baris Silver melalui \silver_row_id\, baris yatim = \ \).
  - \G4_kategori_rekonsiliasi_berpasangan\: **LULUS** (\33/33\ baris berpasangan memiliki kategori penyebab selisih terisi, kategori kosong = \ \).
- **Waktu eksekusi dan uji reproduksi dari nol:**
  - Eksekusi \python pipeline.py\ dari data mentah yang sudah diunduh berjalan dalam **3,1 detik** (ekstraksi \ ,4s\, Silver \ ,6s\, Gold \1,3s\, validasi \ ,3s\, rekonsiliasi \ ,1s\, pemuatan DuckDB SQL \ ,4s\).
  - Uji reproduksi penuh dari klon bersih (termasuk \git clone\, pembuatan virtual environment, \pip install -r requirements.txt\, \python unduh_data.py --kasus 4\, \python pipeline.py\, dan pemeriksaan skema Silver) selesai dalam **209,99 detik (~3 menit 30 detik)** tanpa campur tangan manual (memenuhi batas ≤ 15 menit).
- **Perintah reproduksi (selaras dengan \README.md\):**
\\\\bash
git clone https://github.com/sherennna/tim-4-dw-ra-2026.git && cd tim-4-dw-ra-2026
python -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python unduh_data.py --kasus 4
python pipeline.py
python -m src.common.skema data/silver/silver.parquet
\\\
- **Keterbatasan yang tersisa:**
  1. Tahap skala arsip WDI 142 rilis (\python unduh_data.py --arsip-wdi\) serta tolok ukur perbandingan kinerja *pandas* vs *DuckDB/Dask* belum dikerjakan dan tidak dimasukkan ke dalam klaim metrik.
  2. Rekonsiliasi lintas sumber hanya dapat dilakukan pada tingkat nasional (\wilayah_kode = 9999\) karena seri pembanding WHO GHO dan World Bank WDI tidak menyediakan disagregasi tingkat provinsi.
  3. Konfirmasi penyebut populasi serta perubahan metode pelaporan malaria pada seri BPS \\var1393\ pasca-2016 masih bertumpu pada metadata skema Silver dan belum diverifikasi langsung ke dokumen kuesioner/metadata internal BPS.

## Pembagian kerja
| Anggota | NIM | Komponen | Tugas sampingan | Bagian laporan yang ditulis |
| :--- | :--- | :--- | :--- | :--- |
| **Djofy Prianda Banu** | \124450117\ | Validasi dan dokumentasi | Koordinator | Ringkasan, Validasi dan reproduksibilitas, Pembagian kerja, serta penyusunan \README.md\ dan kamus data |
| **Sherena Florencia** | \124450023\ | Ekstraksi, profil, dan pembersihan | Penjaga Data & Evaluasi | Data dan lineage (ekstraksi JSON/CSV/XML & lineage SHA-256) |
| **Jacinda Kesya Alvara** | \124450027\ | Transformasi dan panel Gold | Integrator | Transformasi skema Gold (\panel_provinsi\ & \\nasional\) dan aturan kanonik (\K-023\–\K-025\) |
| **Talitha Justine** | \124450076\ | Integrasi, penyimpanan SQL, dan rekonsiliasi | Analis Utama | Masalah data dan penanganannya, Integrasi dan rekonsiliasi nasional, serta penyimpanan DuckDB SQL |
| **Jihan Putri Yani** | \121450161\ | Profil, pembersihan, dan uji reproduksi | Reproduksi & Demo | Analisis kelengkapan matriks panel 38 provinsi (\reports/kelengkapan-panel.md\) dan pemprofilan awal |
### Bantuan Pengerjaan Lintas Anggota — Sprint 1
- **Kartu #7 (Tahap 3 — Grid 38 Provinsi × Periode & Strategi Missing):** Djofy Prianda Banu (`124450117`) membantu menyusun dan menjalankan modul `src/silver/grid.py`, menghasilkan laporan `reports/kelengkapan-panel.md` dan `reports/kelengkapan-panel.csv`, serta mencatat keputusan `K-015` s.d. `K-019` di `log-keputusan.csv` atas nama pemilik tugas Jihan Putri Yani (`121450161`).


