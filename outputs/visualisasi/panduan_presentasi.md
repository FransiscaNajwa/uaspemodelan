# Panduan Menjelaskan Grafik Hasil Simulasi

## Cara membaca sumbu dan tanda

- Panel 1, 3, dan 8 agen membandingkan kapasitas server. S1/S2 memakai 1 agen, S3/S4 memakai 3 agen, dan S5 memakai 8 agen dengan FCFS maupun Priority.
- S1, S3, dan S5-FCFS memakai FCFS; S2, S4, dan varian S5-Priority memakai Priority.
- Faktor beban k=1 adalah laju kedatangan dasar; k=1,5 dan k=2 berarti laju kedatangan dikalikan 1,5 dan 2.
- Setiap titik merangkum 100 replikasi. Batang galat menunjukkan interval kepercayaan 95% untuk rata-rata.
- P1 adalah Payment related dan Technical Support; P2 adalah topik lain. P1/P2 merupakan aturan eksperimen, bukan label asli dataset.

## Narasi singkat per grafik

### 1. Waktu tunggu
Pada S1 (FCFS, 1 agen), waktu tunggu naik dari 86,5 detik saat k=1 menjadi 452,2 detik saat k=2. Pada S3 (FCFS, 3 agen), waktu tunggu di k=2 sekitar 3,4 detik; pada S5 (8 agen), hasilnya 0,0 detik. Artinya, kapasitas yang lebih besar menahan antrean pada beban yang diuji.
Pada panel 1 agen, garis putus-putus 60 detik adalah ambang SLA. Priority tidak banyak mengubah rata-rata tunggu total; manfaatnya terlihat dengan membandingkan waktu tunggu P1 dan P2 pada grafik prioritas.
Kedua varian S5 (FCFS dan Priority) ditampilkan walaupun garis waktu tunggunya berada tepat di nol. Ini hasil simulasi: pada semua faktor yang diuji, antrean tidak terbentuk untuk 8 agen.

### 2. Kepatuhan SLA
Pada k=2, S1 hanya mencapai 29,5% kepatuhan. S3 mencapai 97,8%, sedangkan S5 FCFS dan Priority masing-masing mencapai 100,0% dan 100,0%. Semakin tinggi nilainya, semakin banyak panggilan yang menunggu tidak lebih dari 60 detik.

### 3. Utilisasi agen
Pada k=2, utilisasi S1 sekitar 76,4%, S3 sekitar 25,8%, dan S5 FCFS/Priority sekitar 9,7%/9,7%. Penambahan server menurunkan porsi kapasitas yang terpakai. Ini menunjukkan kapasitas cadangan, bukan otomatis bahwa server tambahan lebih efisien dari sisi biaya.

### 4. Waktu tunggu P1 dan P2
Grafik ini memuat P1/P2 untuk semua konfigurasi. Pada S2 (Priority, 1 agen) saat k=1, P1 menunggu 60,4 detik dan P2 107,3 detik. Pada k=2, P1 156,1 detik dan P2 673,0 detik. Kedua varian S5 (8 agen) juga ditampilkan. Trade-off prioritas terlihat dari P1 menunggu lebih singkat sementara P2 dapat menunggu lebih lama.

### 5. Dinamika antrean
Grafik ini hanya menampilkan faktor dasar k=1 supaya tidak terlalu padat. Sumbu X adalah jam shift dan sumbu Y adalah rata-rata panjang antrean pada cuplikan tiap lima menit, dirata-ratakan dari replikasi.

## Batas interpretasi

Abandonment tidak dimodelkan sesuai asumsi model dalam konfigurasi kode. Panggilan yang masih berada di sistem pada akhir shift tetap diselesaikan setelah periode kedatangan berakhir. Hasil hanya mewakili parameter serta kebijakan yang ditetapkan dalam konfigurasi kode.
