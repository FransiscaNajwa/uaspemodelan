# Panduan Metode, Kode, CSV, dan Grafik

Panduan ini ditujukan untuk Anggota 1 dan Anggota 3 agar dapat menelusuri model Anggota 2, memeriksa asumsi, dan membaca hasil tanpa harus menebak fungsi setiap berkas.

## 1. Alur kerja dan pembagian peran

| Anggota | Yang perlu diperiksa | Berkas utama |
|---|---|---|
| **Anggota 1 — model konseptual** | Parameter sumber, distribusi layanan, laju kedatangan, kelas prioritas, asumsi model, dan rumus teori antrean. Beri tahu tim bila definisi atau asumsi konseptual perlu diubah. | `Parameter_Simulasi_Customer_Service.xlsx`, `outputs/calibration_statistics.csv`, `outputs/distribution_fit.csv`, `outputs/arrival_count_diagnostics.csv`, `outputs/analysis_method_notes.csv` |
| **Anggota 2 — implementasi** | Menerjemahkan parameter menjadi DES, replikasi, dan keluaran terstruktur. | `program/simulasi_cs.py`, `program/analisis_model.py`, `program/visualisasi_hasil.py` |
| **Anggota 3 — analisis dan laporan** | Memilih metrik yang menjawab pertanyaan proyek, membaca CI, membandingkan skenario, dan menyusun narasi/grafik BAB 4–5. | `outputs/simulation_summary.csv`, `outputs/simulation_confidence_intervals.csv`, `outputs/s4_priority_comparison.csv`, `outputs/visualisasi/`, `BAB_3.md` |

**Catatan untuk Anggota 1:** simulasi operasional kini memakai waktu antar-kedatangan Eksponensial dengan laju konstan. Laju dasar dihitung dari 5.000 panggilan dibagi paparan 90 x 9 jam. Diagnostik dataset menolak Poisson homogen, sehingga asumsi laju konstan perlu disebutkan sebagai keterbatasan. Rumus antrean diperiksa pada eksperimen terpisah dengan warm-up.

## 2. Letak dan cara menjalankan program

Tiga skrip berada dalam satu folder, `program/`. Jalankan perintah dari direktori utama proyek:

```powershell
python program\simulasi_cs.py
python program\analisis_model.py
python program\visualisasi_hasil.py
```

1. `simulasi_cs.py` menjalankan 18 kombinasi skenario yang didefinisikan di `konfigurasi_simulasi.py`, 100 replikasi tiap kombinasi, dan eksperimen validasi teori dengan warm-up. Skrip ini juga menjalankan analisis keluaran.
2. `analisis_model.py` menghitung ulang fitting, diagnostik kedatangan, CI, dan pembanding teori dari CSV simulasi yang sudah ada. Skrip ini tidak menjalankan DES utama.
3. `visualisasi_hasil.py` membaca `simulation_summary.csv` dan `simulation_queue_monitor.csv`, lalu memperbarui grafik PNG dan `panduan_presentasi.md`. Skrip ini tidak menjalankan simulasi.

Dataset, workbook referensi, dan folder `outputs/` tetap berada di direktori utama. Workbook hanya untuk rujukan; program membaca parameter eksperimen dari kode. Ketiga skrip sudah memakai path relatif terhadap lokasi tersebut.

## 3. Metode yang digunakan

### 3.1 Probabilitas dan fitting distribusi

Ketidakpastian durasi layanan dimodelkan dengan distribusi Uniform. Sampel durasi dari panggilan yang dijawab dibandingkan terhadap Uniform, Weibull, Gamma, Lognormal, dan Eksponensial. Parameter kandidat diestimasi dari data; K-S dinilai dengan bootstrap parametrik 499 sampel yang melakukan fitting ulang, sedangkan AIC dipakai sebagai ukuran perbandingan relatif pada sampel yang sama. K-S yang lolos berarti data tidak cukup untuk menolak kandidat tersebut pada ambang 5%; itu bukan bukti bahwa distribusi pasti benar. AIC lebih rendah lebih baik, tetapi jangan membandingkan AIC antar-komponen/sampel berbeda.

Hasil layanan: Uniform(30, 420) lolos K-S (statistik 0,0122; p bootstrap 0,58) dan AIC-nya paling rendah di antara kandidat layanan. Kandidat positif selain Uniform di-fit dengan `loc=0`. Rincian ada di `outputs/distribution_fit.csv`.

### 3.2 Model kedatangan

Data berisi 90 hari, dengan 9 bin satu jam per hari dari pukul 09.00 sampai 18.00. Poisson homogen ditolak: indeks dispersi hitungan per jam 1,97 dan uji Pearson p < 1e-300. Intensitas antarjam juga berbeda (p=0,0363); hitungan harian memiliki indeks dispersi 1,85.

