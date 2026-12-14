# Laporan Akhir — Data Wrangling Spotify Genre Dataset

_Dibuat otomatis oleh `generate_final_report.py` pada 2026-12-14. Seluruh angka pada laporan ini dibaca dari file output proyek._

## 1. Ringkasan

Proyek ini membersihkan dan menganalisis **Spotify Genre Dataset** melalui lima tahap: pemahaman data (Task A), penilaian kualitas (Task B), cleaning dan transformasi (Task C), validasi dan reproducibility (Task D), serta eksplorasi dan interpretasi (Task E). Dataset hasil akhir (`data/processed/spotify_processed.csv`) memiliki **32.833 baris** dan **56 kolom**. Seluruh record dipertahankan pada grain *track–playlist entry*; masalah kualitas ditandai dengan flag, bukan dihapus.

## 2. Sumber Data

- Raw dataset: <https://raw.githubusercontent.com/neni1705/FinalProject_DataWrangling-DS-ITS/488de37a5a559275194d62baa48812ce69d2307c/Dataset/Spotify%20Genre%20dataset/spotify_songs.csv>
- Processed dataset: <https://raw.githubusercontent.com/nabilashoffa/final-project-data-wrangling/main/data/processed/spotify_processed.csv>
- Repositori: <https://github.com/nabilashoffa/final-project-data-wrangling>

## 3. Task A — Pemahaman Data

- **Unit observasi:** satu baris adalah satu kemunculan lagu pada suatu playlist (*track–playlist entry*). Satu `track_id` dapat muncul di banyak playlist.
- **Ukuran:** 32.833 baris; data dictionary mendokumentasikan 23 variabel (`reports/data_dictionary.csv`).
- **Kunci komposit:** `track_id`, `playlist_id`, `playlist_subgenre` tidak memiliki duplikat. Pasangan dua kolom `track_id`–`playlist_id` dapat berulang karena subgenre berbeda, sehingga tidak otomatis dianggap duplikat.
- **Tiga pertanyaan analisis:** (1) perbedaan rata-rata popularitas antar genre, (2) genre dengan rata-rata popularitas tertinggi pada tiap tahun rilis album, (3) hubungan loudness, valence, dan tempo dengan popularitas.

## 4. Task B — Penilaian Kualitas Data

Masalah kualitas dicatat di `reports/quality_issue_log.csv`: 20 item diperiksa dan **16 item** memiliki temuan.

| ID | Kategori | Kolom | Baris terdampak | Keputusan final |
|---|---|---|---|---|
| Q-01 | Missing value | track_name, track_artist, track_album_name | 5 | Pertahankan baris dengan flag is_metadata_missing dan isi placeholder 'Unknown'; uji dampak di C1 & C5. |
| Q-03 | Missing value | track_popularity | 2.703 | Pertahankan nilai 0 sebagai skor valid pada skala 0–100, beri flag popularity_zero, dan uji sensitivitas dengan/tanpa nilai 0 di C5. |
| Q-05 | Duplikat | track_id, playlist_id | 582 | Pertahankan seluruh record; pasangan dua kolom yang berulang bukan duplikat identik karena atribut lain dapat berbeda. Bandingkan deduplikasi pasangan sebagai uji sensitivitas C5. |
| Q-06 | Duplikat | track_id | 4.477 | Pertahankan pada tabel utama; bentuk tabel turunan level track pada C4 dan uji di C5. |
| Q-07 | Duplikat | track_name, track_artist, duration_ms | 1.036 | Pertahankan dan beri flag potential_duplicate_track; uji dampaknya pada skenario C5. |
| Q-08 | Nilai tidak valid | tempo, danceability, duration_ms, dll. | 1 | Pertahankan tempo asli=0, beri flag invalid_audio_record, dan ubah hanya tempo_for_analysis menjadi NaN. Tidak dilakukan imputasi karena median subgenre belum tentu merepresentasikan tempo aktual lagu. |
| Q-11 | Nilai tidak valid | loudness | 6 | Dipertahankan apa adanya sebagai variasi musikal yang valid. |
| Q-12 | Nilai tidak valid | tempo, duration_ms | 6 | Dipertahankan dengan catatan dokumentasi. |
| Q-13 | Tipe data | track_album_release_date | 1.886 | Ekstrak kolom release_year (int) dan simpan presisi tanggal di C2 & C3. |
| Q-14 | Tipe data | track_album_release_date | 3.107 | Gunakan release_year untuk seluruh analisis tren waktu pada C3. |
| Q-15 | Tipe data | key, mode | 32.833 | Pertahankan kode key (0–11) dan mode (0/1), lalu konversi dtype menjadi category; keduanya bukan besaran kontinu. |
| Q-16 | Kategori tidak konsisten | track_artist | 48 | Buat kolom normalisasi teks pada C3 dan pertahankan nama asli untuk tampilan. |
| Q-17 | Kategori tidak konsisten | playlist_name | 1.257 | Normalisasi spasi pada C2/C3 dan gunakan playlist_id sebagai identifier utama. |
| Q-18 | Kategori tidak konsisten | playlist_id, playlist_genre, playlist_subgenre | 1.179 | Pertahankan label genre/subgenre pada setiap record. Periksa konflik atribut playlist secara terpisah; jangan menyelaraskan label melalui penghapusan pasangan karena kunci komposit tiga kolom terbukti unik. |
| Q-19 | Outlier | Fitur audio numerik & duration_ms | 13.607 | Pertahankan nilai asli dan tambahkan flag per variabel, termasuk tempo_outlier dan duration_ms_outlier. Outlier IQR tidak otomatis dihapus. |
| Q-20 | Struktural | track_id, playlist_id, playlist_genre | 1.687 | Bentuk profil level track dan benchmark genre pada C4; bandingkan analisis playlist-level dengan track-genre-level pada C5. |

