# FORMAT DAN TEMPLATE LAPORAN PROJECT AKHIR SEMESTER
## Workshop Pemodelan dan Simulasi

Format ini disusun mengacu secara langsung pada **Dokumen Petunjuk Project Akhir Semester (Bagian 6, 7, 9, dan 11)** serta disesuaikan secara aplikatif untuk topik **Layanan Customer Service Digital (Studi Kasus: PhoneNow Call Center)**.

---

# STRUKTUR LAPORAN

```
HALAMAN JUDUL (COVER)
ABSTRAK
DAFTAR ISI
DAFTAR GAMBAR
DAFTAR TABEL

BAB 1 PENDAHULUAN
  1.1 Latar Belakang
  1.2 Rumusan Masalah
  1.3 Tujuan Proyek
  1.4 Batasan Masalah / Ruang Lingkup Sistem

BAB 2 MODEL DAN METODOLOGI
  2.1 Deskripsi Sistem Layanan Customer Service Digital
  2.2 Asumsi Pemodelan
  2.3 Entitas, Variabel, dan Parameter Sistem
  2.4 Metode Simulasi (Discrete Event Simulation - DES)
  2.5 Alur Logika Pemodelan (Flowchart Model Konseptual)

BAB 3 IMPLEMENTASI DAN VERIFIKASI
  3.1 Perangkat Lunak dan Lingkungan Komputasi
  3.2 Struktur Program dan Model Komputasional (SimPy)
  3.3 Sumber dan Pembangkitan Data (Kaggle Dataset Benchmark)
  3.4 Verifikasi Model Komputasional

BAB 4 EKSPERIMEN DAN HASIL SIMULASI
  4.1 Desain Skenario Eksperimen (Minimal 3 Skenario)
  4.2 Indikator Kinerja Kunci (KPI)
  4.3 Hasil Simulasi dan Tabulasi Metrik
  4.4 Visualisasi Kinerja (Grafik Boxplot dan Dinamika Antrean)

BAB 5 PEMBAHASAN DAN REKOMENDASI
  5.1 Interpretasi Hasil Simulasi
  5.2 Perbandingan Kinerja Antar-Skenario
  5.3 Analisis Trade-off Antarindikator (Service Level vs Biaya Operasional)
  5.4 Rekomendasi Kebijakan Operasional

BAB 6 KESIMPULAN DAN PENGEMBANGAN
  6.1 Kesimpulan
  6.2 Keterbatasan Model
  6.3 Saran dan Rencana Pengembangan Lanjutan

DAFTAR PUSTAKA
LAMPIRAN
  Lampiran 1: Kode Program Simulasi Python (SimPy)
  Lampiran 2: Cuplikan Log Data Simulasi
```

---

# PANDUAN DAN PETUNJUK PENGISIAN SETIAP BAB

### COVER (HALAMAN JUDUL)
* **Judul Proyek:** Ditulis huruf kapital, ringkas, dan memuat metode serta studi kasus.  
  *Contoh:* **PEMODELAN DAN SIMULASI ANTREAN LAYANAN CUSTOMER SERVICE DIGITAL BERBASIS DISCRETE EVENT SIMULATION MENGGUNAKAN SIMPY (STUDI KASUS: PHONENOW CALL CENTER)**
* **Identitas Kelompok:**
  * Nama Mahasiswa 1 / NIM (Penanggung Jawab: Pemodelan)
  * Nama Mahasiswa 2 / NIM (Penanggung Jawab: Implementasi)
  * Nama Mahasiswa 3 / NIM (Penanggung Jawab: Analisis & Laporan)
* **Informasi Kelas:** Workshop Pemodelan dan Simulasi, Program Studi, Jurusan, Perguruan Tinggi, Bulan & Tahun (2026).

---

### ABSTRAK
* Ditulis dalam 1 paragraf (200–300 kata).
* Memuat:
  1. Latar belakang urgensi penanganan antrean pelanggan digital.
  2. Pendekatan metode simulasi (*Discrete Event Simulation* / DES berbasis Python SimPy) dan sumber dataset (Kaggle PhoneNow Call Center).
  3. Tiga skenario yang diuji (Skenario 1 Baseline FCFS, Skenario 2 Priority Queue, Skenario 3 Multi-Server Scaling).
  4. Hasil kuantitatif utama (misal: persentase penurunan waktu tunggu untuk isu kritis, utilisasi agen, kepatuhan SLA).
  5. Rekomendasi kebijakan terbaik.
