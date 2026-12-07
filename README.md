# Proyek Simulasi Antrean Customer Service

Repositori ini berisi dataset dan parameter proyek, program DES, hasil simulasi, analisis statistik 18 kombinasi, visualisasi, animasi GIF, serta bahan laporan Kelompok 4 (Studi Kasus: PhoneNow Call Center).

## Mulai membaca dari sini

**Urutan yang disarankan untuk semua anggota: `README.md` → `METODE_DAN_VERIFIKASI.md` → dokumen sesuai tugas anggota.**

1. Baca **`METODE_DAN_VERIFIKASI.md`** terlebih dahulu. Dokumen ini menjelaskan metode, struktur program, cara membaca CSV dan grafik, pembagian bahan untuk Anggota 1 dan 3, serta batas interpretasi hasil.
2. Baca dokumen sesuai kebutuhan:
   - **Anggota 1:** periksa konfigurasi di `program/konfigurasi_simulasi.py` dan bandingkan dengan workbook `Parameter_Simulasi_Customer_Service.xlsx`, `outputs/calibration_statistics.csv`, `outputs/distribution_fit.csv`, dan diagnostik kedatangan di `outputs/arrival_count_diagnostics.csv`.
   - **Anggota 2:** lihat parameter eksperimen di `program/konfigurasi_simulasi.py`, implementasi di `program/`, serta penjelasan formalnya di `BAB_3.md`.
   - **Anggota 3:** lihat skrip analisis lanjutan di `program/analisis.py`, tabel ringkasan di `outputs/kpi_18_kombinasi.csv`, `outputs/perbandingan_berpasangan_crn.csv`, `outputs/validasi_teori_ringkas.csv`, `outputs/ringkasan_analisis.txt`, grafik & animasi GIF di `outputs/visualisasi/`, serta draf laporan final di `BAB_4_5_6.pdf`.
3. Gunakan **`BAB_3.md`** sebagai draf bagian implementasi dan verifikasi laporan, serta **`BAB_4_5_6.pdf`** untuk hasil analisis, pembahasan, kesimpulan, dan daftar pustaka. Untuk penjelasan cara membaca hasil, kembali ke `METODE_DAN_VERIFIKASI.md`.

> Jika ada perbedaan antara rencana awal di dokumen kerja tim dan implementasi aktual, cek `METODE_DAN_VERIFIKASI.md`, konfigurasi di `program/konfigurasi_simulasi.py`, workbook referensi, dan keluaran terbaru di `outputs/` bersama-sama.

## Struktur utama

| Lokasi | Isi |
|---|---|
| `program/` | `konfigurasi_simulasi.py`, `simulasi_cs.py`, `analisis_model.py`, `visualisasi_hasil.py`, dan `analisis.py` (analisis KPI 18 kombinasi, uji berpasangan CRN, 5 grafik BAB 4, dan animasi GIF) |
| `data/` | Dataset Call Center dari Kaggle (`01 Call-Center-Dataset.xlsx`) |
| `Parameter_Simulasi_Customer_Service.xlsx` | Workbook referensi/dokumentasi parameter; tidak dibaca saat program berjalan |
| `outputs/` | CSV simulasi, validasi teori, ringkasan KPI (`kpi_18_kombinasi.csv`, `perbandingan_berpasangan_crn.csv`, `validasi_teori_ringkas.csv`, `ringkasan_analisis.txt`), grafik PNG, dan animasi GIF |
| `outputs/visualisasi/` | Grafik statis (`1_boxplot_sebaran_waktu_tunggu.png` s.d. `5_tradeoff_sla_utilisasi_rekomendasi.png`), animasi dinamika antrean (`6_animasi_dinamika_antrean.gif`), serta grafik pendukung simulasi |
| `METODE_DAN_VERIFIKASI.md` | Panduan bersama untuk metode, kode, CSV, dan grafik |
| `BAB_3.md` | Draf BAB 3 implementasi dan verifikasi |
| `BAB_4_5_6.pdf` | Laporan final BAB 4–6 (Hasil, Pembahasan, Kesimpulan) & Daftar Pustaka |

## Menjalankan program

Jalankan perintah dari direktori utama repositori:

```powershell
python program\simulasi_cs.py
python program\analisis_model.py
python program\visualisasi_hasil.py
python program\analisis.py
```

Urutan tersebut menjalankan simulasi dan menghasilkan tabel analisis, menghitung ulang analisis dari CSV yang ada, memperbarui grafik pendukung, lalu menghasilkan ringkasan KPI 18 kombinasi, 6 uji berpasangan CRN (termasuk `S5-Priority` vs `S5-FCFS`), 5 grafik final BAB 4, dan animasi `outputs/visualisasi/6_animasi_dinamika_antrean.gif`. `simulasi_cs.py` juga menjalankan `analisis_model.py` secara otomatis setelah simulasi selesai.

## Catatan model

Simulasi operasional menggunakan waktu antar-kedatangan Eksponensial dengan laju konstan (λ = 6,1728 panggilan/jam) dan durasi layanan `Uniform(30, 420)` detik untuk 6 konfigurasi skenario × 3 faktor beban (`k = 1; 1,5; 2`) = 18 kombinasi × 100 replikasi (`seed = 2026 + r`, CRN). Diagnostik data menolak Poisson homogen; karena itu asumsi kedatangan konstan dicatat sebagai keterbatasan. Eksperimen validasi teori dilakukan terpisah dengan warm-up 9 jam.