## 5. Task C — Cleaning dan Transformasi

Keputusan utama:

- **Missing value:** lima record dengan `track_name`, `track_artist`, dan `track_album_name` kosong dipertahankan, diisi `Unknown`, dan diberi flag `is_metadata_missing`. Pilihan ini dibandingkan dengan listwise deletion dan dipilih karena mempertahankan seluruh observasi tanpa mengarang metadata.
- **Duplikat:** tidak ada duplikat baris eksak. Pengulangan pasangan `track_id`–`playlist_id` dipertahankan karena berbeda pada atribut lain; potential duplicate track hanya ditandai.
- **Nilai tidak valid:** satu nilai `tempo = 0` disimpan di kolom sumber, tetapi diisolasi menjadi `NaN` pada `tempo_for_analysis` tanpa imputasi.
- **Popularity = 0:** dianggap skor valid pada skala 0–100 dan diberi flag `popularity_zero`.
- **Outlier:** outlier IQR dipertahankan dan ditandai per variabel.
- **Transformasi:** agregasi, filtering, sorting, feature construction (termasuk `release_year`), transformasi tanggal, reshaping, scaling, dan normalisasi string.
- **Uji sensitivitas:** empat skenario alternatif dibandingkan dengan baseline (hasil rinci ada di notebook 03, bagian C5).

Jumlah baris per flag pada dataset processed:

| Flag | Kolom | Jumlah baris |
|---|---|---|
| Metadata kosong (diisi `Unknown`) | `is_metadata_missing` | 5 |
| `track_popularity = 0` (dipertahankan) | `popularity_zero` | 2.703 |
| Potential duplicate track (flag saja) | `potential_duplicate_track` | 2.649 |
| Record audio tidak valid (`tempo = 0`) | `invalid_audio_record` | 1 |
| Playlist dengan kategori tidak konsisten | `playlist_category_inconsistent` | 1.179 |

## 6. Task D — Validasi dan Reproducibility

Validasi dilakukan melalui tujuh pengecekan otomatis (VAL_01–VAL_07) dan perbandingan tujuh indikator kualitas sebelum dan sesudah preprocessing (`reports/quality_comparison.csv`).

