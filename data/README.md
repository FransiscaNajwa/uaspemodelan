# Dataset Call Center PhoneNow

Dataset mentah ini diunduh dari Kaggle:

- Sumber: [Call-Center-Dataset oleh Akash Vishwakarma](https://www.kaggle.com/datasets/akash1vishwakarma/call-center-dataset)
- Arsip unduhan: `call-center-dataset.zip`
- File data: `call-center-dataset/01 Call-Center-Dataset.xlsx`
- Sheet: `Sheet1`
- Jumlah data: 5.000 panggilan
- Kolom: `Call Id`, `Agent`, `Date`, `Time`, `Topic`, `Answered (Y/N)`, `Resolved`, `Speed of answer in seconds`, `AvgTalkDuration`, `Satisfaction rating`

File Excel adalah dataset asli yang diekstrak dari arsip Kaggle. Dataset ini menjadi sumber untuk analisis dan kalibrasi parameter. Parameter eksperimen dan asumsi model tetap perlu dijelaskan terpisah dari nilai mentah dataset.

## Catatan parameter simulasi

`simulasi_cs.py` menghitung laju kedatangan dari 5.000 panggilan selama 90 hari × 9 jam/hari (sekitar 6,17 panggilan/jam), dan mengambil proporsi topik dari kolom `Topic`. Distribusi layanan mengikuti parameter pada sheet `Parameter`, yaitu Uniform(30, 420) detik. Workbook juga memuat hasil fitting Uniform(30, 390) pada sheet `Fitting`; implementasi mengikuti parameter operasional di sheet `Parameter` sebagai acuan Anggota 1.

Kelas P1 untuk `Payment related` dan `Technical Support` adalah aturan prioritas yang diusulkan untuk eksperimen, bukan label prioritas yang tersedia pada dataset mentah. Abandonment tidak dimodelkan, mengikuti catatan sheet `README` pada workbook parameter.