* **Kata Kunci:** *Discrete Event Simulation*, *SimPy*, *Layanan Pelanggan Digital*, *Teori Antrean*, *Priority Queue*.

---

### BAB 1: PENDAHULUAN *(Penanggung Jawab: Anggota 1)*
* **1.1 Latar Belakang:**
  * Pertumbuhan interaksi pelanggan digital secara *omnichannel* (panggilan suara, *live chat*).
  * Masalah umum: waktu tunggu tinggi saat lonjakan panggilan, keterbatasan jumlah staf (*server*), dan risiko pembatalan panggilan (*abandonment*).
  * Mengapa butuh simulasi? Simulasi memungkinkan evaluasi kebijakan operasional tanpa risiko mengganggu operasional nyata.
* **1.2 Rumusan Masalah:**
  * Bagaimana kinerja waktu tunggu dan utilisasi agen pada sistem antrean konvensional FCFS (*baseline*)?
  * Bagaimana pengaruh penerapan disiplin *Priority Queue* terhadap penurunan waktu tunggu panggilan berkategori kritis (*Payment & Technical Support*)?
  * Bagaimana *trade-off* antara peningkatan jumlah agen (*multi-server*) terhadap kepatuhan SLA dan efisiensi biaya staf?
* **1.3 Tujuan Proyek:**
  * Membangun model komputasional antrean layanan CS digital berbasis SimPy.
  * Menganalisis perbandingan kinerja 3 skenario kebijakan operasional.
  * Memberikan rekomendasi skenario paling optimal berbasis data simulasi.
* **1.4 Batasan Masalah:**
  * Jam operasional yang disimulasikan adalah 1 hari kerja (8 jam = 480 menit).
  * Agen diasumsikan bertindak mandiri tanpa jeda istirahat di luar penanganan panggilan (*non-preemptive*).
  * Data empiris dikalibrasi berdasarkan dataset sekunder *PwC PhoneNow Call Center* dari Kaggle.

---

### BAB 2: MODEL DAN METODOLOGI *(Penanggung Jawab: Anggota 1)*
* **2.1 Deskripsi Sistem:** Gambaran cara kerja antrean panggilan masuk, penempatan dalam antrean, hingga alokasi agen.
* **2.2 Asumsi Pemodelan:**
  * Pola kedatangan panggilan bersifat acak independen (Proses Poisson).
  * Waktu penanganan bervariasi mengikuti distribusi Lognormal (non-negatif dengan *right skew*).
  * Pelanggan yang menunggu melebihi batas toleransi tertentu akan membatalkan panggilan (*abandon/reneging*).
* **2.3 Entitas, Variabel, dan Parameter Sistem:**
  * **Entitas:** Panggilan Pelanggan (*Customer Call*).
  * **Resource:** Agen Customer Service ($c = 8$ agen pada baseline).
  * **Variabel Keputusan:** Disiplin antrean (FCFS vs Priority) dan Kapasitas Server ($c$).
  * **Parameter Statistik (dari Dataset PhoneNow):**
    * Laju Kedatangan ($\lambda$): $\approx 0.45$ panggilan/menit (rata-rata jeda kedatangan 2.2 menit).
    * Durasi Penanganan ($\mu$): rata-rata 8.5 menit (standar deviasi 3.2 menit).
    * Proporsi Topik Panggilan: *Payment* (25%), *Tech Support* (20%), *Contract* (20%), *Streaming* (18%), *Admin* (17%).
* **2.4 Metode Simulasi:** Penjelasan konsep *Discrete Event Simulation* (DES), *event notice*, *simulation clock*, dan mekanisme *yield timeout* di SimPy.
* **2.5 Alur Logika Pemodelan:** Diagram alir (*flowchart*) kedatangan pelanggan, penentuan prioritas, pengalokasian agen, hingga terminasi panggilan.

---

### BAB 3: IMPLEMENTASI DAN VERIFIKASI *(Penanggung Jawab: Anggota 2)*
* **3.1 Perangkat Lunak:** Python 3.11, Library `simpy` (mesin DES), `numpy` & `scipy` (pembangkitan distribusi), `pandas` (pencatatan event log), `matplotlib` & `seaborn` (grafik).
* **3.2 Struktur Program:**
  * Modul generator kedatangan: `customer_arrival_generator()`
  * Modul proses pelayanan: `service_process()`
  * Struktur pemantau antrean (*queue monitor*).
