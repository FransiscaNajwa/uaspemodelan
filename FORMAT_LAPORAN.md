# Format dan Template Laporan Proyek Akhir

## Workshop Pemodelan dan Simulasi

Template ini diselaraskan dengan implementasi proyek antrean PhoneNow yang saat ini ada di repo. Struktur enam bab mengikuti format laporan proyek; angka dan asumsi pada naskah akhir perlu dicocokkan dengan konfigurasi kode, workbook referensi, serta keluaran terbaru.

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
  2.2 Data dan Pengolahan
  2.3 Parameter Hasil Pengolahan Data
  2.4 Fitting Distribusi Probabilitas
  2.5 Kategori Prioritas Panggilan
  2.6 Asumsi dan Batasan Model
  2.7 Model Konseptual
  2.8 Rancangan Skenario Eksperimen
  2.9 Metode Simulasi
  2.10 Model Matematika dan Teori Antrean
  2.11 Verifikasi dan Validasi
  2.12 Indikator Kinerja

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
- Tujuan harus sesuai dengan eksperimen yang benar-benar dilakukan, yaitu 18 kombinasi konfigurasi kode dan 100 replikasi per kombinasi.
- Batasi ruang lingkup: satu shift 9 jam, 90 hari data kalibrasi, abandonment tidak dimodelkan, serta panggilan yang tiba sebelum tutup tetap diselesaikan setelah jendela kedatangan berakhir.

### BAB 2 — Model dan Metodologi (Anggota 1, konsultasi Anggota 2)

#### 2.1 Deskripsi Sistem

Gambarkan alur panggilan dari kedatangan, menunggu bila agen sibuk, mulai layanan, hingga selesai. Jelaskan aturan FCFS dan Priority non-preemptive yang diuji. Jangan menyatakan aturan historis yang tidak tercatat dalam dataset sebagai fakta.

#### 2.2 Data dan Pengolahan

Dataset berisi sepuluh kolom: Call Id, Agent, Date, Time, Topic, Answered (Y/N), Resolved, Speed of answer in seconds, AvgTalkDuration, dan Satisfaction rating. Jelaskan penggabungan Date/Time, konversi AvgTalkDuration ke detik, pemisahan 4.054 panggilan dijawab dan 946 tidak dijawab, serta perhitungan hitungan per tanggal/jam dan interval antarbaris panggilan dalam tanggal yang sama. Timestamp sama dipertahankan sebagai interval nol. Sebutkan kolom yang tidak digunakan dalam model antrean.

#### 2.3 Parameter Hasil Pengolahan Data

Sajikan 5.000 panggilan selama 90 hari, proporsi dijawab/tidak dijawab, paparan 90 × 9 jam, λ dasar sekitar 6,1728 panggilan/jam, statistik layanan empiris, parameter Uniform operasional, proporsi P1/P2, dan beban penawaran. Beri label bahwa 1/λ ≈ 583 detik merupakan kebalikan laju agregat, bukan mean empiris interval timestamp. Bedakan statistik empiris dengan parameter distribusi yang dipakai model.

#### 2.4 Fitting Distribusi Probabilitas

Bandingkan lima kandidat layanan (Uniform, Weibull, Gamma, Lognormal, Eksponensial) pada 4.054 durasi layanan. Hasil terbaru: Uniform(30, 420) memiliki statistik K-S 0,0122, nilai kritis bootstrap 0,0201, p bootstrap 0,580, AIC 48.377,5, dan lolos K-S. Uji K-S memakai bootstrap parametrik 499 sampel dengan parameter di-fit ulang. Lokasi dan skala Uniform diestimasi; kandidat positif selain Uniform memakai loc=0. Interarrival diuji terpisah pada interval positif, dan tidak ada kandidat yang lolos K-S. Jelaskan bahwa keputusan fitting layanan dan model kedatangan merupakan dua hal berbeda.

#### 2.5 Kategori Prioritas Panggilan

Jelaskan P1 (Payment related dan Technical Support, 40,52%) dan P2 (topik lain, 59,48%). Dataset tidak mencatat kelas prioritas; pembagian tersebut adalah kebijakan eksperimen berdasarkan pertimbangan bisnis. Bedakan nilai historis kolom `Speed of answer in seconds` dari waktu tunggu antrean yang dihasilkan DES.

#### 2.6 Asumsi dan Batasan Model

Tuliskan bahwa waktu layanan Uniform(30, 420), server identik, kapasitas antrean tidak terbatas, abandonment tidak dimodelkan, prioritas non-preemptive, kedatangan berhenti pukul 18.00, dan panggilan yang sudah datang tetap diselesaikan. Simulasi operasional menggunakan waktu antar-kedatangan Eksponensial dengan rate konstan. Nyatakan bahwa ini adalah asumsi eksperimen karena diagnostik data menolak Poisson homogen; variasi laju per jam dan harian tidak dimasukkan ke model operasional. Timestamp kembar dan alasan panggilan `Answered=N` tidak dapat dijelaskan sepenuhnya oleh dataset. Bedakan asumsi simulasi operasional dari asumsi eksperimen validasi teori.

#### 2.7 Model Konseptual

Sajikan tabel entitas (panggilan), sumber daya (server/agen), input, variabel keadaan, dan output. Atribut panggilan dapat mencakup waktu datang, topik/kelas, waktu mulai dan selesai layanan, serta waktu tunggu. Variabel keadaan meliputi panjang antrean dan jumlah agen sibuk. Output mencakup waktu tunggu total/P1/P2, panjang antrean, utilisasi, SLA, serta jumlah panggilan dalam kohor yang selesai dilayani.

