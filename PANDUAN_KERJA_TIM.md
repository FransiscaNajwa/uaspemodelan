# PANDUAN KERJA DAN ROADMAP TIM PROYEK AKHIR

## Workshop Pemodelan dan Simulasi: Layanan Customer Service Digital

---

## 1. Profil Proyek

* **Topik Resmi:** Layanan Customer Service Digital (Topik No. 7 di Silabus)
* **Judul Studi Kasus:** *Pemodelan dan Simulasi Antrean Layanan Customer Support Omnichannel Berbasis Discrete Event Simulation (Studi Kasus: PhoneNow Call Center)*
* **Metode Utama:** *Discrete Event Simulation (DES)* + Distribusi Probabilitas & Replikasi Stokastik
* **Sumber Dataset:** [Kaggle: Call-Center-Dataset oleh Akash Vishwakarma](https://www.kaggle.com/datasets/akash1vishwakarma/call-center-dataset) (Data PhoneNow PwC, 5.000 panggilan)
* **Perangkat Lunak:** Python 3 (`simpy`, `numpy`, `pandas`, `matplotlib`, `seaborn`)
* **Durasi Pengerjaan:** 2 Minggu (14 Hari)
* **Output Wajib:**
  1. Program Komputasional Simulasi (dapat dijalankan dan didemonstrasikan)
  2. Laporan Lengkap (Cover s.d. BAB 6 + Lampiran)
  3. Slide Presentasi (Durasi 10–12 menit + Tanya Jawab)

---

## 2. Keterkaitan Antar-Tugas & Rantai Aliran Input-Output (Handover Pipeline)

Pengerjaan proyek ini **bukan kerja terisolasi**, melainkan membentuk sebuah **rantai pipa (*pipeline*) ketergantungan sekuensial**:

```mermaid
flowchart LR
    subgraph S1["ANGGOTA 1 (Pemodelan)"]
        direction TB
        A1_IN["INPUT:<br>• Dataset Mentah Kaggle<br>• Teori Antrean & Masalah"] --> A1_PROC["PROSES:<br>• Data Fitting (λ, μ)<br>• Aturan Prioritas Topik<br>• Rumus Asumsi Matematis"]
        A1_PROC --> A1_OUT["OUTPUT:<br>• Flowchart Konseptual<br>• Spesifikasi Parameter<br>• Draf BAB 1 & BAB 2"]
    end

    subgraph S2["ANGGOTA 2 (Implementasi)"]
        direction TB
        A2_IN["INPUT:<br>• Parameter & Distribusi dari A1<br>• Flowchart Logika Antrean dari A1"] --> A2_PROC["PROSES:<br>• Coding SimPy (3 Skenario)<br>• Setting Random Seeds<br>• Verifikasi & Debugging"]
        A2_PROC --> A2_OUT["OUTPUT:<br>• Script Python Siap Eksekusi<br>• File Log Simulasi (.csv)<br>• Draf BAB 3"]
    end

    subgraph S3["ANGGOTA 3 (Analisis & Laporan)"]
        direction TB
        A3_IN["INPUT:<br>• File Log Hasil Simulasi dari A2<br>• Kode Program dari A2"] --> A3_PROC["PROSES:<br>• Multi-run Replikasi<br>• Pembuatan Grafik (Boxplot/Line)<br>• Analisis Trade-off KPI"]
        A3_PROC --> A3_OUT["OUTPUT:<br>• Visualisasi & Tabel Metrik<br>• Draf BAB 4, 5, 6<br>• Laporan Utuh & Slide Presentasi"]
    end

    A1_OUT ==>|"Diserahkan ke A2"| A2_IN
    A2_OUT ==>|"Diserahkan ke A3"| A3_IN
```

---

## 3. Matriks Rinci: Input, Proses, Output, dan Keterkaitan Tiap Anggota

### A. Anggota 1 – Pemodelan Sistem (Arsitek Konseptual)

* **Peran Inti:** Merancang cetak biru (*blueprint*) matematis dan konseptual sistem antrean.
* **Input yang Diterima:**
  1. File dataset sekunder [Call-Center-Dataset Kaggle (PhoneNow)](https://www.kaggle.com/datasets/akash1vishwakarma/call-center-dataset).
  2. Pedoman proyek dari dosen (kebutuhan minimal 3 skenario, minimal 2 indikator kinerja).
  3. Literatur teori antrean ($M/M/c$ atau $M/G/c$).
* **Proses / Pengolahan yang Dilakukan:**
  * Menghitung nilai empiris: laju kedatangan rata-rata ($\lambda = 0.45$ panggilan/menit) dan waktu penanganan rata-rata ($\mu = 8.5$ menit).
  * Melakukan *fitting* distribusi (misal: waktu antar-kedatangan $\rightarrow$ Eksponensial, durasi bicara $\rightarrow$ Lognormal).
  * Mengelompokkan kolom `Topic` menjadi derajat prioritas (Topik kritis: *Payment & Tech Support* vs Topik umum: *Contract, Admin, Streaming*).
  * Menyusun batasan asumsi (jam operasional 8 jam, server tidak mengalami *breakdown*, sistem tanpa *preemption*).
  * Merancang *flowchart* alur antrean dari panggilan masuk sampai selesai dilayani.
* **Output yang Dihasilkan (Diserahkan ke Anggota 2):**
  1. **Dokumen Lembar Spesifikasi Parameter:** Berisi nilai numerik $\lambda$, fungsi distribusi $\mu$ beserta parameternya, kapasitas agen mula-mula ($c = 8$), dan aturan prioritas antrean.
  2. **Diagram Alir Sistem (*Flowchart*):** Menjelaskan logika percabangan untuk Skenario 1 (FCFS), Skenario 2 (Priority Queue), dan Skenario 3 (Multi-Server).
  3. **Laporan Bab 1 (Pendahuluan) & Bab 2 (Model dan Metodologi):** Menjelaskan latar belakang, rumusan masalah, variabel, dan landasan teori.
* **Kaitan Langsung dengan Anggota Lain:**
  * **Kaitan ke Anggota 2:** Anggota 2 **tidak dapat mulai menulis kode simulasi** sebelum Anggota 1 mendefinisikan rumus distribusi, nilai parameter waktu, dan logika penentuan prioritas antrean. Jika Anggota 1 salah menentukan parameter, seluruh kode simulasi akan menghasilkan antrean yang macet total (*overflow*) atau kosong melompong (*under-utilized*).

---

### B. Anggota 2 – Implementasi Komputasional (Pembangun Sistem)

* **Peran Inti:** Menerjemahkan cetak biru konseptual dari Anggota 1 menjadi kode program simulasi Python yang dapat dieksekusi (*executable code*).
* **Input yang Diterima (dari Anggota 1):**
  1. Spesifikasi matematis laju kedatangan $\lambda$ dan waktu pelayanan $\mu$.
  2. Aturan pengkategorian prioritas tiket.
  3. Desain alur 3 skenario yang ditentukan di Bab 2.
* **Proses / Pengolahan yang Dilakukan:**
  * Menulis skrip simulasi menggunakan library `simpy` dan `numpy`.
  * Membangun modul pembangkit kejadian acak (*random event generator*) dengan pengaturan *random seed* agar deterministik dan dapat direplikasi.
  * Mengimplementasikan 3 skenario:
    * **Skenario 1 (Baseline FCFS):** Menggunakan `simpy.Resource(capacity=8)`.
    * **Skenario 2 (Priority Queue):** Menggunakan `simpy.PriorityResource(capacity=8)` di mana tiket *Payment/Tech* mendapat nilai `priority=0` dan tiket umum `priority=1`.
    * **Skenario 3 (Multi-Server Scaling):** Menguji penambahan agen ($c = 10$) atau pemisahan pool khusus agen prioritas.
  * Merekam setiap detik kejadian simulasi ke dalam struktur data tabel event log (*customer ID, arrival time, wait time, service duration, server ID*).
  * Melakukan verifikasi logika (*debugging & sanity check*): memastikan tidak ada pelanggan yang dilayani sebelum tiba, atau waktu tunggu bernilai negatif.
* **Output yang Dihasilkan (Diserahkan ke Anggota 3):**
  1. **Skrip Program Simulasi (`simulasi_cs.py`):** Kode bersih, modular, terdokumentasi, dan siap didemonstrasikan langsung di hadapan dosen.
  2. **Dataset Hasil Eksekusi Simulasi (`simulation_results.csv`):** Berisi rekaman riwayat ratusan hingga ribuan panggilan dari hasil eksekusi 3 skenario.
  3. **Laporan Bab 3 (Implementasi dan Verifikasi):** Menjelaskan arsitektur kode, struktur fungsi SimPy, dan bukti verifikasi bahwa program bebas dari eror logika.
* **Kaitan Langsung dengan Anggota Lain:**
  * **Kaitan ke Anggota 1:** Mengonfirmasi apakah model konseptual dapat diimplementasikan dalam kode komputasional atau perlu ada penyesuaian asumsi teknis.
  * **Kaitan ke Anggota 2:** Anggota 3 **tidak dapat melakukan analisis statistik dan membuat grafik** sebelum Anggota 2 menyelesaikan program dan menyerahkan data log hasil simulasi (*output log*).

---

### C. Anggota 3 – Analisis Data, Visualisasi & Pelaporan (Evaluator & Dokumentator)

* **Peran Inti:** Mengekstraksi makna dari hasil simulasi, memvalidasi kinerja sistem, menyusun visualisasi ilmiah, dan menyatukan seluruh laporan.
* **Input yang Diterima (dari Anggota 2):**
  1. File data log hasil simulasi 3 skenario (`simulation_results.csv`).
  2. Skrip program Python dari Anggota 2 untuk menjalankan *batch replication* (pengulangan 30–50 run).
  3. Draf Bab 1 & Bab 2 dari Anggota 1, serta Bab 3 dari Anggota 2.
* **Proses / Pengolahan yang Dilakukan:**
  * Menjalankan pengulangan simulasi (*Monte Carlo multi-run replication*) untuk menghitung interval kepercayaan (*confidence interval*) 95%.
  * Mengalkulasi metrik kunci:
    * Rata-rata waktu tunggu (*Average Waiting Time*) total vs per prioritas.
    * Tingkat utilisasi agen (*Agent Utilization %*).
    * Tingkat kepatuhan SLA (*% panggilan terjawab dalam < 60 detik*).
    * Tingkat pembatalan (*Abandonment Rate %*).
  * Merancang visualisasi grafis menggunakan `matplotlib` / `seaborn`:
    * *Grafik 1 (Boxplot):* Distribusi waktu tunggu Skenario 1 vs Skenario 2 vs Skenario 3.
    * *Grafik 2 (Line Chart):* Dinamika panjang antrean sepanjang waktu kerja (jam 08:00 s.d. 17:00).
  * Melakukan analisis *trade-off*: membandingkan efektivitas kebijakan prioritas (tanpa biaya) versus penambahan staf agen (butuh biaya operasional).
  * Merumuskan rekomendasi manajerial berbasis bukti (*data-driven recommendation*).
* **Output yang Dihasilkan (Hasil Akhir Tim):**
  1. **Visualisasi Ilmiah:** Minimal 2 grafik beresolusi tinggi beserta tabel ringkasan perbandingan metrik kinerja.
  2. **Laporan Bab 4 (Eksperimen & Hasil), Bab 5 (Pembahasan), dan Bab 6 (Kesimpulan & Saran).**
  3. **Dokumen Laporan Lengkap (Final Report):** Kompilasi utuh Bab 1 s.d. Bab 6, Cover, Abstrak, Daftar Pustaka, dan Lampiran Kode.
  4. **Bahan Tayang Presentasi (Slide PPT/PDF):** 10–12 slide untuk presentasi kelompok berdurasi 10–12 menit.
* **Kaitan Langsung dengan Anggota Lain:**
  * **Kaitan ke Anggota 1 & 2:** Anggota 3 memastikan bahwa hasil analisis di Bab 4 & 5 menjawab secara langsung pertanyaan penelitian yang dirumuskan oleh Anggota 1 di Bab 1, serta mencerminkan perilaku skrip yang dibuat oleh Anggota 2 di Bab 3.

---

## 4. Rangkuman Matriks Input-Output Antar-Anggota

| Alur Serah Terima (*Handover*)                         | Dokumen / Artefak yang Diserahkan                                                                      | Tujuan & Dampak terhadap Tugas Penerima                                                                        |
| :------------------------------------------------------- | :----------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------------------------------- |
| **Anggota 1 $\longrightarrow$ Anggota 2**        | • Tabel Nilai Parameter ($\lambda, \mu, c$)• Aturan Bobot Prioritas Topik• Flowchart Alur Antrean | Menjadi dasar penulisan logika skrip program di `simpy`. Tanpa ini, kode tidak memiliki parameter realistis. |
| **Anggota 2 $\longrightarrow$ Anggota 3**        | • Skrip Program `simulasi_cs.py`• File Data Log `simulation_results.csv`• Draf Bab 3            | Menjadi data mentah untuk diolah menjadi grafik, tabel metrik, dan analisis *trade-off*.                     |
| **Anggota 3 $\longrightarrow$ Tim (A1, A2, A3)** | • Grafik Visualisasi Final• Laporan Terpadu (Bab 1–6)• Slide Presentasi                            | Menjadi bahan tayang dan laporan akhir yang dipresentasikan bersama di hadapan dosen penguji.                  |

---

## 5. Timeline Kerja 2 Minggu

```mermaid
flowchart TD
    subgraph MINGGU_1["MINGGU 1: Pemodelan & Implementasi"]
        D1["Hari 1 - 3: Pemodelan Konseptual & Data (Anggota 1 memimpin)"]
        D2["Hari 4 - 7: Coding Simulasi SimPy 3 Skenario (Anggota 2 memimpin)"]
        D1 --> D2
    end

    subgraph MINGGU_2["MINGGU 2: Eksperimen, Laporan & Presentasi"]
        D3["Hari 8 - 10: Replikasi Eksperimen & Visualisasi (Anggota 3 memimpin)"]
        D4["Hari 11 - 12: Integrasi Laporan Lengkap BAB 1 - 6 (Seluruh Anggota)"]
        D5["Hari 13 - 14: Finalisasi Slide & Gladi Bersih Demo (Seluruh Anggota)"]
        D2 --> D3
        D3 --> D4
        D4 --> D5
    end
```

---

## 6. Rubrik Penilaian Dosen & Kunci Nilai Maksimal

| Komponen Penilaian                     |     Bobot     | Penanggung Jawab Bab | Kunci Meraih Nilai Maksimal                                                                                 |
| :------------------------------------- | :-----------: | :-------------------: | :---------------------------------------------------------------------------------------------------------- |
| **Perumusan Masalah & Tujuan**   | **10%** |   Anggota 1 (BAB 1)   | Masalah antrean jelas dan dapat dijawab secara kuantitatif melalui simulasi kejadian diskrit.               |
| **Model Konseptual & Asumsi**    | **15%** |   Anggota 1 (BAB 2)   | Asumsi dinyatakan eksplisit; hubungan antar-variabel, parameter distribusi probabilitas terdefinisi akurat. |
| **Implementasi Model / Program** | **20%** |   Anggota 2 (BAB 3)   | Program berjalan lancar, modular, menggunakan SimPy secara benar, dan dapat didemonstrasikan langsung.      |
| **Eksperimen & Skenario**        | **15%** | Anggota 2 & 3 (BAB 4) | Minimal 3 skenario yang relevan dan dilakukan pengulangan (*replication*) acak dengan random seed jelas.  |
| **Analisis & Visualisasi**       | **20%** | Anggota 3 (BAB 4 & 5) | Minimal 2 bentuk visualisasi grafik yang informatif dan analisis *trade-off* mendalam.                    |
| **Rekomendasi & Kesimpulan**     | **10%** | Anggota 3 (BAB 5 & 6) | Rekomendasi didukung bukti angka simulasi, dan keterbatasan model diakui secara ilmiah.                     |
| **Laporan & Presentasi**         | **10%** |    Seluruh Anggota    | Format dokumen rapi sesuai panduan, presentasi kompak 10–12 menit, dan semua anggota menguasai materi.     |