Walaupun diagnostik menunjukkan dispersi hitungan berlebih dan indikasi perbedaan intensitas antarjam, DES operasional menggunakan waktu antar-kedatangan Eksponensial dengan rate konstan lambda = 5.000/(90 x 9 x 3.600) = 0,001715 panggilan/detik. Faktor beban dari `konfigurasi_simulasi.py` mengalikan lambda. Profil laju per jam dan variasi intensitas harian tidak diterapkan dalam simulasi utama.

Timestamp panggilan yang sama tidak dibuang. Dari 4.910 interval dalam tanggal yang sama, 2.579 bernilai nol; kandidat distribusi kontinu antar-kedatangan diuji secara kondisional pada 2.331 interval positif dan tidak ada yang lolos K-S. Jadi jangan menulis bahwa data membuktikan antar-kedatangan eksponensial. Rincian uji dan profil jam ada di `arrival_count_diagnostics.csv`, `arrival_hourly_counts.csv`, `arrival_hourly_bin_counts.csv`, dan `distribution_fit.csv`.

### 3.3 DES (Discrete Event Simulation)

SimPy menggerakkan waktu dari satu event ke event berikutnya, terutama kedatangan dan selesai layanan. `simpy.Resource` menerapkan FCFS; `simpy.PriorityResource` mendahulukan P1 dengan rank 0 atas P2 dengan rank 1. Layanan menggunakan Uniform(30, 420) detik. Panggilan yang belum selesai ketika jendela kedatangan ditutup tetap diselesaikan; abandonment tidak dimodelkan.

Modul kode `konfigurasi_simulasi.py` menentukan 18 kombinasi dari enam konfigurasi: S1 FCFS c=1; S2 Priority c=1; S3 FCFS c=3; S4 Priority c=3; S5 FCFS c=8; dan S6 Priority c=8. Setiap konfigurasi memakai faktor beban 1/1,5/2. Data `simulation_results.csv` adalah catatan per panggilan; `simulation_queue_monitor.csv` adalah cuplikan keadaan sistem tiap lima menit.

### 3.4 Monte Carlo dan common random numbers

Setiap kombinasi menjalani 100 replikasi. Seed replikasi adalah `2026 + r`, dengan `r=1..100` (2027 sampai 2126). Seed yang sama digunakan lintas skenario untuk mendukung common random numbers; parameter intensitas Gamma-Poisson pada berkas diagnostik hanya statistik historis dan tidak digunakan dalam model ini. Rata-rata dan CI 95% dihitung dari nilai KPI antar-replikasi, bukan dari simpangan tiap panggilan.

### 3.5 Teori antrean sebagai pembanding

- **S1, satu server FCFS:** Pollaczek–Khinchine untuk M/G/1.
- **S2, satu server prioritas non-preemptive:** rumus Cobham untuk waktu tunggu P1, P2, dan gabungan.
- **S3 dan S5 FCFS, multi-server:** Erlang C dengan koreksi Allen–Cunneen; ini pendekatan.
- **S4 dan S6 Priority, multi-server:** tidak ada rumus tertutup yang digunakan; S4 dibandingkan dengan S3 melalui replikasi berpasangan, sedangkan S6 Priority adalah alternatif kebijakan pada delapan server.

Eksperimen validasi rumus dipisahkan dari model operasional: memakai waktu antar-kedatangan Eksponensial dengan laju konstan yang sama, satu shift warm-up 9 jam, lalu satu shift pengukuran 9 jam. Perbedaannya dari eksperimen operasional adalah kondisi awal saat pengukuran: operasional mulai kosong, validasi memberi warm-up. Hasilnya tidak semuanya masuk CI 95%—khususnya S1 pada beban 2 dan S3 pada beban 1,5/2—sehingga jangan menyatakan semua rumus tervalidasi.

## 4. Panduan membaca CSV

