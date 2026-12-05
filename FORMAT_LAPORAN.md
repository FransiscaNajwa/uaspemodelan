# Format dan Template Laporan Proyek Akhir

## Workshop Pemodelan dan Simulasi

Template ini diselaraskan dengan implementasi proyek antrean PhoneNow yang saat ini ada di repo. Struktur enam bab mengikuti format laporan proyek; angka dan asumsi pada naskah akhir tetap perlu dicocokkan dengan workbook serta keluaran terbaru.

## Contoh judul

**ANALISIS KINERJA ANTREAN CUSTOMER SERVICE PHONENOW DENGAN PEMODELAN PROBABILISTIK DAN SIMULASI KEJADIAN DISKRIT: EKSPERIMEN MONTE CARLO DAN VALIDASI TEORI ANTREAN**

Judul ini mencakup metode selain DES: pemodelan probabilistik untuk ketidakpastian, Monte Carlo untuk replikasi, dan teori antrean untuk validasi. Jika judul perlu lebih ringkas, gunakan:

**ANALISIS ANTREAN CUSTOMER SERVICE PHONENOW MENGGUNAKAN PEMODELAN PROBABILISTIK DAN SIMULASI KEJADIAN DISKRIT**

## Struktur laporan

```text
HALAMAN JUDUL
ABSTRAK
DAFTAR ISI
DAFTAR GAMBAR
DAFTAR TABEL

BAB 1 PENDAHULUAN
  1.1 Latar Belakang
  1.2 Rumusan Masalah
  1.3 Tujuan
  1.4 Batasan dan Ruang Lingkup

BAB 2 MODEL DAN METODOLOGI
  2.1 Deskripsi Sistem
  2.2 Data dan Parameter
  2.3 Asumsi Model
  2.4 Pemodelan Probabilistik dan Fitting Distribusi
  2.5 Model Kedatangan
  2.6 Discrete Event Simulation
  2.7 Replikasi Monte Carlo dan Common Random Numbers
  2.8 Teori Antrean untuk Validasi

BAB 3 IMPLEMENTASI DAN VERIFIKASI
  3.1 Lingkungan Komputasi
  3.2 Struktur Program
  3.3 Proses DES dan Pengukuran KPI
  3.4 Desain Eksperimen dan Pengendalian Seed
  3.5 Verifikasi Program
  3.6 Berkas Keluaran

BAB 4 EKSPERIMEN DAN HASIL
  4.1 Skenario
  4.2 Hasil Fitting dan Diagnostik Kedatangan
  4.3 Hasil KPI dan CI 95%
  4.4 Perbandingan S4 terhadap S3
  4.5 Grafik
  4.6 Validasi Teori Antrean

BAB 5 PEMBAHASAN DAN REKOMENDASI
  5.1 Interpretasi Hasil
  5.2 Perbandingan Kebijakan
  5.3 Trade-off P1/P2, SLA, dan Utilisasi
  5.4 Keterbatasan dan Rekomendasi

BAB 6 KESIMPULAN DAN PENGEMBANGAN
  6.1 Kesimpulan
  6.2 Keterbatasan Model
  6.3 Saran Pengembangan

DAFTAR PUSTAKA
LAMPIRAN
```

## Panduan isi setiap bab

### Halaman judul dan abstrak

Halaman judul memuat judul, nama/NIM anggota, mata kuliah, program studi, institusi, serta tanggal. Abstrak 200–300 kata sebaiknya merangkum masalah, data, metode probabilistik, DES, replikasi Monte Carlo, skenario, hasil numerik utama, dan kesimpulan. Jangan menyatakan Poisson homogen atau distribusi eksponensial telah terkonfirmasi oleh uji data; diagnostik kedatangan menunjukkan sebaliknya.

### BAB 1 — Pendahuluan (Anggota 1)

- Jelaskan masalah antrean layanan pelanggan dan alasan kebijakan kapasitas/prioritas perlu dibandingkan.
- Rumuskan pertanyaan yang bisa dijawab dengan KPI: waktu tunggu, SLA, utilisasi, antrean, serta perbedaan P1/P2.
- Tujuan harus sesuai dengan eksperimen yang benar-benar dilakukan, yaitu 15 kombinasi workbook dan 100 replikasi per kombinasi.
- Batasi ruang lingkup: satu shift 9 jam, 90 hari data kalibrasi, abandonment tidak dimodelkan, serta panggilan yang tiba sebelum tutup tetap diselesaikan setelah jendela kedatangan berakhir.

### BAB 2 — Model dan Metodologi (Anggota 1, konsultasi Anggota 2)

