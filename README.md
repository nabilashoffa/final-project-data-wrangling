# Spotify Genre Dataset — Data Wrangling & Exploratory Analysis

Final Project mata kuliah **Teknik Sampling dan Data Wrangling**.

Proyek ini mendokumentasikan proses data wrangling end-to-end pada dataset *Spotify Genre*: pemahaman data, audit kualitas, cleaning dan transformasi, validasi otomatis, hingga analisis eksploratif untuk menjawab tiga pertanyaan analitis.

- **Kaggle Notebook:** https://www.kaggle.com/datasets/mamameong/spotify-song/
- **GitHub Repository:** https://github.com/nabilashoffa/final-project-data-wrangling

---

## Daftar Isi

1. [Tujuan Proyek](#1-tujuan-proyek)
2. [Deskripsi Dataset](#2-deskripsi-dataset)
3. [Metodologi](#3-metodologi)
4. [Temuan Utama](#4-temuan-utama)
5. [Reproducibility](#5-reproducibility)
6. [Kontribusi Anggota](#6-kontribusi-anggota)
7. [Publikasi Kaggle](#7-publikasi-kaggle)

---

## 1. Tujuan Proyek

Data mentah Spotify Genre memuat metadata kosong, nilai tidak valid, outlier, dan pengulangan record sehingga belum siap dianalisis. Tujuan proyek ini:

1. **Memahami dataset** — unit observasi, identifier, composite key, klasifikasi variabel, dan data dictionary (Task A).
2. **Menilai kualitas data** — missing values, duplikat, nilai tidak valid, kategori tidak konsisten, tipe data, dan outlier, didokumentasikan dalam `quality_issue_log.csv` dan 7 indikator kualitas (Task B).
3. **Membersihkan dan mentransformasi data** — dengan prinsip mempertahankan informasi dan menandai masalah menggunakan flag, bukan menghapus baris (Task C).
4. **Memvalidasi hasil dan memastikan reproducibility** — 7 pengecekan otomatis dan perbandingan kualitas *before–after* (Task D).
5. **Menganalisis data** untuk menjawab tiga pertanyaan analitis, beserta uji sensitivitas, keterbatasan, dan potensi bias preprocessing (Task E).
6. **Mempublikasikan** hasil melalui Kaggle Notebook dan repositori GitHub (Task F).

### Pertanyaan Analitis

| No | Pertanyaan | Variabel |
|----|-----------|----------|
| 1 | Bagaimana perbedaan rata-rata popularitas lagu pada setiap genre? | `playlist_genre`, `track_popularity` |
| 2 | Genre apa yang memiliki rata-rata popularitas tertinggi pada setiap tahun rilis album? | `playlist_genre`, `track_album_release_date` (`release_year`), `track_popularity` |
| 3 | Bagaimana hubungan loudness, valence, dan tempo dengan popularitas lagu? | `loudness`, `valence`, `tempo_for_analysis`, `track_popularity` |

---

## 2. Deskripsi Dataset

| Item | Keterangan |
|------|-----------|
| Dataset | Spotify Genre Data (`spotify_songs.csv`) |
| Ukuran raw | 32.833 baris × 23 variabel (1 file CSV) |
| Ukuran processed | 32.833 baris × 56 kolom (`spotify_processed.csv`) |
| Raw (commit tetap) | https://raw.githubusercontent.com/neni1705/FinalProject_DataWrangling-DS-ITS/488de37a5a559275194d62baa48812ce69d2307c/Dataset/Spotify%20Genre%20dataset/spotify_songs.csv |
| Processed | https://raw.githubusercontent.com/nabilashoffa/final-project-data-wrangling/main/data/processed/spotify_processed.csv |

### Unit observasi, identifier, dan relasi

- **Unit observasi:** satu record lagu yang tercatat pada satu playlist (*track–playlist entry*).
- **Identifier:** `track_id` (28.356 unik), `track_album_id` (22.545 unik), `playlist_id` (471 unik).
- **Composite key:** `track_id` + `playlist_id` + `playlist_subgenre` — 0 duplikat.
- **Relasi:** satu lagu dapat muncul pada beberapa playlist (2.818 track muncul di lebih dari satu playlist; 4.477 kemunculan tambahan `track_id`), satu playlist berisi banyak lagu, dan beberapa lagu berasal dari album yang sama. Karena itu `track_id` yang berulang tidak otomatis dianggap duplikat.

### Klasifikasi variabel

| Klasifikasi | Variabel |
|-------------|----------|
| Identifier | `track_id`, `track_album_id`, `playlist_id` |
| Teks / nominal | `track_name`, `track_artist`, `track_album_name`, `playlist_name` |
| Kategorikal | `playlist_genre` (6: edm, latin, pop, r&b, rap, rock), `playlist_subgenre` (24), `key` (0–11), `mode` (0/1) |
| Numerik diskrit | `track_popularity` (0–100) |
| Numerik kontinu | `danceability`, `energy`, `loudness`, `speechiness`, `acousticness`, `instrumentalness`, `liveness`, `valence`, `tempo` |
| Numerik (ms) | `duration_ms` |
| Tanggal (disimpan sebagai teks) | `track_album_release_date` |

Data dictionary lengkap (tipe data, deskripsi, expected values) dihasilkan oleh notebook Task A ke `reports/data_dictionary.csv`.

---

## 3. Metodologi

```
Raw data (32.833 × 23)
   → Task A: Data Understanding
   → Task B: Data Quality Assessment
   → Task C: Cleaning & Transformation → spotify_processed.csv (32.833 × 56)
   → Task D: Validation & Reproducibility
   → Task E: EDA & Interpretation
   → Task F: Publication (Kaggle + GitHub)
```

### Task A — Data Gathering and Understanding
Memuat data dari URL sumber, menentukan unit observasi, identifier, dan composite key, mengklasifikasikan variabel, membuat data dictionary, merumuskan tiga pertanyaan analitis, dan membuat workflow diagram (`figures/workflow_diagram.png`).

### Task B — Data Quality Assessment

| Aspek | Hasil |
|-------|-------|
| Missing values | 15 sel kosong dari 755.159 sel (0,0020%), terkonsentrasi pada 5 baris (0,0152%) di `track_name`, `track_artist`, `track_album_name`. Kelima baris melibatkan 4 `track_id` dan 2 album, seluruhnya `popularity = 0`, dan tidak dapat dipulihkan dari baris lain |
| Duplikat | 0 duplikat eksak; 582 baris ekstra pada 532 kelompok `track_id`+`playlist_id` (259 kelompok beda genre, 532 beda subgenre); 4.477 kemunculan ekstra `track_id`; potential duplicate: 1.703 kelompok (nama+artis), 945 kelompok (nama+artis+durasi), 672 kelompok (12 fitur audio identik) |
| Nilai tidak valid | 1 baris pasti salah (`tempo = 0`, durasi 4 detik, danceability = 0); perlu ditinjau: loudness > 0 dB (6), loudness < −40 dB (1), tempo < 40 atau > 220 BPM (5), durasi < 30 detik (2) |
| Kategori tidak konsisten | 8 playlist dengan atribut tidak konsisten (5 dengan >1 genre, 8 dengan >1 subgenre); 7 nama artis dengan variasi huruf besar/kecil (48 baris); 1.257 baris `playlist_name` dengan spasi ganda; format ID semuanya valid |
| Tipe data | `track_album_release_date` (teks, 3 format: 30.947 `YYYY-MM-DD`, 1.855 `YYYY`, 31 `YYYY-MM`), `key` dan `mode` (seharusnya kategorikal). 3.107 dari 30.947 tanggal lengkap (10,04%) jatuh pada 1 Januari, padahal ekspektasi merata sekitar 0,27% |
| Outlier (IQR) | danceability 291, energy 277, loudness 1.021, speechiness 3.176, acousticness 2.205, instrumentalness 7.030, liveness 1.843, tempo 570, duration_ms 1.387; track_popularity dan valence 0. Total 13.607 baris menjadi outlier pada ≥1 fitur |

**Tujuh indikator kualitas awal:**

| Indikator | Skor sebelum |
|-----------|--------------|
| 1. Kelengkapan sel | 99,9980% |
| 2. Kelengkapan baris | 99,9848% |
| 3. Keunikan baris eksak | 100,0000% |
| 4. Keunikan pasangan track–playlist | 98,2274% |
| 5. Validitas aturan domain | 99,9970% |
| 6. Konsistensi format tanggal (`YYYY-MM-DD`) | 94,2558% |
| 7. Konsistensi atribut playlist | 98,3015% |

### Task C — Cleaning & Transformation

**C1 — Missing data:** membandingkan *Listwise Deletion* (32.828 baris, mean popularity 42,4836) dengan *Placeholder Imputation* `"Unknown"` (32.833 baris, mean popularity 42,4771). **Dipilih placeholder** + flag `is_metadata_missing`, karena mempertahankan seluruh observasi dan tidak mengarang metadata.

**C2 — Cleaning and standardization (keputusan: semua 32.833 baris dipertahankan):**

| Masalah | Perlakuan |
|---------|-----------|
| Duplikat | Opsi A (keep all) dipakai; opsi B (deduplikasi pasangan) hanya dihitung sebagai pembanding (32.251 baris). 2.649 baris (1.981 `track_id`) diberi flag `potential_duplicate_track` |
| `tempo = 0` (1 baris) | Disimpan di `tempo_original`, flag `invalid_audio_record`, `tempo_for_analysis = NaN`, tanpa imputasi |
| Loudness ekstrem (7: 6 positif, 1 sangat rendah) | Flag `loudness_review` |
| Tempo ekstrem (5) dan durasi < 30 detik (2) | Flag `tempo_review`, `duration_review` |
| `popularity = 0` (2.703 baris, 8,23%; 2.620 track unik) | Dipertahankan sebagai nilai valid, flag `popularity_zero` |
| Nama artis | Kolom `artist_key` (huruf kecil, trim, rapikan spasi) |
| Nama playlist | Kolom `playlist_name_clean` (1.257 baris berubah); nama asli dipertahankan |
| Playlist tidak konsisten (8 playlist, 1.179 baris) | Flag `playlist_category_inconsistent`, label tidak diseragamkan paksa |
| Tipe data | `key` dan `mode` menjadi `category`; `release_date_standard` (datetime), `release_year` (Int64), `release_date_precision` |
| Outlier | Dipertahankan, flag `*_outlier` per variabel (metode IQR) |

**C3 — Data transformation (8 operasi):** grouping and aggregation (`genre_summary`), filtering (popularity ≥ 70: 4.834 baris, 2.635 track unik), sorting and ranking (dense rank), feature construction (`energy_category`: Low 2.181, Medium 12.732, High 17.920), date transformation (`yearly_release`, 1957–2020), pivot (`genre_energy_pivot`), Min-Max scaling 9 variabel audio, dan string normalization (`*_clean`).

**C4 — Data integration:** `track_level_profile` (28.356 baris, satu per `track_id`; 1.687 track muncul di lebih dari satu genre) dan `integrated_genre_analysis` (6 baris × 13 kolom).

**C5 — Sensitivity analysis (baseline = Retain All):**

| Skenario | Baris | Track unik | Mean popularity | Median popularity | Mean tempo |
|----------|-------|-----------|-----------------|-------------------|-----------|
| Baseline — Retain All | 32.833 | 28.356 | 42,4771 | 45,0 | 120,8848 |
| Q-05 — Deduplikasi track–playlist | 32.251 | 28.356 | 42,2806 | 45,0 | 120,9283 |
| Q-03 — Tanpa popularity = 0 | 30.130 | 25.736 | 46,2878 | 48,0 | 120,8161 |
| Q-06/Q-20 — Level track–genre | 30.385 | 28.356 | 41,0039 | 44,0 | 120,8878 |
| Q-07 — Tanpa potential duplicate | 30.184 | 26.375 | 42,1447 | 45,0 | 120,9475 |

Output Task C: `data/processed/spotify_processed.csv` (32.833 × 56), `reports/integrated_genre_analysis.csv`, `reports/track_level_profile.csv`, `reports/spotify_scaled_features.csv`, `reports/sensitivity_analysis.csv`, `reports/sensitivity_by_genre.csv`.

### Task D — Validation & Reproducibility

Tujuh pengecekan otomatis pada dataset processed — **semuanya PASS**:

| ID | Pengecekan |
|----|-----------|
| VAL_01 | Required columns exist |
| VAL_02 | Data types correct |
| VAL_03 | Domain constraints satisfied |
| VAL_04 | Identifiers & composite key valid |
| VAL_05 | Derived variables internally consistent |
| VAL_06 | Structure & metadata completeness preserved |
| VAL_07 | Quality flags consistent |

**Perbandingan 7 indikator kualitas (Before → After):**

| Indikator | Before | After |
|-----------|--------|-------|
| 1. Kelengkapan sel | 99,9980% | 100,0000% |
| 2. Kelengkapan baris | 99,9848% | 100,0000% |
| 3. Keunikan baris eksak | 100,0000% | 100,0000% |
| 4. Keunikan pasangan track–playlist | 98,2274% | 98,2274% |
| 5. Validitas aturan domain | 99,9970% | 100,0000% |
| 6. Konsistensi format tanggal | 94,2558% | 94,2558% |
| 7. Konsistensi atribut playlist | 98,3015% | 98,3015% |

Indikator 4, 6, dan 7 tidak berubah karena baris, format tanggal sumber, dan label playlist sengaja dipertahankan dan hanya didokumentasikan.

### Task E — Exploratory Data Analysis
Q1 (tabel ringkasan + barplot dan boxplot per genre), Q2 (genre tertinggi dan terendah per `release_year`, tren 2000–2020), Q3 (korelasi Pearson, regplot, dan heatmap), serta dampak preprocessing, uji sensitivitas, keterbatasan, dan potensi bias.

---

## 4. Temuan Utama

> Dihitung dari `spotify_processed.csv` (32.833 baris, grain *track–playlist entry*).

### Q1 — Perbedaan rata-rata popularitas antar genre

| Genre | Baris | Lagu unik | Mean | Median | Std | % popularity = 0 |
|-------|-------|-----------|------|--------|-----|------------------|
| pop | 5.507 | 5.132 | 47,74 | 52,0 | 25,16 | 5,68 |
| latin | 5.155 | 4.641 | 47,03 | 50,0 | 25,42 | 6,89 |
| rap | 5.746 | 5.486 | 43,22 | 47,0 | 23,30 | 7,59 |
| rock | 4.951 | 4.451 | 41,73 | 46,0 | 24,83 | 7,86 |
| r&b | 5.431 | 5.138 | 41,22 | 44,0 | 25,89 | 9,04 |
| edm | 6.043 | 5.537 | 34,83 | 36,0 | 23,15 | 11,90 |

Pop dan latin memiliki rata-rata popularitas tertinggi, sedangkan edm terendah dengan proporsi popularity = 0 terbesar. Nilai popularity = 0 diperlakukan sebagai skor valid, bukan missing value.

### Q2 — Genre dengan rata-rata popularitas tertinggi per tahun rilis

| Tahun | Genre #1 | Mean | Tahun | Genre #1 | Mean |
|-------|----------|------|-------|----------|------|
| 2006 | rock | 47,37 | 2014 | pop | 41,76 |
| 2007 | pop | 48,24 | 2015 | pop | 42,09 |
| 2008 | pop | 35,55 | 2016 | r&b | 41,61 |
| 2009 | latin | 40,16 | 2017 | pop | 48,42 |
| 2010 | latin | 42,98 | 2018 | pop | 52,22 |
| 2011 | pop | 48,49 | 2019 | r&b | 57,87 |
| 2012 | pop | 52,85 | 2020 | rap | 50,64 |
| 2013 | pop | 46,29 | | | |

**Frekuensi genre menjadi peringkat #1 (seluruh tahun rilis):** pop 23, r&b 12, rock 11, rap 9, edm 4, latin 4.

**Genre dengan rata-rata terendah (2006–2018):** edm 10 tahun, rock 1, r&b 1, rap 1.

### Q3 — Loudness, valence, dan tempo vs popularitas

| Fitur | Korelasi Pearson dengan `track_popularity` |
|-------|--------------------------------------------|
| loudness | 0,0577 |
| valence | 0,0332 |
| tempo (`tempo_for_analysis`) | −0,0056 |

Ketiganya menunjukkan hubungan linear yang **sangat lemah**. Nilai ini dibaca sebagai asosiasi, bukan sebab-akibat.

### Dampak preprocessing

| Kondisi | Observasi valid | Mean tempo (BPM) | Min tempo | Korelasi dengan popularity |
|---------|-----------------|------------------|-----------|----------------------------|
| Tempo asli | 32.833 | 120,8811 | 0,000 | −0,00538 |
| `tempo_for_analysis` | 32.832 | 120,8848 | 35,477 | −0,00561 |

Satu observasi `tempo = 0` dipertahankan di kolom sumber tetapi dikecualikan dari analisis tempo tanpa imputasi, karena mean/median subgenre belum tentu mewakili tempo aktual lagu.

### Keterbatasan dan potensi bias preprocessing

- **Playlist-level duplication:** lagu yang muncul di banyak playlist mendapat bobot lebih besar pada agregasi berbasis baris (mean popularity 42,4771 pada baseline vs 41,0039 pada level track–genre).
- **Popularity = 0:** nilai valid, tetapi memengaruhi rata-rata genre (mean naik menjadi 46,2878 bila dikecualikan sebagai pembanding).
- **Potential duplicate track:** kemiripan nama, artis, durasi, atau fitur audio tidak cukup untuk memastikan dua `track_id` adalah record yang sama, sehingga hanya ditandai.
- **Presisi tanggal:** tanggal rilis berpresisi campuran dan sebagian jatuh pada 1 Januari, sehingga analisis temporal dibatasi pada `release_year`.
- **Outlier:** dipertahankan dan ditandai per variabel karena nilai ekstrem pada satu fitur tidak menjadikan seluruh record tidak valid.

---

## 5. Reproducibility

### Prasyarat

- Python ≥ 3.10
- `pandas`, `numpy`, `matplotlib`, `seaborn`, `scikit-learn`, `jupyter`
- Koneksi internet (data raw dan processed dibaca dari URL GitHub)

**Environment yang tercatat pada notebook (`reports/environment_info.csv`):**

| Komponen | Versi |
|----------|-------|
| Operating System | Windows 11 |
| Python | 3.13.9 |
| pandas | 2.3.3 |
| numpy | 2.3.5 |
| matplotlib | 3.10.6 |
| seaborn | 0.13.2 |
| scikit-learn | 1.7.2 |

### Struktur repositori

```text
final-project-data-wrangling/
├── data/
│   ├── raw/
│   ├── interim/
│   └── processed/
│       └── spotify_processed.csv
├── notebooks/
│   ├── 01_data_understanding.ipynb
│   ├── 02_quality_assessment.ipynb
│   ├── 03_cleaning_transformation.ipynb
│   ├── 04_validation_eda.ipynb
│   └── 05_kaggle_publication.ipynb
├── src/
│   ├── cleaning.py
│   ├── transformation.py
│   └── validation.py
├── reports/
│   ├── data_dictionary.csv
│   ├── quality_issue_log.csv
│   ├── quality_comparison.csv
│   └── final_report.md
├── figures/
├── requirements.txt
├── README.md
└── .gitignore
```

### Cara menjalankan

```bash
git clone https://github.com/nabilashoffa/final-project-data-wrangling.git
cd final-project-data-wrangling

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install pandas numpy matplotlib seaborn scikit-learn jupyter
jupyter notebook
```

### Urutan eksekusi

1. **Task A** — `01_data_understanding.ipynb`: data dictionary dan workflow diagram.
2. **Task B** — `02_quality_assessment.ipynb`: quality issue log dan tujuh indikator kualitas awal.
3. **Task C** — `03_cleaning_transformation.ipynb`: processed dataset dan output analisis.
4. **Publikasi** — unggah `spotify_processed.csv` terbaru ke repositori GitHub.
5. **Task D** — `04_validation_eda.ipynb`: validasi dan perbandingan kualitas.
6. **Task E** — `05_kaggle_publication.ipynb`: EDA dan interpretasi.

### Catatan penting

- Data raw dibaca dari URL dengan **commit tetap**; tidak memerlukan salinan lokal.
- Task D membaca dataset processed dari `data/processed/spotify_processed.csv` (path lokal), sedangkan Task E membacanya dari URL GitHub. Jalankan Task D dan E **setelah** `spotify_processed.csv` hasil Task C tersedia/terunggah.
- Root proyek ditentukan otomatis (`Path.cwd().parent` bila dijalankan dari folder `notebooks/`); folder `reports/` dan `figures/` dibuat otomatis jika belum ada.
- Sampling visualisasi regresi menggunakan `random_state=42`.

---

## 6. Kontribusi Anggota

| Nama | NRP | Kontribusi |
|------|-----|------------|
| Jovani Ramadhania Kanedi | 5052251009 | task B,D,E |
| Nabilah Nurusshoffa Maryam | 5052251022 | task A,C |

---

## 7. Publikasi Kaggle

Notebook publikasi merangkum alur proyek Task A–D dan menyajikan analisis eksploratif Task E berdasarkan `spotify_processed.csv`.

**Link Kaggle:** (https://github.com/nabilashoffa/final-project-data-wrangling)

---

## 8. Pengungkapan Penggunaan AI

Dalam proses pengerjaan proyek ini, tim memanfaatkan teknologi kecerdasan buatan (AI), termasuk ChatGPT, Gemini, Claude sebagai alat bantu pendukung. Penggunaan AI mencakup beberapa hal berikut:

- Membantu memahami konsep dan tahapan data wrangling.
- Memberikan referensi dalam penyusunan dan perbaikan kode Python.
- Membantu mengidentifikasi serta mengatasi kesalahan (*debugging*) selama proses pengerjaan.
- Mendukung penyusunan dokumentasi, penjelasan metodologi, dan interpretasi hasil analisis.

Setiap saran atau keluaran yang dihasilkan oleh AI tidak diterapkan secara langsung tanpa pemeriksaan. Tim melakukan peninjauan, penyesuaian, serta pengujian melalui eksekusi kode dan validasi terhadap dataset yang digunakan.

Seluruh keputusan pengolahan data, pemeriksaan hasil, interpretasi analisis, dan tanggung jawab atas hasil akhir proyek tetap berada pada anggota tim.

---

## Sumber Data

- Raw dataset: repositori sumber (commit tetap) — lihat bagian Deskripsi Dataset.
- Processed dataset dan seluruh notebook: https://github.com/nabilashoffa/final-project-data-wrangling