#### 2.8 Rancangan Skenario Eksperimen

Cantumkan enam konfigurasi: S1 FCFS c=1; S2 Priority c=1; S3 FCFS c=3; S4 Priority c=3; S5 FCFS c=8; dan varian S5 Priority c=8. Setiap konfigurasi diuji pada k=1, 1,5, dan 2, sehingga terdapat 18 kombinasi dengan 100 replikasi per kombinasi. S5 FCFS menjadi acuan delapan server; S5 Priority adalah alternatif kebijakan pada kapasitas yang sama.

#### 2.9 Metode Simulasi

Jelaskan DES di SimPy: peristiwa utama kedatangan dan selesai layanan, request resource, mekanisme FCFS/Priority, serta monitor antrean tiap lima menit. Jendela kedatangan satu replikasi utama adalah 09.00–18.00 (32.400 detik); panggilan tersisa kemudian diselesaikan. Sebutkan 100 replikasi, seed `2026 + r` untuk r=1..100 (2027–2126), CI 95%, dan penggunaan seed sama lintas-skenario untuk common random numbers. Dalam implementasi, generator utama digunakan untuk waktu antar-kedatangan Eksponensial, pemilihan topik, dan durasi layanan Uniform; tidak ada generator intensitas harian terpisah.

#### 2.10 Model Matematika dan Teori Antrean

Jelaskan λ, E[S], Var[S], E[S²], beban penawaran a=λE[S], dan utilisasi rata-rata per server ρ=a/c. Rumus pembanding: Pollaczek–Khinchine untuk S1, Cobham untuk P1/P2 pada S2, serta Erlang C dengan koreksi Allen–Cunneen untuk S3/S5 FCFS. S5 Priority c=8 tidak memakai rumus teori tertutup dalam analisis. Klasifikasi dan rumus M/G/c berlaku pada eksperimen validasi Poisson homogen; model operasional memakai Poisson homogen, tetapi dimulai dari sistem kosong tanpa warm-up sehingga teori steady-state tetap menjadi benchmark. S4 dan S5 Priority dievaluasi melalui simulasi karena rumus teori tertutup Priority multi-server tidak digunakan.

#### 2.11 Verifikasi dan Validasi

Verifikasi kode memeriksa waktu tunggu non-negatif, durasi layanan positif, identitas waktu selesai = datang + tunggu + layanan, dan konservasi panggilan dalam kohor pengukuran. Validasi membandingkan hasil fitting dan eksperimen warm-up terhadap rumus teori. Jelaskan hasil yang masuk dan tidak masuk CI 95% di BAB 4; jangan menyatakan semua rumus tervalidasi. Pemeriksaan konsistensi kode bukan bukti tunggal bahwa model mewakili kondisi nyata.

#### 2.12 Indikator Kinerja

Definisikan waktu tunggu sebagai waktu mulai layanan dikurangi waktu datang; laporkan keseluruhan dan P1/P2. Panjang antrean adalah jumlah panggilan yang sedang menunggu; nilai maksimum diperbarui pada setiap kedatangan. Rata-rata antrean dari monitor merupakan rata-rata cuplikan tiap lima menit, bukan integrasi waktu kontinu. Utilisasi dihitung dari waktu server sibuk yang beririsan dengan jendela ukur dibagi kapasitas × durasi jendela. SLA adalah proporsi panggilan dengan waktu tunggu ≤60 detik. Jika melaporkan throughput, bedakan jumlah panggilan kohor yang selesai dilayani dari laju penyelesaian per jam; semua panggilan yang dibangkitkan dalam model akhirnya diselesaikan.

### BAB 3 — Implementasi dan Verifikasi (Anggota 2)

Gunakan [BAB_3.md](BAB_3.md) sebagai draf khusus implementasi terkini. Jelaskan fungsi tiga skrip dan modul konfigurasi di folder `program/`, path dataset, workbook sebagai referensi, keluaran CSV, verifikasi timestamp dan konservasi entitas, definisi KPI, serta eksperimen validasi warm-up. Jangan memakai keterangan lama tentang shift 8 jam, 30 replikasi, Lognormal, atau skenario 8/10 agen.

### BAB 4 — Eksperimen dan Hasil (Anggota 2 dan 3)

Daftar skenario ditetapkan dalam modul `program/konfigurasi_simulasi.py`:

| ID             | Aturan antrean | Server (c) | Faktor beban |
| -------------- | -------------- | ---------: | ------------ |
| S1             | FCFS           |          1 | 1; 1,5; 2    |
| S2             | Priority       |          1 | 1; 1,5; 2    |
| S3             | FCFS           |          3 | 1; 1,5; 2    |
| S4             | Priority       |          3 | 1; 1,5; 2    |
| S5 (real case) | FCFS           |          8 | 1; 1,5; 2    |
| S5 (real case) | Priority       |          8 | 1; 1,5; 2    |

Dengan demikian terdapat 6 × 3 = 18 kombinasi; setiap kombinasi memiliki 100 replikasi. Faktor beban `k` mengalikan laju kedatangan. Sajikan rata-rata dan CI 95%, bukan hanya satu angka. KPI SLA menggunakan waktu tunggu **≤60 detik**. Gunakan grafik `outputs/visualisasi/` dan tabel terkait di `outputs/`.

Pisahkan dua analisis teori:

1. `theoretical_validation.csv`: teori steady-state dibandingkan dengan simulasi operasional satu shift yang memakai Poisson homogen dan mulai dari sistem kosong.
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
