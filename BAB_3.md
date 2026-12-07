# BAB 3 — Implementasi dan Verifikasi

## 3.1 Lingkungan Komputasi

Implementasi dan pengolahan hasil dilakukan menggunakan Python 3.11.6. Pustaka yang digunakan pada lingkungan eksekusi saat ini adalah SimPy 4.1.2, NumPy 2.4.6, Pandas 2.3.3, SciPy 1.15.2, dan Matplotlib 3.10.0. SimPy menyediakan mekanisme kejadian diskrit dan resource server; NumPy menangani bilangan acak; Pandas membaca dataset dan mengolah tabel keluaran; SciPy digunakan untuk fitting distribusi dan perhitungan statistik; sedangkan Matplotlib menghasilkan grafik.

Program dapat dijalankan dari direktori utama proyek. Dataset dibaca dari folder proyek; parameter eksperimen ditetapkan dalam kode di `program/konfigurasi_simulasi.py`, sedangkan tabel hasil dan gambar disimpan ke folder `outputs/`. Workbook parameter menjadi dokumen referensi dan tidak dibaca saat program berjalan. Versi pustaka di atas mencatat lingkungan yang digunakan ketika naskah ini disusun; untuk reproduksi yang konsisten, versi Python dan pustaka sebaiknya dicantumkan atau dikunci pada berkas dependensi proyek.

## 3.2 Struktur Program

Tiga skrip yang dijalankan dan satu modul konfigurasi ditempatkan di folder `program/`. Masukan data berada pada `data/call-center-dataset/01 Call-Center-Dataset.xlsx`; parameter eksperimen ditetapkan dalam `program/konfigurasi_simulasi.py`. Workbook parameter hanya menjadi referensi dokumentasi. Alur pengolahan dimulai dari simulasi, dilanjutkan analisis statistik atas hasil simulasi, kemudian pembuatan grafik dari berkas keluaran.

| Berkas | Tanggung jawab utama | Masukan dan keluaran utama |
|---|---|---|
| `program/konfigurasi_simulasi.py` | Menyimpan parameter model, daftar enam konfigurasi skenario, dan faktor beban. Menjadi sumber konfigurasi untuk simulasi dan analisis. | Parameter kode; tidak menghasilkan berkas keluaran. |
| `program/simulasi_cs.py` | Membaca konfigurasi kode, mengkalibrasi kedatangan serta topik dari dataset, menjalankan DES dan validasi warm-up, lalu memeriksa konsistensi hasil. | Masukan: dataset Call Center dan konfigurasi kode. Keluaran: log panggilan, monitor antrean, ringkasan replikasi, dan hasil simulasi validasi di `outputs/`. |
| `program/analisis_model.py` | Membaca dataset dan ringkasan simulasi; melakukan fitting kandidat distribusi, diagnostik kedatangan, perhitungan interval kepercayaan, serta pembandingan terhadap teori antrean serta perbandingan S4 terhadap S3. | Masukan: dataset dan CSV hasil simulasi. Keluaran: tabel fitting, diagnostik, statistik, interval kepercayaan, dan validasi teori di `outputs/`. Skrip ini tidak menjalankan ulang DES utama. |
| `program/visualisasi_hasil.py` | Membaca ringkasan dan monitor antrean untuk menyusun grafik hasil simulasi serta panduan presentasi. | Masukan: `simulation_summary.csv` dan `simulation_queue_monitor.csv`. Keluaran: berkas gambar di `outputs/visualisasi/`. Skrip ini tidak menjalankan simulasi. |

Secara ringkas, hubungan antarberkas adalah:

```text
Dataset + konfigurasi kode
             |
             v
     simulasi_cs.py
             |
             +--> CSV log, monitor, ringkasan, dan validasi
                         |
                         +--> analisis_model.py --> tabel analisis
                         |
                         +--> visualisasi_hasil.py --> grafik PNG
```

Dengan pemisahan tersebut, simulasi dapat dijalankan untuk memperbarui hasil eksperimen; analisis dan visualisasi dapat dijalankan kembali secara terpisah selama CSV masukan yang diperlukan tersedia. Uraian rinci tentang event, replikasi, verifikasi, dan definisi indikator kinerja disajikan pada subbab berikutnya.

