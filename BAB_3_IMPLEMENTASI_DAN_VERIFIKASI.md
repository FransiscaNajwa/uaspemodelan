# BAB 3 IMPLEMENTASI DAN VERIFIKASI

*(Disusun oleh: Sisca — Anggota 2: Implementasi Komputasional)*

---

## 3.1 Perangkat Lunak dan Lingkungan Komputasi

Model simulasi kejadian diskrit (*Discrete Event Simulation* / DES) untuk sistem antrean layanan *customer service* digital dibangun menggunakan bahasa pemrograman **Python** dengan dukungan pustaka komputasi ilmiah berikut:

| Komponen | Versi | Fungsi Utama dalam Implementasi |
| :--- | :---: | :--- |
| **Python** | `3.11.6` | Bahasa pemrograman utama untuk seluruh logika model. |
| **SimPy** | `4.1.2` | Mesin DES berbasis *generator/process* (`simpy.Environment`, `simpy.Resource`, `simpy.PriorityResource`). |
| **NumPy** | `2.4.6` | Pembangkitan bilangan acak terkontrol (`np.random.default_rng`) dan sampling distribusi probabilitas. |
| **Pandas** | `2.3.3` | Strukturisasi *event log*, pencatatan deret waktu antrean, kalkulasi metrik, serta ekspor ke format `.csv`. |

Seluruh program simulasi dikemas dalam satu skrip modular bernama `simulasi_cs.py`.

---

## 3.2 Struktur Program dan Model Komputasional (`simulasi_cs.py`)

Arsitektur program dirancang secara berorientasi objek dan modular agar parameter sistem mudah diperbarui tanpa mengubah logika inti simulasi. Struktur program terdiri dari empat komponen utama:

1. **Blok Konfigurasi Parameter (`SimConfig`)**
   Merupakan kelas konfigurasi terpusat (`@dataclass`) yang menyimpan seluruh parameter input pemodelan, meliputi durasi shift operasional (`480.0` menit / 8 jam), jumlah replikasi (`30` kali), *random seed* dasar (`42`), laju kedatangan ($\lambda$), parameter distribusi waktu pelayanan ($\mu, \sigma$), batas toleransi menunggu pelanggan (*reneging*), target SLA (`1.0` menit / 60 detik), kapasitas server ($c$), serta proporsi dan peringkat prioritas topik panggilan.

2. **Kelas Simulasi Inti (`CallCenterSimulation`)**
   Mengelola satu siklus eksekusi simulasi untuk kombinasi skenario dan replikasi tertentu:
   * `arrival_generator()`: Membangkitkan entitas panggilan secara berkesinambungan menggunakan waktu antar-kedatangan berdistribusi Eksponensial selama jam kerja masih berlangsung (`env.now < 480.0`).
   * `handle_call()`: Memodelkan siklus hidup setiap panggilan, mulai dari pencatatan panjang antrean saat tiba, pengajuan permintaan agen (`Resource` untuk FCFS atau `PriorityResource` untuk Priority Queue), mekanisme tunggu atau pembatalan akibat habisnya batas kesabaran (*reneging* melalui `yield req | env.timeout(patience)`), hingga proses pelayanan dan pencatatan *event log*.
   * `queue_monitor()`: Proses latar belakang (*background process*) yang merekam jumlah antrean dan jumlah agen yang sedang sibuk setiap interval `5.0` menit sepanjang jam kerja.
   * `run()`: Menjalankan `env.run(until=480.0)` serta menghitung ringkasan KPI untuk satu kali replikasi.

3. **Pengendali Eksperimen Multi-Skenario (`run_all_scenarios()`)**
   Mengeksekusi 30 replikasi independen untuk masing-masing dari 3 skenario kebijakan operasional:
   * **Skenario 1: Baseline (FCFS, 8 Agen)** — Menggunakan `simpy.Resource(capacity=8)` tanpa pembedaan prioritas topik.
   * **Skenario 2: Priority Queue (8 Agen)** — Menggunakan `simpy.PriorityResource(capacity=8)` di mana topik kritis (*Payment related* dan *Technical Support*) mendapat `Priority_Rank = 0` (didahulukan), sedangkan topik umum (*Contract related*, *Streaming*, *Admin Support*) mendapat `Priority_Rank = 1`.
   * **Skenario 3: Multi-Server Scaling (Priority, 10 Agen)** — Menerapkan disiplin *Priority Queue* dengan penambahan kapasitas menjadi `10` agen untuk mengevaluasi perbaikan kinerja dan *trade-off* biaya staf.

4. **Modul Verifikasi Otomatis (`verify_simulation()`)**
   Menjalankan serangkaian pengujian asersi (`assert`) otomatis setiap kali simulasi selesai dijalankan untuk menjamin tidak adanya kesalahan logika.

---

## 3.3 Sumber Data, Pengaturan *Random Seed*, dan *Event Log*

