# Panduan Menjelaskan Grafik Hasil Simulasi

## Cara membaca sumbu dan tanda

- Panel 1, 3, dan 8 agen membandingkan kapasitas server. S1/S2 memakai 1 agen, S3/S4 memakai 3 agen, dan S5 adalah kondisi real case dengan 8 agen.
- S1 dan S3 memakai FCFS; S2 dan S4 memakai Priority. S5 memakai FCFS.
- Faktor beban k=1 adalah laju kedatangan dasar; k=1,5 dan k=2 berarti laju kedatangan dikalikan 1,5 dan 2.
- Setiap titik merangkum 100 replikasi. Batang galat menunjukkan interval kepercayaan 95% untuk rata-rata.
- P1 adalah Payment related dan Technical Support; P2 adalah topik lain. P1/P2 merupakan aturan eksperimen, bukan label asli dataset.

## Narasi singkat per grafik

### 1. Waktu tunggu
Pada S1 (FCFS, 1 agen), waktu tunggu naik dari 89,1 detik saat k=1 menjadi 566,9 detik saat k=2. Pada S3 (FCFS, 3 agen), waktu tunggu di k=2 sekitar 3,8 detik; pada S5 (8 agen), hasilnya 0,0 detik. Artinya, kapasitas yang lebih besar menahan antrean pada beban yang diuji.
Pada panel 1 agen, garis putus-putus 60 detik adalah ambang SLA. Priority tidak banyak mengubah rata-rata tunggu total; manfaatnya terlihat dengan membandingkan waktu tunggu P1 dan P2 pada grafik prioritas.
S5 ditampilkan dengan label angka walaupun garis waktu tunggunya berada tepat di nol. Ini hasil simulasi: pada semua faktor yang diuji, antrean tidak terbentuk untuk 8 agen.

### 2. Kepatuhan SLA
Pada k=2, S1 hanya mencapai 30,1% kepatuhan. S3 mencapai 97,6%, sedangkan S5 mencapai 100,0%. Semakin tinggi nilainya, semakin banyak panggilan yang menunggu tidak lebih dari 60 detik.

### 3. Utilisasi agen
Pada k=2, utilisasi S1 sekitar 75,3%, S3 sekitar 25,8%, dan S5 sekitar 9,7%. Penambahan server menurunkan porsi kapasitas yang terpakai. Ini menunjukkan kapasitas cadangan, bukan otomatis bahwa server tambahan lebih efisien dari sisi biaya.

### 4. Waktu tunggu P1 dan P2
Grafik ini memuat P1/P2 untuk semua ID. Pada S2 (Priority, 1 agen) saat k=1, P1 menunggu 62,5 detik dan P2 110,3 detik. Pada k=2, P1 157,9 detik dan P2 866,7 detik. S5 (8 agen, FCFS) juga ditampilkan: P1 dan P2 sama-sama 0 detik pada semua k. Trade-off prioritas terlihat dari P1 menunggu lebih singkat sementara P2 dapat menunggu lebih lama.

### 5. Dinamika antrean
Grafik ini hanya menampilkan faktor dasar k=1 supaya tidak terlalu padat. Sumbu X adalah jam shift dan sumbu Y adalah rata-rata panjang antrean pada cuplikan tiap lima menit, dirata-ratakan dari replikasi.

## Batas interpretasi

Abandonment tidak dimodelkan sesuai parameter Anggota 1. Panggilan yang masih berada di sistem pada akhir shift tetap diselesaikan setelah periode kedatangan berakhir. Hasil hanya mewakili parameter serta kebijakan yang tertulis di workbook.