| Berkas | Isi dan cara membaca |
|---|---|
| `simulation_results.csv` | Satu baris per panggilan per skenario/replikasi. Gunakan untuk distribusi waktu tunggu, kelas, dan investigasi panggilan. Kunci pengelompokan utama: `Scenario_ID`, `Queue_Discipline`, `Load_Factor`, `Replication`; `Call_ID` unik di dalam satu skenario/replikasi. Waktu dalam detik. |
| `simulation_summary.csv` | Satu baris per replikasi-kombinasi (1.800 baris). KPI utama: kedatangan, tunggu total/P1/P2, SLA total/P1/P2, utilisasi, antrean maksimum, dan panggilan yang selesai setelah waktu tutup. Untuk membandingkan skenario, ringkas per `Scenario_ID`, `Queue_Discipline`, dan `Load_Factor`, jangan jumlahkan nilai rata-rata antarbaris. |
| `simulation_confidence_intervals.csv` | Satu baris per kombinasi (18 baris). Kolom `*_Mean`, `*_CI95_Low`, `*_CI95_High` merangkum 100 replikasi. Jika CI dua skenario banyak tumpang-tindih, jangan langsung menyebut beda signifikan; untuk S4 gunakan tabel perbedaan berpasangan. |
| `distribution_fit.csv` | Kandidat, parameter, AIC, statistik K-S, p bootstrap, dan lolos/tidak. `n` interarrival hanya interval positif; lihat `n_interval_nol` dan `Proporsi_interval_nol`. |
| `calibration_statistics.csv` | λ rata-rata, statistik layanan, CV, proporsi prioritas, serta ringkasan interarrival. Ini berisi input/kalibrasi, bukan KPI hasil simulasi. |
| `arrival_count_diagnostics.csv` | Uji Poisson homogen, dispersi hitungan per jam/hari, dan uji kesamaan antarjam. p kecil menunjukkan asumsi homogen kurang cocok. |
| `arrival_hourly_counts.csv` | Profil data historis per jam untuk diagnostik; profil ini tidak digunakan sebagai pengali laju simulasi operasional yang kini konstan. |
| `arrival_hourly_bin_counts.csv` | Hitungan historis per tanggal-jam, termasuk bin nol; digunakan untuk diagnostik pola kedatangan, bukan untuk membangkitkan laju per jam di model operasional. |
| `theoretical_validation.csv` | Teori dibandingkan dengan simulasi operasional satu shift dengan waktu antar-kedatangan Eksponensial berlaju konstan; simulasi mulai kosong tanpa warm-up sehingga teori steady-state menjadi benchmark. |
| `steady_state_validation_simulation.csv` | Ringkasan eksperimen dengan jeda Eksponensial berlaju konstan dan warm-up, khusus untuk memeriksa rumus teori. 12 kombinasi × 100 replikasi. |
| `steady_state_theoretical_validation.csv` | Membandingkan teori dengan CI eksperimen warm-up; cek juga kolom P1/P2 untuk S2. `True` berarti nilai teori masuk CI 95%, bukan bukti universal bahwa model benar. |
| `s4_priority_comparison.csv` | Selisih S4 Priority minus S3 FCFS per replikasi yang dipasangkan menurut seed. Selisih negatif pada waktu tunggu berarti S4 lebih cepat; CI yang tidak mencakup nol menunjukkan bukti perbedaan pada taraf 5%. |
| `metric_definitions.csv`, `analysis_method_notes.csv` | Definisi KPI dan keterbatasan metode, termasuk bootstrap dan parameter distribusi. |

## 5. Panduan membaca grafik

Semua gambar berada di `outputs/visualisasi/` dan dibuat dari `simulation_summary.csv`/`simulation_queue_monitor.csv`.

| Grafik | Cara membacanya |
|---|---|
| `waktu_tunggu.png` | Rata-rata waktu tunggu vs faktor beban, dipisah panel kapasitas 1, 3, 8 agen. Garis horizontal 60 detik adalah ambang SLA pada panel yang relevan. |
| `waktu_tunggu_prioritas.png` | Waktu tunggu kelas P1 dan P2 untuk seluruh skenario. Lihat trade-off prioritas: tunggu P1 dapat turun sementara tunggu P2 naik. S5 dapat tepat di nol; itu hasil simulasi, bukan data hilang. |
| `kepatuhan_sla.png` | Persentase panggilan dengan tunggu ≤60 detik. Nilai lebih tinggi lebih baik. Grafik ini menampilkan total; untuk SLA per kelas gunakan kolom P1/P2 di CSV. |
| `utilisasi_agen.png` | Persentase kapasitas agen terpakai. Utilisasi rendah pada c besar berarti banyak kapasitas tersedia; bukan ukuran biaya langsung. |
| `dinamika_antrean_k1.png` | Rata-rata antrean sepanjang shift untuk k=1. Monitor mengambil cuplikan tiap lima menit, jadi gunakan CSV ringkasan event untuk nilai maksimum antrean. |

Titik grafik adalah rata-rata 100 replikasi dan batang galat adalah CI 95%. Periksa label sumbu, kapasitas panel, ID skenario, faktor beban, serta legenda sebelum menarik kesimpulan. `outputs/visualisasi/panduan_presentasi.md` berisi narasi singkat yang dibuat dari angka keluaran.

## 6. Berkas untuk ditinjau bersama

- Anggota 1: verifikasi parameter, distribusi layanan, definisi P1/P2, asumsi waktu antar-kedatangan Eksponensial dengan laju konstan, dan asumsi analitik.
- Anggota 3: pilih KPI yang menjawab tujuan penelitian, gunakan CI dan perbandingan berpasangan untuk klaim, lalu jelaskan manfaat serta trade-off skenario.
- Seluruh anggota: pastikan laporan membedakan **hasil simulasi operasional** dari **eksperimen validasi teori** dan menyebut abandonment tidak dimodelkan.