## 3.3 Logika Discrete Event Simulation

Satu panggilan melewati event kedatangan, permintaan resource, mulai layanan, dan selesai layanan. Jam SimPy bergerak ke waktu event berikutnya, bukan bertambah dengan langkah waktu tetap. Waktu tunggu dihitung dari kedatangan sampai layanan dimulai; waktu layanan dibangkitkan dari Uniform(30, 420) detik.

`simpy.Resource` menerapkan FCFS dan `simpy.PriorityResource` menerapkan urutan prioritas non-preemptive: P1 memiliki rank 0 dan P2 rank 1. Daftar skenario disimpan di `program/konfigurasi_simulasi.py`: S1 FCFS c=1; S2 Priority c=1; S3 FCFS c=3; S4 Priority c=3; serta S5 c=8 dengan FCFS dan Priority. Enam konfigurasi diuji pada faktor beban 1, 1,5, dan 2 sehingga ada 18 kombinasi.

Kedatangan berhenti setelah jendela shift 9 jam, tetapi panggilan yang sudah tiba tetap diproses sampai selesai. Utilisasi dihitung sebagai waktu agen sibuk yang beririsan dengan jendela ukur dibagi kapasitas agen × lama jendela. Panjang antrean maksimum diperbarui pada setiap event kedatangan setelah request resource masuk; nilai ini tidak bergantung pada monitor berkala lima menit.

## 3.4 Replikasi dan pengendalian bilangan acak

Setiap kombinasi skenario dijalankan 100 kali. Seed dasar adalah 2026 dan seed replikasi dihitung dengan `2026 + r`, untuk r=1 sampai 100 (2027 sampai 2126). Seed yang sama dipakai lintas-skenario untuk mendukung common random numbers. Generator utama menghasilkan waktu antar-kedatangan Eksponensial dengan rate konstan per replikasi, pemilihan topik, dan durasi layanan Uniform.

CI 95% dihitung dari KPI antar-replikasi menggunakan distribusi t. KPI yang diringkas mencakup waktu tunggu total/P1/P2, SLA total/P1/P2, utilisasi, dan panjang maksimum antrean.

## 3.5 Validasi statistik dan teori antrean

Kode memeriksa kesesuaian waktu (Departure = Arrival + Wait + Service), waktu tunggu non-negatif, layanan positif, dan konservasi panggilan yang masuk ke kohor pengukuran. Tabel KPI juga mendefinisikan SLA sebagai tunggu ≤60 detik, utilisasi berdasarkan overlap waktu, dan panjang antrean hanya untuk entitas yang sedang menunggu.

Rumus antrean digunakan sebagai benchmark: Pollaczek–Khinchine untuk S1 M/G/1, Cobham untuk S2 prioritas satu server, serta Erlang C dengan koreksi Allen–Cunneen untuk S3 dan S5. S4 dinilai melalui perbandingan berpasangan S4 Priority (c=3) terhadap S3 FCFS (c=3) pada seed dan faktor beban sama; tidak ada rumus tertutup S4 yang digunakan.

Validasi rumus dilakukan pada eksperimen terpisah dengan satu shift warm-up 9 jam dan satu shift pengukuran 9 jam, 100 replikasi per kombinasi. Kedatangannya Poisson homogen dengan λ rata-rata agar sesuai asumsi rumus. Hasil validasi tidak seluruhnya masuk CI 95%: S1 pada faktor 2 berada sedikit di luar; nilai teori S2 P1/P2 masuk CI untuk semua faktor, tetapi hasil gabungan pada faktor 2 di luar; S3 masuk CI pada faktor 1, sedangkan faktor 1,5 dan 2 di luar. Allen–Cunneen merupakan pendekatan. Oleh sebab itu, hasil ini tidak dinyatakan sebagai validasi sempurna. Eksperimen operasional dan validasi berbeda pada kondisi awal: operasional mulai kosong tanpa warm-up, sedangkan validasi memiliki warm-up.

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