- Terangkan dataset PhoneNow berisi 5.000 panggilan selama 90 hari. Kalibrasi laju dasar menggunakan paparan 90 × 9 jam, sekitar 6,1728 panggilan/jam.
- Durasi layanan dianalisis pada 4.054 panggilan yang dijawab. Lima kandidat yang dibandingkan adalah Uniform, Weibull, Gamma, Lognormal, dan Eksponensial. Uniform(30, 420) detik lolos uji K-S bootstrap dan memiliki AIC terendah dalam kandidat layanan.
- Jelaskan keterbatasan timestamp antar-kedatangan: timestamp sama dipertahankan sebagai interval nol; fitting kontinu dilakukan bersyarat pada interval positif dan tidak ada kandidat antar-kedatangan yang lolos K-S.
- Diagnostik hitungan per jam menolak Poisson homogen dan menunjukkan intensitas antarjam berbeda. Karena itu model operasional menggunakan laju Poisson yang berubah per jam serta variasi intensitas harian Gamma-Poisson. Sebut ini sebagai model operasional berdasarkan hitungan data, bukan sebagai hasil fit eksponensial interarrival.
- Jelaskan DES: event kedatangan, request agen, mulai layanan, selesai layanan, jam simulasi, FCFS, dan antrean prioritas.
- Jelaskan Monte Carlo: 100 replikasi, seed `2026 + r` untuk `r=1..100` (2027–2126), CI 95%, serta common random numbers.
- Paparkan teori antrean sebagai benchmark: Pollaczek–Khinchine untuk S1, Cobham untuk S2, dan Erlang C dengan koreksi Allen–Cunneen untuk S3/S5. S4 dinilai dengan pembandingan simulasi, karena rumus tertutup tidak digunakan.

### BAB 3 — Implementasi dan Verifikasi (Anggota 2)

Gunakan [BAB_3.md](BAB_3.md) sebagai draf khusus implementasi terkini. Jelaskan fungsi tiga skrip di folder `program/`, path dataset/workbook, keluaran CSV, verifikasi timestamp dan konservasi entitas, definisi KPI, serta eksperimen validasi warm-up. Jangan memakai keterangan lama tentang shift 8 jam, 30 replikasi, Lognormal, atau skenario 8/10 agen.

### BAB 4 — Eksperimen dan Hasil (Anggota 2 dan 3)

Daftar skenario dibaca dari sheet `Skenario` pada workbook:

| ID | Aturan antrean | Server (c) | Faktor beban |
|---|---|---:|---|
| S1 | FCFS | 1 | 1; 1,5; 2 |
| S2 | Priority | 1 | 1; 1,5; 2 |
| S3 | FCFS | 3 | 1; 1,5; 2 |
| S4 | Priority | 3 | 1; 1,5; 2 |
| S5 (real case) | FCFS | 8 | 1; 1,5; 2 |

Dengan demikian terdapat 5 × 3 = 15 kombinasi; setiap kombinasi memiliki 100 replikasi. Faktor beban `k` mengalikan laju kedatangan. Sajikan rata-rata dan CI 95%, bukan hanya satu angka. KPI SLA menggunakan waktu tunggu **≤60 detik**. Gunakan grafik `outputs/visualisasi/` dan tabel terkait di `outputs/`.

Pisahkan dua analisis teori:

1. `theoretical_validation.csv`: teori steady-state dibandingkan dengan simulasi operasional satu shift yang memakai laju kedatangan berubah.
2. `steady_state_theoretical_validation.csv`: validasi formula terpisah memakai Poisson homogen, satu shift warm-up 9 jam, lalu satu shift ukur 9 jam.

Hasil validasi tidak semuanya berada dalam CI 95%. Nyatakan hasil yang cocok dan tidak cocok secara spesifik; jangan mengklaim seluruh rumus tervalidasi sempurna. Untuk S4, gunakan `s4_priority_comparison.csv` untuk menerangkan pergeseran waktu tunggu P1 dan P2.

### BAB 5 — Pembahasan dan Rekomendasi (Anggota 3)

- Hubungkan hasil dengan rumusan masalah, bukan sekadar mengulang tabel.
- Bahas trade-off: prioritas dapat mengurangi tunggu P1 tetapi memperpanjang tunggu P2; kapasitas server yang lebih besar dapat mengurangi tunggu tetapi menurunkan utilisasi.
- Tafsirkan CI ketika membandingkan angka. Untuk S4 gunakan perbedaan berpasangan dengan CI, bukan hanya membandingkan dua rata-rata terpisah.
- Jelaskan bahwa utilisasi rendah bukan pengukuran biaya langsung; rekomendasi biaya perlu data biaya agen yang tidak tersedia di model.
- Cantumkan keterbatasan: abandonment, kebutuhan keterampilan agen, variasi harian yang belum seluruhnya terjelaskan, resolusi timestamp, serta pendekatan steady-state.

### BAB 6 — Kesimpulan dan Pengembangan (seluruh anggota)

Jawab setiap rumusan masalah dengan hasil terukur. Rekomendasi harus dibatasi pada skenario dan parameter yang diuji. Saran pengembangan dapat mencakup abandonment, skill-based routing, pemodelan kapasitas per jam, atau data biaya operasional.

## Berkas hasil yang dirujuk

- `outputs/distribution_fit.csv` dan `outputs/calibration_statistics.csv`: fitting dan parameter.
- `outputs/arrival_count_diagnostics.csv` serta `outputs/arrival_hourly_counts.csv`: kecocokan pola kedatangan.
- `outputs/simulation_summary.csv` dan `outputs/simulation_confidence_intervals.csv`: hasil replikasi dan CI.
- `outputs/s4_priority_comparison.csv`: selisih berpasangan S4–S3.
- `outputs/theoretical_validation.csv` dan `outputs/steady_state_theoretical_validation.csv`: dua jenis pembandingan teori.
- `outputs/visualisasi/`: grafik; `METODE_DAN_VERIFIKASI.md`: panduan membaca kode, tabel, grafik, dan metode.
