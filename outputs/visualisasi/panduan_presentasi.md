# Panduan Menjelaskan Grafik Hasil Simulasi

## Cara membaca sumbu dan tanda

- Panel 1, 3, dan 8 agen membandingkan kapasitas server. S1/S2 memakai 1 agen, S3/S4 memakai 3 agen, S5 FCFS menjadi acuan 8 agen, dan S6 Priority adalah alternatif kebijakan pada kapasitas yang sama.
- S1, S3, dan S5 memakai FCFS; S2, S4, dan S6 memakai Priority.
- Faktor beban k=1 adalah laju kedatangan dasar; k=1,5 dan k=2 berarti laju kedatangan dikalikan 1,5 dan 2.
- Setiap titik merangkum 100 replikasi. Batang galat menunjukkan interval kepercayaan 95% untuk rata-rata.
- P1 adalah Payment related dan Technical Support; P2 adalah topik lain. P1/P2 merupakan aturan eksperimen, bukan label asli dataset.

## Narasi singkat per grafik

### 1. Waktu tunggu
Pada S1 (FCFS, 1 agen), waktu tunggu naik dari 86,5 detik saat k=1 menjadi 452,2 detik saat k=2. Pada S3 (FCFS, 3 agen), waktu tunggu di k=2 sekitar 3,4 detik; pada S5 FCFS dan S6 Priority (8 agen), hasilnya masing-masing 0,0 dan 0,0 detik.
Pada panel 1 agen, garis putus-putus 60 detik adalah ambang SLA. Priority tidak banyak mengubah rata-rata tunggu total; manfaatnya terlihat dengan membandingkan waktu tunggu P1 dan P2 pada grafik prioritas.
S5 FCFS dan S6 Priority ditampilkan dengan label angka walaupun waktu tunggunya nol. Ini hasil simulasi: antrean tidak terbentuk pada kapasitas 8 agen untuk faktor beban yang diuji.

### 2. Kepatuhan SLA
Pada k=2, S1 mencapai 29,5% kepatuhan, S3 97,8%, S5 FCFS 100,0%, dan S6 Priority 100,0%. Semakin tinggi nilainya, semakin banyak panggilan yang menunggu tidak lebih dari 60 detik.

### 3. Utilisasi agen
Pada k=2, utilisasi S1 sekitar 76,4%, S3 25,8%, S5 FCFS 9,7%, dan S6 Priority 9,7%. Utilisasi rendah pada 8 agen menunjukkan kapasitas cadangan; biaya operasional tidak dihitung.

### 4. Waktu tunggu P1 dan P2
Grafik ini memuat P1/P2 untuk semua konfigurasi. Pada S2 (Priority, 1 agen) saat k=1, P1 menunggu 60,4 detik dan P2 107,3 detik. Pada k=2, P1 156,1 detik dan P2 673,0 detik. Pada S5 FCFS dan S6 Priority (8 agen), P1/P2 sama-sama tidak menunggu pada faktor beban yang diuji.

### 5. Dinamika antrean
Grafik ini hanya menampilkan faktor dasar k=1 supaya tidak terlalu padat. Sumbu X adalah jam shift dan sumbu Y adalah rata-rata panjang antrean pada cuplikan tiap lima menit, dirata-ratakan dari replikasi.

## Batas interpretasi

Abandonment tidak dimodelkan sesuai parameter Anggota 1. Panggilan yang masih berada di sistem pada akhir shift tetap diselesaikan setelah periode kedatangan berakhir. Hasil hanya mewakili parameter serta kebijakan yang tertulis di workbook.
