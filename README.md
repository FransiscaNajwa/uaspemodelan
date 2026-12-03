# Proyek Simulasi Antrean Customer Service

Repositori ini berisi dataset dan parameter proyek, program DES, hasil simulasi, analisis, visualisasi, serta bahan laporan.

## Mulai membaca dari sini

**Urutan yang disarankan untuk semua anggota: `README.md` → `METODE_DAN_VERIFIKASI.md` → dokumen sesuai tugas anggota.**

1. Baca **`METODE_DAN_VERIFIKASI.md`** terlebih dahulu. Dokumen ini menjelaskan metode, struktur program, cara membaca CSV dan grafik, pembagian bahan untuk Anggota 1 dan 3, serta batas interpretasi hasil.
2. Baca dokumen sesuai kebutuhan:
   - **Anggota 1:** periksa `Parameter_Simulasi_Customer_Service.xlsx`, `outputs/calibration_statistics.csv`, `outputs/distribution_fit.csv`, dan diagnostik kedatangan di `outputs/arrival_count_diagnostics.csv`.
   - **Anggota 2:** lihat implementasi di `program/` dan penjelasan formalnya di `BAB_3.md`.
   - **Anggota 3:** gunakan `outputs/simulation_summary.csv`, `outputs/simulation_confidence_intervals.csv`, `outputs/s4_priority_comparison.csv`, serta grafik di `outputs/visualisasi/`.
3. Gunakan **`BAB_3.md`** sebagai draf bagian implementasi dan verifikasi laporan. Untuk penjelasan cara membaca hasil, kembali ke `METODE_DAN_VERIFIKASI.md`.

> Jika ada perbedaan antara rencana awal di dokumen kerja tim dan implementasi aktual, cek `METODE_DAN_VERIFIKASI.md`, workbook parameter, dan keluaran terbaru di `outputs/` bersama-sama.

## Struktur utama

| Lokasi | Isi |
|---|---|
| `program/` | `simulasi_cs.py`, `analisis_model.py`, `visualisasi_hasil.py` |
| `data/` | Dataset Call Center dari Kaggle |
| `Parameter_Simulasi_Customer_Service.xlsx` | Parameter dan daftar skenario proyek |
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

Simulasi operasional memakai kedatangan dengan laju yang berubah per jam dan variasi intensitas harian, berdasarkan diagnostik hitungan dataset. Validasi rumus teori antrean dijalankan terpisah dengan Poisson homogen agar sesuai asumsi rumus. Perbedaan kedua eksperimen ini dijelaskan di `METODE_DAN_VERIFIKASI.md`.
