# AI_LOG — Kelompok 4 (Kelas RA)

Satu baris per pemakaian AI yang bermakna (ChatGPT, Claude, Copilot, Bravais, dan sejenisnya).
Ringkas dan jujur; transkrip penuh tidak diminta. Yang dinilai bukan "pakai AI atau tidak",
melainkan "mengerti atau tidak" — isi kolom terakhir dengan apa yang Anda ubah dari keluarannya.

| Tanggal | Siapa (NIM) | Alat | Untuk apa | Apa yang diubah dari keluarannya |
| :--- | :--- | :--- | :--- | :--- |
| 2026-11-22 | 124450117 | Gemini | Menyusun kerangka skrip src/silver/grid.py untuk membangun matriks panel lengkap 38 provinsi susunan 2025 | Menyesuaikan pemetaan 4 provinsi DOB Papua agar hanya aktif mulai periode pemekaran dan menambahkan pembuatan otomatis reports/kelengkapan-panel.md |
| 2026-11-25 | 124450117 | Gemini | Merancang struktur aturan validasi Gold (src/validasi/gold.py) dan pengujian pytest | Menambahkan aturan G3_keterlacakan_sel_gold_ke_silver menggunakan silver_row_id serta memperbaiki penamaan kolom agar cocok dengan keluaran src/gold/bangun.py |
| 2026-12-06 | 124450117 | Gemini | Menyusun struktur README.md halaman depan portofolio, laporan individu 124450117.md, dan skrip uji reproduksi klon bersih | Menyesuaikan angka metrik aktual hasil eksekusi lokal (1.058 baris Silver, 886 panel Gold, waktu klon bersih 209,99 detik) dan memperbaiki format karakter PowerShell |
| 2026-11-24 | 124450076 | ChatGPT | Membantu menyusun DDL kunci primer komposit DuckDB (sql/schema.sql) dan skrip penggabungan pasangan rekonsiliasi lintas sumber | Mengubah kunci primer rekonsiliasi_nasional menjadi komposit (pasangan, periode) dan menambahkan pemisahan kategori cakupan berbeda, definisi berbeda, serta belum terjelaskan |
| 2026-11-25 | 124450023 | ChatGPT | Membantu merancang logika transformasi src/gold/bangun.py untuk memisahkan panel_provinsi dan nasional serta menyematkan silver_row_id | Menyesuaikan filter rincian agregat total (TOTAL dan YEARS30-69) dan menambahkan pelacakan asal_angka_nasional agar sesuai dengan skema validasi Gold |
| 2026-11-18 | 124450027 | ChatGPT | Membantu menyusun regex pemecah kunci komposit datacontent pada respons JSON BPS dan pemprofilan distribusi awal | Menyesuaikan indeks pemotongan kode wilayah 4 digit serta memastikan 140 titik outlier malaria tetap dipertahankan tanpa dihapus |
| 2026-12-06 | 121450161 | ChatGPT | Membantu menyusun kerangka pengujian reproduksi klon bersih, dokumentasi kelengkapan panel (reports/kelengkapan-panel.md), dan laporan individu 121450161.md | Memverifikasi langsung keluaran skema Silver (1.058 baris), panel Gold (886 baris), serta waktu eksekusi aktual pipeline.py di lingkungan lokal |