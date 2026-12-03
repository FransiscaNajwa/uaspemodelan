# BAB 3 — Implementasi dan Verifikasi

## 3.1 Perangkat dan struktur program

Model dibuat dengan Python, SimPy, NumPy, Pandas, SciPy, dan Matplotlib. SimPy digunakan untuk simulasi kejadian diskrit; NumPy untuk pembangkitan bilangan acak; Pandas untuk membaca dataset, menyusun event log, serta menghasilkan CSV; SciPy untuk fitting distribusi, uji statistik, interval kepercayaan, dan perhitungan teori; Matplotlib untuk visualisasi.

Tiga skrip program dikelompokkan di folder `program/`:

| Skrip | Fungsi |
|---|---|
| `program/simulasi_cs.py` | Membaca workbook dan dataset, menjalankan 15 kombinasi skenario dengan 100 replikasi, lalu membuat event log, monitor, ringkasan, dan eksperimen validasi warm-up. |
| `program/analisis_model.py` | Fitting distribusi, diagnostik kedatangan, statistik kalibrasi, CI 95%, pembandingan S4, dan validasi teori. Tidak menjalankan DES utama. |
| `program/visualisasi_hasil.py` | Membuat grafik dari ringkasan dan monitor simulasi yang sudah tersimpan. |

Data dan parameter dibaca dari `data/call-center-dataset/01 Call-Center-Dataset.xlsx` serta `Parameter_Simulasi_Customer_Service.xlsx`. Seluruh hasil ditulis ke `outputs/`.

## 3.2 Data dan parameter model

Dataset terdiri atas 5.000 panggilan selama 90 hari. Laju dasar dihitung dari total panggilan dibagi paparan 90 × 9 jam, yaitu sekitar 6,1728 panggilan/jam. Durasi layanan memakai Uniform(30, 420) detik, dengan E[S]=225 detik. Panggilan Payment related dan Technical Support menjadi kelas prioritas P1; topik lainnya P2. Panggilan yang tidak dijawab pada dataset tidak dimodelkan sebagai abandonment; semua panggilan yang dihasilkan dalam DES tetap menunggu sampai dilayani.

Durasi layanan dibandingkan dengan lima kandidat distribusi: Uniform, Weibull, Gamma, Lognormal, dan Eksponensial. Parameter diestimasi dari data. Uji K-S menggunakan bootstrap parametrik 499 sampel dengan fitting ulang; AIC digunakan sebagai ukuran perbandingan pada sampel yang sama. Uniform(30, 420) lolos K-S dengan statistik 0,0122 dan p bootstrap 0,58, serta memiliki AIC terendah di antara kandidat layanan.

Diagnostik hitungan kedatangan per jam menolak Poisson homogen: indeks dispersi adalah 1,97 dan uji Pearson memiliki p < 1e-300. Intensitas menurut jam juga tidak sama (p=0,0363). Hitungan harian memiliki mean 55,56 dan varians 102,65. Dengan temuan tersebut, simulasi operasional memakai proses Poisson tak homogen: laju eksponensial per jam mengikuti profil rata-rata dataset, disertai pengali intensitas harian Gamma-Poisson dengan shape 65,531. Faktor beban k dari workbook mengalikan laju. Ini merupakan penyesuaian terhadap pola data; model tersebut tidak mengasumsikan satu λ konstan sepanjang hari.

Timestamp yang sama dipertahankan saat membentuk interarrival. Dari 4.910 interval dalam tanggal yang sama, 2.579 (52,5%) bernilai nol. Lima kandidat kontinu untuk interarrival diuji pada 2.331 interval positif dan tidak ada yang lolos K-S. Karena itu, distribusi eksponensial tidak dinyatakan sebagai hasil fit yang didukung data; model kedatangan operasional dikalibrasi dari hitungan per jam dan harian.

## 3.3 Logika Discrete Event Simulation

Satu panggilan melewati event kedatangan, permintaan resource, mulai layanan, dan selesai layanan. Jam SimPy bergerak ke waktu event berikutnya, bukan bertambah dengan langkah waktu tetap. Waktu tunggu dihitung dari kedatangan sampai layanan dimulai; waktu layanan dibangkitkan dari Uniform(30, 420) detik.

`simpy.Resource` menerapkan FCFS dan `simpy.PriorityResource` menerapkan urutan prioritas non-preemptive: P1 memiliki rank 0 dan P2 rank 1. Skenario dan kapasitas dibaca dari sheet `Skenario` pada workbook, sehingga seluruh 15 kombinasi S1–S5 dengan faktor beban 1, 1,5, dan 2 dijalankan.