* **3.3 Sumber dan Pembangkitan Data:**
  * Sumber data: Dataset sekunder Kaggle ([akash1vishwakarma/call-center-dataset](https://www.kaggle.com/datasets/akash1vishwakarma/call-center-dataset)).
  * Penjelasan pembangkitan data sintetis terkontrol dengan penetapan *random seed* (misal: seed 42) untuk replikasi ilmiah.
* **3.4 Verifikasi Model Komputasional:**
  * Uji konsistensi logika: tidak ada durasi tunggu negatif, total pelanggan selesai = pelanggan masuk - pelanggan dalam antrean.
  * Uji sensitivitas (*sanity check*): peningkatan laju kedatangan $\lambda$ terbukti meningkatkan panjang antrean secara proporsional.

---

### BAB 4: EKSPERIMEN DAN HASIL SIMULASI *(Penanggung Jawab: Anggota 3)*
* **4.1 Desain Skenario Eksperimen:**
  * **Skenario 1 (Baseline - FCFS):** Disiplin FCFS murni, kapasitas agen $c = 8$.
  * **Skenario 2 (Priority Queue):** Disiplin antrean berbasis prioritas (Topik *Payment & Tech Support* diberi prioritas lebih tinggi), kapasitas tetap $c = 8$.
  * **Skenario 3 (Multi-Server Scaling):** Penambahan kapasitas staf agen menjadi $c = 10$ atau pemisahan pool khusus isu prioritas.
* **4.2 Indikator Kinerja Kunci (KPI):**
  1. *Average Waiting Time* (detik / menit) total dan per kategori topik.
  2. *Agent Utilization Rate* (% waktu sibuk agen).
  3. *SLA Compliance Rate* (% panggilan terjawab $< 60$ detik).
  4. *Abandonment Rate* (% panggilan dibatalkan oleh pelanggan).
* **4.3 Hasil Simulasi (Tabel Rangkuman):**
  * Menampilkan tabel hasil replikasi rata-rata (misal 30 run) lengkap dengan standar deviasi / interval kepercayaan 95%.
* **4.4 Visualisasi Kinerja:**
  * **Grafik 1 (Boxplot):** Sebaran waktu tunggu panggilan antar-skenario.
  * **Grafik 2 (Line Chart):** Fluktuasi panjang antrean dan jumlah agen sibuk sepanjang jam operasional.

---

### BAB 5: PEMBAHASAN DAN REKOMENDASI *(Penanggung Jawab: Anggota 3)*
* **5.1 Interpretasi Hasil:** Membedah makna angka hasil eksperimen di Bab 4.
* **5.2 Perbandingan Antar-Skenario:** Menjelaskan secara kuantitatif seberapa besar efisiensi yang diperoleh Skenario 2 dan 3 dibandingkan Skenario 1.
* **5.3 Analisis Trade-off:**
  * Skenario 2 (Priority Queue) berhasil memangkas waktu tunggu keluhan kritis tanpa biaya tambahan, namun sedikit menaikkan waktu tunggu topik umum.
  * Skenario 3 (Penambahan Agen) memangkas seluruh antrean secara drastis, tetapi meningkatkan biaya gaji staf dan menurunkan utilisasi agen (*idle time* naik).
* **5.4 Rekomendasi Kebijakan Operasional:** Menentukan skenario terbaik bagi manajemen call center dengan pertimbangan biaya vs kepuasan pelanggan.

---

### BAB 6: KESIMPULAN DAN PENGEMBANGAN *(Penanggung Jawab: Anggota 3 & Seluruh Tim)*
* **6.1 Kesimpulan:** Menjawab langsung seluruh pertanyaan masalah di Bab 1.
* **6.2 Keterbatasan Model:** Mengakui keterbatasan asumsi (misal: belum memodelkan keterampilan agen bertingkat / *skill-based routing*, belum memperhitungkan waktu istirahat acak agen).
* **6.3 Saran Pengembangan Lanjutan:** Rekomendasi penambahan fitur (misal: integrasi chatbot AI sebelum dialihkan ke agen manusia, atau penjadwalan dinamis shift staf).

---

### DAFTAR PUSTAKA & LAMPIRAN
* **Daftar Pustaka:** Format IEEE / APA mencakup referensi buku teori antrean, dokumentasi SimPy, dan tautan dataset Kaggle.
* **Lampiran 1:** Kode sumber Python (`.py`) lengkap dan bersih.
* **Lampiran 2:** Contoh cuplikan 20–30 baris data log hasil simulasi (`.csv`).