### 3.3.1 Konfigurasi Parameter Input Sementara
Sambil menunggu kalibrasi parameter final dari tahap pemodelan (Anggota 1) berbasis dataset *PhoneNow Call Center* ([Kaggle: akash1vishwakarma/call-center-dataset](https://www.kaggle.com/datasets/akash1vishwakarma/call-center-dataset)), sistem diuji menggunakan parameter konfigurasi awal pada kelas `SimConfig` sebagai berikut:
* **Laju Kedatangan ($\lambda$):** `0.85` panggilan/menit (rata-rata jeda kedatangan Eksponensial $\approx 1.18$ menit).
* **Durasi Pelayanan:** Distribusi Lognormal terpotong dengan parameter `mean = 2.075` dan `sigma = 0.36` (rentang `1.0` s.d. `35.0` menit, rata-rata $\approx 8.5$ menit).
* **Batas Kesabaran (*Patience Limit*):** Distribusi Normal terpotong dengan rata-rata `5.5` menit dan standar deviasi `1.8` menit (rentang `1.5` s.d. `15.0` menit).
* **Target SLA:** Panggilan dijawab dalam waktu $\le 60$ detik (`1.0` menit).

> **Catatan Pembaruan:** Seluruh parameter di atas terisolasi di kelas `SimConfig` pada `simulasi_cs.py`, sehingga penyesuaian nilai akhir dari Anggota 1 dapat langsung diterapkan pada blok konfigurasi tersebut.

### 3.3.2 Pengaturan *Random Seed* (*Common Random Numbers*)
Untuk memastikan eksperimen dapat direplikasi (*reproducible*) dan perbandingan antar-skenario bebas dari bias variasi sampel acak, program menggunakan generator terisolasi `np.random.default_rng(seed)` dengan pola `seed = BASE_SEED + replication_id` (`BASE_SEED = 42`, sehingga replikasi ke-1 hingga ke-30 menggunakan seed `43` sampai `72`). Teknik *Common Random Numbers* (CRN) ini menjamin ketiga skenario menghadapi pola kedatangan yang setara pada setiap indeks replikasi yang sama.

### 3.3.3 Output *Event Log* Simulasi
Eksekusi `simulasi_cs.py` menghasilkan tiga file dataset terstruktur untuk keperluan analisis pada BAB 4:
1. **`simulation_results.csv` (36.199 baris):** Berisi catatan detail seluruh kejadian panggilan dengan kolom `Scenario`, `Replication`, `Random_Seed`, `Num_Agents`, `Call_ID`, `Topic`, `Priority_Rank`, `Priority_Label`, `Arrival_Time_Min`, `Service_Start_Min`, `Departure_Time_Min`, `Wait_Time_Min`, `Wait_Time_Sec`, `Service_Duration_Min`, `Patience_Limit_Min`, `Queue_Length_On_Arrival`, `Status` (`Answered`/`Abandoned`), dan `SLA_Met`.
2. **`simulation_queue_monitor.csv` (8.640 baris):** Berisi rekaman deret waktu (*time-series*) kondisi panjang antrean dan utilisasi agen tiap 5 menit.
3. **`simulation_summary.csv` (90 baris):** Berisi ringkasan metrik KPI dari 30 replikasi pada masing-masing 3 skenario.

---

## 3.4 Verifikasi Model Komputasional

Verifikasi dilakukan untuk membuktikan bahwa kode program bekerja sesuai logika model konseptual yang dirancang. Seluruh pengujian dijalankan secara otomatis oleh fungsi `verify_simulation()` dan memberikan hasil sebagai berikut:

| No | Jenis Uji Verifikasi | Kriteria Keberhasilan | Hasil Pengujian | Status |
|:---:|:---|:---|:---|:---:|
| 1 | **Uji *Reproducibility*** | Dua eksekusi independen dengan `seed = 999` harus menghasilkan *event log* dan ringkasan yang identik. | Event log & ringkasan 100% identik (`ev_a.equals(ev_b) == True`). | **PASS** |
| 2 | **Uji Integritas Waktu & Konservasi Entitas** | Tidak ada `Wait_Time_Min < 0`, durasi pelayanan > 0, `Departure = Arrival + Wait + Service`, dan `Total_Arrivals = Answered + Abandoned + In_System_At_Close`. | Seluruh 36.199 baris event log valid & jumlah entitas seimbang pada seluruh 90 replikasi. | **PASS** |
| 3 | **Uji Logika *Priority Queue*** | Pada Skenario 2, rata-rata waktu tunggu panggilan *High Priority* harus lebih rendah daripada *Normal Priority*. | Rata-rata tunggu *High* (`37.60` detik) < *Normal* (`61.08` detik). | **PASS** |
| 4 | **Uji Sensitivitas Kapasitas (*Sanity Check*)** | Penambahan jumlah agen dari 8 (Skenario 2) menjadi 10 (Skenario 3) harus menurunkan rata-rata waktu tunggu keseluruhan. | Rata-rata tunggu 10 Agen (`18.86` detik) < 8 Agen (`63.25` detik). | **PASS** |

Berdasarkan hasil keempat pengujian di atas, model komputasional `simulasi_cs.py` dinyatakan **terverifikasi** secara logis dan siap digunakan untuk tahap eksperimen dan analisis pada BAB 4.