Kedatangan berhenti setelah jendela shift 9 jam, tetapi panggilan yang sudah tiba tetap diproses sampai selesai. Utilisasi dihitung sebagai waktu agen sibuk yang beririsan dengan jendela ukur dibagi kapasitas agen × lama jendela. Panjang antrean maksimum diperbarui pada setiap event kedatangan setelah request resource masuk; nilai ini tidak bergantung pada monitor berkala lima menit.

## 3.4 Replikasi dan pengendalian bilangan acak

Setiap kombinasi skenario dijalankan 100 kali. Seed dasar adalah 2026 dan seed replikasi dihitung dengan `2026 + r`, untuk r=1 sampai 100 (2027–2126). Seed yang sama dipakai lintas-skenario. Hazard eksponensial dibawa melintasi perubahan laju per jam, dan intensitas harian memakai aliran acak terpisah yang di-seed konsisten. Pengaturan ini mendukung common random numbers agar perbandingan skenario lebih adil.

CI 95% dihitung dari KPI antar-replikasi menggunakan distribusi t. KPI yang diringkas mencakup waktu tunggu total/P1/P2, SLA total/P1/P2, utilisasi, dan panjang maksimum antrean.

## 3.5 Validasi statistik dan teori antrean

Kode memeriksa kesesuaian waktu (Departure = Arrival + Wait + Service), waktu tunggu non-negatif, layanan positif, dan konservasi panggilan yang masuk ke kohor pengukuran. Tabel KPI juga mendefinisikan SLA sebagai tunggu ≤60 detik, utilisasi berdasarkan overlap waktu, dan panjang antrean hanya untuk entitas yang sedang menunggu.

Rumus antrean digunakan sebagai benchmark: Pollaczek–Khinchine untuk S1 M/G/1, Cobham untuk S2 prioritas satu server, serta Erlang C dengan koreksi Allen–Cunneen untuk S3 dan S5. S4 dinilai melalui perbandingan berpasangan S4 Priority (c=3) terhadap S3 FCFS (c=3) pada seed dan faktor beban sama; tidak ada rumus tertutup S4 yang digunakan.

Validasi rumus dilakukan pada eksperimen terpisah dengan satu shift warm-up 9 jam dan satu shift pengukuran 9 jam, 100 replikasi per kombinasi. Kedatangannya Poisson homogen dengan λ rata-rata agar sesuai asumsi rumus. Hasil validasi tidak seluruhnya masuk CI 95%: S1 pada faktor 2 berada sedikit di luar; nilai teori S2 P1/P2 masuk CI untuk semua faktor, tetapi hasil gabungan pada faktor 2 di luar; S3 masuk CI pada faktor 1, sedangkan faktor 1,5 dan 2 di luar. Allen–Cunneen merupakan pendekatan. Oleh sebab itu, hasil ini tidak dinyatakan sebagai validasi sempurna. Rumus steady-state juga tidak diterapkan langsung pada model operasional NHPP.

## 3.6 Berkas keluaran

| Keluaran | Kegunaan |
|---|---|
| `outputs/simulation_results.csv` | Event log panggilan per skenario dan replikasi. |
| `outputs/simulation_queue_monitor.csv` | Cuplikan antrean dan agen sibuk tiap lima menit untuk grafik dinamika. |
| `outputs/simulation_summary.csv` | KPI tiap replikasi dan kombinasi skenario. |
| `outputs/simulation_confidence_intervals.csv` | Rata-rata dan CI 95% dari 100 replikasi per kombinasi. |
| `outputs/distribution_fit.csv`, `calibration_statistics.csv` | Hasil fitting dan parameter kalibrasi. |
| `outputs/arrival_count_diagnostics.csv`, `arrival_hourly_counts.csv` | Uji Poisson/homogenitas dan profil laju per jam. |
| `outputs/theoretical_validation.csv` | Benchmark teori terhadap simulasi operasional satu shift. |
| `outputs/steady_state_validation_simulation.csv`, `steady_state_theoretical_validation.csv` | Eksperimen warm-up dan pembanding rumus pada asumsi Poisson homogen. |
| `outputs/s4_priority_comparison.csv` | Perbedaan KPI S4 terhadap S3 secara berpasangan. |
| `outputs/visualisasi/*.png` | Grafik waktu tunggu, SLA, utilisasi, prioritas, dan dinamika antrean. |

## 3.7 Reproduksi hasil

Dari direktori utama proyek, jalankan:

```powershell
python program\simulasi_cs.py
python program\analisis_model.py
python program\visualisasi_hasil.py
```

Perintah pertama menjalankan ulang simulasi dan analisis; perintah kedua hanya menghitung ulang tabel analisis; perintah ketiga hanya memperbarui grafik. Panduan pembacaan kolom, grafik, metode, dan keterbatasan terdapat di `METODE_DAN_VERIFIKASI.md`.
