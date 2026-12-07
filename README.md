# Proyek Simulasi Antrean Customer Service

Repositori ini berisi dataset dan parameter proyek, program DES, hasil simulasi, analisis, visualisasi, serta bahan laporan.

## Mulai membaca dari sini

**Urutan yang disarankan untuk semua anggota: `README.md` → `METODE_DAN_VERIFIKASI.md` → dokumen sesuai tugas anggota.**

1. Baca **`METODE_DAN_VERIFIKASI.md`** terlebih dahulu. Dokumen ini menjelaskan metode, struktur program, cara membaca CSV dan grafik, pembagian bahan untuk Anggota 1 dan 3, serta batas interpretasi hasil.
2. Baca dokumen sesuai kebutuhan:
   - **Anggota 1:** periksa konfigurasi di `program/konfigurasi_simulasi.py` dan bandingkan dengan workbook `Parameter_Simulasi_Customer_Service.xlsx`, `outputs/calibration_statistics.csv`, `outputs/distribution_fit.csv`, dan diagnostik kedatangan di `outputs/arrival_count_diagnostics.csv`.
   - **Anggota 2:** lihat parameter eksperimen di `program/konfigurasi_simulasi.py` implementasi di `program/`, serta penjelasan formalnya di `BAB_3.md`.
   - **Anggota 3:** gunakan `outputs/simulation_summary.csv`, `outputs/simulation_confidence_intervals.csv`, `outputs/s4_priority_comparison.csv`, serta grafik di `outputs/visualisasi/`.
3. Gunakan **`BAB_3.md`** sebagai draf bagian implementasi dan verifikasi laporan. Untuk penjelasan cara membaca hasil, kembali ke `METODE_DAN_VERIFIKASI.md`.

> Jika ada perbedaan antara rencana awal di dokumen kerja tim dan implementasi aktual, cek `METODE_DAN_VERIFIKASI.md`, konfigurasi di `program/konfigurasi_simulasi.py`, workbook referensi, dan keluaran terbaru di `outputs/` bersama-sama.

## Struktur utama

| Lokasi | Isi |
|---|---|
| `program/` | Tiga skrip utama dan `konfigurasi_simulasi.py` sebagai sumber parameter eksperimen |
| `data/` | Dataset Call Center dari Kaggle |
| `Parameter_Simulasi_Customer_Service.xlsx` | Workbook referensi/dokumentasi parameter; tidak dibaca saat program berjalan |
| `outputs/` | CSV simulasi dan analisis serta grafik PNG |
| `METODE_DAN_VERIFIKASI.md` | Panduan bersama untuk metode, kode, CSV, dan grafik |
| `BAB_3.md` | Draf BAB 3 implementasi dan verifikasi |

## Menjalankan program

Jalankan perintah dari direktori utama repositori:

```powershell
python program\simulasi_cs.py
python program\analisis_model.py
python program\visualisasi_hasil.py
```

Urutan tersebut menjalankan simulasi dan menghasilkan tabel analisis, menghitung ulang analisis dari CSV yang ada, lalu memperbarui grafik. `simulasi_cs.py` juga menjalankan analisis secara otomatis setelah simulasi selesai.

## Catatan model

Simulasi operasional menggunakan waktu antar-kedatangan Eksponensial dengan laju konstan dan durasi layanan Uniform(30, 420) detik. Diagnostik data menolak Poisson homogen; karena itu asumsi kedatangan konstan dicatat sebagai keterbatasan. Eksperimen validasi teori dilakukan terpisah dengan warm-up.