| Indikator | Before (%) | After (%) | Perubahan (poin) |
|---|---|---|---|
| 1. Kelengkapan Sel (Cell Completeness) | 99,9980 | 100,0000 | 0,0020 |
| 2. Kelengkapan Baris (Row Completeness) | 99,9848 | 100,0000 | 0,0152 |
| 3. Keunikan Baris Eksak (Exact Row Uniqueness) | 100,0000 | 100,0000 | 0,0000 |
| 4. Keunikan Pasangan Track-Playlist (2-column pair) | 98,2274 | 98,2274 | 0,0000 |
| 5. Validitas Aturan Domain (Domain Validity) | 99,9970 | 100,0000 | 0,0030 |
| 6. Konsistensi Format Tanggal (YYYY-MM-DD) | 94,2558 | 94,2558 | 0,0000 |
| 7. Konsistensi Atribut Playlist (Playlist Consistency) | 98,3015 | 98,3015 | 0,0000 |

Keunikan pasangan `track_id`–`playlist_id` tidak mencapai 100% karena pengulangan pasangan dua kolom sengaja dipertahankan; kunci komposit tiga kolom tetap tanpa duplikat.

## 7. Task E — Hasil Analisis

### 7.1 Popularitas lagu per genre

| Genre | Jumlah baris | Lagu unik | Mean | Median | Std | Popularity = 0 (%) |
|---|---|---|---|---|---|---|
| pop | 5.507 | 5.132 | 47,74 | 52,0 | 25,16 | 5,68 |
| latin | 5.155 | 4.641 | 47,03 | 50,0 | 25,42 | 6,89 |
| rap | 5.746 | 5.486 | 43,22 | 47,0 | 23,30 | 7,59 |
| rock | 4.951 | 4.451 | 41,73 | 46,0 | 24,83 | 7,86 |
| r&b | 5.431 | 5.138 | 41,22 | 44,0 | 25,89 | 9,04 |
| edm | 6.043 | 5.537 | 34,83 | 36,0 | 23,15 | 11,90 |

Genre dengan rata-rata popularitas tertinggi adalah **pop** (47,74), sedangkan yang terendah adalah **edm** (34,83). Nilai popularity = 0 diperlakukan sebagai skor valid sehingga ikut memengaruhi rata-rata.

### 7.2 Genre terpopuler dan terendah per tahun

Jumlah tahun setiap genre menjadi peringkat pertama berdasarkan rata-rata popularitas (tahun rilis 1957–2020):

| Genre | Jumlah tahun peringkat #1 |
|---|---|
| pop | 23 |
| r&b | 12 |
| rock | 11 |
| rap | 9 |
| edm | 4 |
| latin | 4 |

Jumlah tahun setiap genre menjadi peringkat terbawah (2006–2018):

| Genre | Jumlah tahun peringkat terbawah |
|---|---|
| edm | 10 |
| rock | 1 |
| r&b | 1 |
| rap | 1 |

### 7.3 Loudness, valence, dan tempo terhadap popularitas

| Fitur | r (Pearson) | Kekuatan |
|---|---|---|
| Loudness | 0,0577 | sangat lemah |
| Valence | 0,0332 | sangat lemah |
| Tempo (tempo_for_analysis) | -0,0056 | sangat lemah |

Korelasi terkuat adalah **Loudness** (r = 0,0577), tergolong sangat lemah. Nilai ini menggambarkan asosiasi linear, bukan hubungan sebab-akibat.

## 8. Keterbatasan dan Potensi Bias

- **Duplikasi level playlist:** lagu yang muncul di banyak playlist mendapat bobot lebih besar pada agregasi berbasis baris.
- **Popularity = 0:** proporsinya dapat menggeser rata-rata genre; pengaruhnya diuji sebagai skenario sensitivitas, bukan dihapus.
- **Potential duplicate track:** kemiripan nama, artis, durasi, atau fitur audio tidak cukup untuk memastikan dua `track_id` adalah record yang sama.
- **Presisi tanggal:** tanggal rilis memiliki presisi campuran sehingga analisis waktu difokuskan pada `release_year`.
- **Outlier:** nilai ekstrem pada satu fitur tidak menjadi alasan menghapus seluruh record karena fitur lain pada baris itu masih informatif.

## 9. Reproducibility

- Notebook dijalankan berurutan dari `01` sampai `05` pada folder `notebooks/`.
- Dataset raw dibaca dari URL dengan commit tetap; dataset processed dihasilkan oleh notebook 03 ke `data/processed/spotify_processed.csv`.
- Versi Python dan library tercatat di `requirements.txt`.
- Gambar tersimpan di folder `figures/`.
