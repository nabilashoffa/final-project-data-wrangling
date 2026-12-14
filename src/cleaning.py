"""Modul cleaning proyek Spotify Genre Data Wrangling.

Berisi fungsi penanganan masalah kualitas data hasil Task B sesuai keputusan
yang benar-benar dipakai pada Task C (notebook 03):

* Missing values : record metadata kosong dipertahankan, diisi placeholder
  "Unknown" dan ditandai ``is_metadata_missing`` (bukan listwise deletion).
* Duplikasi      : TIDAK ada baris yang dihapus (Opsi A - keep all). Potential
  duplicate hanya ditandai melalui ``potential_duplicate_track``.
* Invalid values : tempo = 0 dipertahankan di kolom asli, ditandai
  ``invalid_audio_record`` dan diisolasi ke ``tempo_for_analysis`` tanpa
  imputasi. Nilai tidak wajar lain (loudness, tempo ekstrem, durasi pendek,
  popularity = 0) hanya ditandai.
* Outlier        : metode IQR (1.5 x IQR); nilai dipertahankan dan setiap
  variabel diberi flag ``<kolom>_outlier``.

Semua fungsi bersifat non-mutating: DataFrame input tidak diubah dan salinan
baru dikembalikan. Jumlah baris tidak pernah berubah.

Urutan pemanggilan pada notebook 03 (modul ``transformation`` disisipkan
sesuai urutan sel notebook agar urutan kolom 56 kolom tetap sama):

1.  cleaning.handle_missing_metadata
2.  cleaning.flag_potential_duplicate_tracks
3.  cleaning.flag_invalid_tempo
4.  cleaning.flag_loudness_review
5.  cleaning.flag_tempo_and_duration_review
6.  cleaning.flag_popularity_zero
7.  transformation.add_artist_key, transformation.add_normalized_text_columns
8.  cleaning.flag_playlist_category_inconsistency
9.  transformation.convert_key_mode_to_category, ...add_release_date_columns,
    ...add_release_date_precision
10. cleaning.flag_iqr_outliers
11. transformation.add_energy_category, transformation.add_normalized_text_columns
12. cleaning.cast_flag_columns_to_bool
"""

from __future__ import annotations

from typing import Iterable, Mapping, Sequence

import pandas as pd

# ---------------------------------------------------------------------------
# Konstanta aturan proyek (diambil dari notebook 02 dan 03)
# ---------------------------------------------------------------------------

METADATA_COLUMNS = ["track_name", "track_artist", "track_album_name"]
MISSING_PLACEHOLDER = "Unknown"
MISSING_FLAG_COLUMN = "is_metadata_missing"

PAIR_KEY = ["track_id", "playlist_id"]
COMPOSITE_KEY = ["track_id", "playlist_id", "playlist_subgenre"]
POTENTIAL_DUPLICATE_KEY = ["track_name", "track_artist", "duration_ms"]
POTENTIAL_DUPLICATE_FLAG = "potential_duplicate_track"

ID_COLUMNS = ["track_id", "playlist_id"]

# Tujuh fitur audio berskala 0-1.
AUDIO_UNIT_FEATURES = [
    "danceability", "energy", "speechiness", "acousticness",
    "instrumentalness", "liveness", "valence",
]

# Ambang peninjauan Task C. Catatan: Task B memakai -60 dB untuk loudness,
# tetapi yang diterapkan pada Task C adalah -40 dB.
VERY_LOW_LOUDNESS_DB = -40
EXTREME_TEMPO_BPM = (40, 220)
SHORT_DURATION_MS = 30000

# Variabel yang diperiksa outlier-nya (IQR). Untuk "tempo" yang dipakai adalah
# kolom ``tempo_for_analysis`` (tempo = 0 dikecualikan).
OUTLIER_COLUMNS = [
    "track_popularity", "danceability", "energy", "loudness", "speechiness",
    "acousticness", "instrumentalness", "liveness", "valence", "tempo",
    "duration_ms",
]
IQR_MULTIPLIER = 1.5

# Aturan domain pada pemeriksaan invalid value Task C (setelah tempo diisolasi).
DOMAIN_RULES = {
    "track_popularity": (0, 100),
    **{column: (0, 1) for column in AUDIO_UNIT_FEATURES},
    "key": (0, 11),
    "mode": (0, 1),
    "tempo_for_analysis": (0, float("inf")),
    "duration_ms": (0, float("inf")),
}

# Kolom flag bertipe boolean pada dataset akhir (ditambah semua ``*_outlier``).
BASE_FLAG_COLUMNS = [
    "is_metadata_missing", "potential_duplicate_track",
    "invalid_audio_record", "popularity_zero",
    "playlist_category_inconsistent", "loudness_review",
    "tempo_review", "duration_review",
]


# ---------------------------------------------------------------------------
# 1. Missing values (C1)
# ---------------------------------------------------------------------------

def handle_missing_metadata(
    df: pd.DataFrame,
    metadata_cols: Sequence[str] = METADATA_COLUMNS,
    placeholder: str = MISSING_PLACEHOLDER,
    flag_col: str = MISSING_FLAG_COLUMN,
) -> pd.DataFrame:
    """Placeholder imputation: isi metadata kosong dengan "Unknown" + flag.

    Keputusan C1: seluruh baris dipertahankan (tidak ada listwise deletion).
    ``flag_col`` bernilai True pada baris yang salah satu kolom metadatanya
    kosong sebelum diisi.
    """
    cols = list(metadata_cols)
    result = df.copy(deep=True)
    mask_missing = result[cols].isnull().any(axis=1)
    result[cols] = result[cols].fillna(placeholder)
    result[flag_col] = mask_missing.astype(bool)
    return result


# ---------------------------------------------------------------------------
# 2. Duplikasi (C2 - Duplicate Resolution)
# ---------------------------------------------------------------------------

def summarize_duplicates(df: pd.DataFrame) -> dict:
    """Ringkas bukti duplikasi yang mendasari keputusan "keep all".

    Mengembalikan dict berisi jumlah baris, duplikat baris eksak, duplikat
    pasangan ``track_id + playlist_id`` (beserta jumlah kelompoknya), duplikat
    kunci komposit 3 kolom, track unik, kemunculan track tambahan, dan jumlah
    track yang muncul pada lebih dari satu playlist.
    """
    pair_mask_all = df.duplicated(subset=PAIR_KEY, keep=False)
    unique_tracks = df["track_id"].nunique()
    playlists_per_track = df.groupby("track_id")["playlist_id"].nunique()
    return {
        "total_rows": len(df),
        "exact_duplicates": int(df.duplicated().sum()),
        "pair_duplicates": int(df.duplicated(subset=PAIR_KEY).sum()),
        "pair_duplicate_groups": int(
            df.loc[pair_mask_all, PAIR_KEY].drop_duplicates().shape[0]
        ),
        "composite_key_duplicates": int(df.duplicated(subset=COMPOSITE_KEY).sum()),
        "unique_tracks": int(unique_tracks),
        "extra_track_occurrences": int(len(df) - unique_tracks),
        "multi_playlist_tracks": int((playlists_per_track > 1).sum()),
    }


def find_potential_duplicate_groups(
    df: pd.DataFrame,
    key: Sequence[str] = POTENTIAL_DUPLICATE_KEY,
) -> pd.DataFrame:
    """Kelompok potential duplicate: ``track_id`` berbeda, key yang sama.

    Kolom hasil: ``key`` + ``total_track_ids`` + ``track_ids`` (list track_id).
    """
    return (
        df.groupby(list(key))
        .agg(
            total_track_ids=("track_id", "nunique"),
            track_ids=("track_id", lambda x: list(pd.unique(x))),
        )
        .query("total_track_ids > 1")
        .reset_index()
    )


def flag_potential_duplicate_tracks(
    df: pd.DataFrame,
    flag_col: str = POTENTIAL_DUPLICATE_FLAG,
    key: Sequence[str] = POTENTIAL_DUPLICATE_KEY,
) -> pd.DataFrame:
    """Tandai baris yang ``track_id``-nya termasuk kelompok potential duplicate.

    Keputusan C2 (Q-07): tidak ada baris yang dihapus; potential duplicate
    diperlakukan sebagai indikasi, bukan duplikasi pasti.
    """
    result = df.copy(deep=True)
    groups = find_potential_duplicate_groups(result, key)
    duplicate_track_ids = set(groups["track_ids"].explode())
    result[flag_col] = result["track_id"].isin(duplicate_track_ids)
    return result


# ---------------------------------------------------------------------------
# 3. Invalid values (C2 - Invalid-Value Treatment)
# ---------------------------------------------------------------------------

def audit_domain_rules(
    df: pd.DataFrame,
    rules: Mapping[str, tuple] | None = None,
    strictly_positive: Iterable[str] = ("tempo", "tempo_for_analysis"),
) -> pd.DataFrame:
    """Hitung pelanggaran aturan domain per variabel (tabel domain Task C).

    ``rules`` berisi ``{kolom: (batas_bawah, batas_atas)}``; default
    ``DOMAIN_RULES``. Kolom di ``strictly_positive`` dianggap tidak valid bila
    nilainya ada dan <= 0 (NaN pada ``tempo_for_analysis`` tidak dihitung).
    Pada urutan notebook, fungsi ini dijalankan sebelum ``key``/``mode``
    diubah menjadi category; kolom category tetap ditangani lewat float.
    """
    rules = DOMAIN_RULES if rules is None else rules
    strictly_positive = set(strictly_positive)
    rows = []
    for column, (lower, upper) in rules.items():
        values = df[column]
        if isinstance(values.dtype, pd.CategoricalDtype):
            values = values.astype("float64")
        if column in strictly_positive:
            invalid_mask = values.notna() & (values <= 0)
        else:
            invalid_mask = (values < lower) | (values > upper)
        rows.append({
            "Variable": column,
            "Invalid Count": invalid_mask.sum(),
            "Minimum": values.min(),
            "Maximum": values.max(),
            "Expected Range": f"{lower} to {upper}",
        })
    return pd.DataFrame(rows)


def audit_identifiers(
    df: pd.DataFrame,
    id_columns: Sequence[str] = ID_COLUMNS,
) -> pd.DataFrame:
    """Audit kolom identifier: missing, string kosong, unik, nilai berulang, tipe.

    Pengulangan identifier dinilai sesuai struktur pencatatan dataset
    (track pada banyak playlist), sehingga hanya dilaporkan, tidak diubah.
    """
    rows = []
    for column in id_columns:
        if column not in df.columns:
            continue
        rows.append({
            "Variable": column,
            "Missing Count": df[column].isna().sum(),
            "Empty String Count": df[column].astype("string").str.strip().eq("").sum(),
            "Unique Count": df[column].nunique(),
            "Duplicate Value Count": df[column].duplicated().sum(),
            "Data Type": str(df[column].dtype),
        })
    return pd.DataFrame(rows)


def flag_invalid_tempo(df: pd.DataFrame, tempo_column: str = "tempo") -> pd.DataFrame:
    """Isolasi tempo tidak valid tanpa imputasi.

    Menambah ``tempo_original`` (salinan numerik tempo), ``invalid_audio_record``
    (tempo <= 0) dan ``tempo_for_analysis`` (tempo > 0, selain itu NaN).
    Kolom ``tempo`` asli tidak diubah dan baris tidak dihapus.
    """
    result = df.copy(deep=True)
    result["tempo_original"] = pd.to_numeric(result[tempo_column], errors="coerce")
    result["invalid_audio_record"] = result["tempo_original"] <= 0
    result["tempo_for_analysis"] = result["tempo_original"].where(
        result["tempo_original"] > 0
    )
    return result


def flag_loudness_review(
    df: pd.DataFrame,
    very_low_threshold: float = VERY_LOW_LOUDNESS_DB,
) -> pd.DataFrame:
    """Tandai loudness positif (> 0 dB) dan sangat rendah (< ambang) untuk ditinjau.

    Menambah ``loudness_review`` dan ``loudness_review_reason``. Nilai
    dipertahankan apa adanya.
    """
    result = df.copy(deep=True)
    positive = result["loudness"] > 0
    very_low = result["loudness"] < very_low_threshold
    result["loudness_review"] = positive | very_low
    result["loudness_review_reason"] = pd.NA
    result.loc[positive, "loudness_review_reason"] = "Positive loudness"
    result.loc[very_low, "loudness_review_reason"] = (
        f"Very low loudness (< {very_low_threshold:g} dB)"
    )
    return result


def flag_tempo_and_duration_review(
    df: pd.DataFrame,
    tempo_bounds: tuple = EXTREME_TEMPO_BPM,
    short_duration_ms: int = SHORT_DURATION_MS,
) -> pd.DataFrame:
    """Tandai tempo ekstrem (di luar batas, > 0) dan durasi pendek (> 0 dan < ambang).

    Menambah ``tempo_review``, ``duration_review``, ``tempo_review_reason`` dan
    ``duration_review_reason`` (urutan kolom sama dengan notebook). Nilai
    dipertahankan; tempo = 0 ditangani ``flag_invalid_tempo``.
    """
    low, high = tempo_bounds
    result = df.copy(deep=True)
    extreme_tempo = (result["tempo"] > 0) & (
        (result["tempo"] < low) | (result["tempo"] > high)
    )
    short_duration = (result["duration_ms"] > 0) & (
        result["duration_ms"] < short_duration_ms
    )
    result["tempo_review"] = extreme_tempo
    result["duration_review"] = short_duration
    result["tempo_review_reason"] = pd.NA
    result["duration_review_reason"] = pd.NA
    result.loc[extreme_tempo, "tempo_review_reason"] = (
        f"Extreme tempo (<{low} or >{high} BPM)"
    )
    result.loc[short_duration, "duration_review_reason"] = (
        f"Duration <{short_duration_ms // 1000} seconds"
    )
    return result


def flag_popularity_zero(df: pd.DataFrame) -> pd.DataFrame:
    """Tandai ``track_popularity == 0`` pada kolom ``popularity_zero``.

    Keputusan Q-03: nilai 0 dipertahankan sebagai skor valid (skala 0-100);
    flag hanya untuk analisis sensitivitas.
    """
    result = df.copy(deep=True)
    result["popularity_zero"] = result["track_popularity"].eq(0)
    return result


def flag_playlist_category_inconsistency(df: pd.DataFrame) -> pd.DataFrame:
    """Tandai playlist yang memiliki lebih dari satu genre atau subgenre.

    Menambah ``playlist_category_inconsistent``. Label TIDAK diseragamkan
    karena belum ada dasar untuk menentukan label yang benar.
    """
    result = df.copy(deep=True)
    genre_count = result.groupby("playlist_id")["playlist_genre"].transform("nunique")
    subgenre_count = result.groupby("playlist_id")["playlist_subgenre"].transform(
        "nunique"
    )
    result["playlist_category_inconsistent"] = (genre_count > 1) | (subgenre_count > 1)
    return result


# ---------------------------------------------------------------------------
# 4. Outlier (C2 - Other Identified Quality Problems)
# ---------------------------------------------------------------------------

def _outlier_values(df: pd.DataFrame, column: str, tempo_column: str) -> pd.Series:
    """Ambil nilai yang diperiksa; ``tempo`` memakai kolom tempo_for_analysis."""
    return df[tempo_column] if column == "tempo" else df[column]


def _iqr_bounds(values: pd.Series, multiplier: float = IQR_MULTIPLIER) -> tuple:
    """Batas bawah dan atas metode IQR (Q1 - k*IQR, Q3 + k*IQR)."""
    q1 = values.quantile(0.25)
    q3 = values.quantile(0.75)
    iqr = q3 - q1
    return q1 - multiplier * iqr, q3 + multiplier * iqr


def iqr_outlier_summary(
    df: pd.DataFrame,
    columns: Sequence[str] = OUTLIER_COLUMNS,
    tempo_column: str = "tempo_for_analysis",
) -> pd.DataFrame:
    """Tabel batas IQR dan jumlah outlier per variabel."""
    rows = []
    for column in columns:
        values = _outlier_values(df, column, tempo_column)
        lower, upper = _iqr_bounds(values)
        outlier_mask = (values < lower) | (values > upper)
        rows.append({
            "Variable": column,
            "Lower Bound": lower,
            "Upper Bound": upper,
            "Outlier Count": outlier_mask.sum(),
        })
    return pd.DataFrame(rows)


def flag_iqr_outliers(
    df: pd.DataFrame,
    columns: Sequence[str] = OUTLIER_COLUMNS,
    tempo_column: str = "tempo_for_analysis",
) -> pd.DataFrame:
    """Tambah flag boolean ``<kolom>_outlier`` berdasarkan IQR 1.5.

    Keputusan C2: outlier tidak dihapus/di-trim karena dapat merupakan variasi
    musikal yang valid. Untuk ``tempo`` dipakai ``tempo_for_analysis``.
    """
    result = df.copy(deep=True)
    for column in columns:
        values = _outlier_values(result, column, tempo_column)
        lower, upper = _iqr_bounds(values)
        result[f"{column}_outlier"] = (values < lower) | (values > upper)
    return result


# ---------------------------------------------------------------------------
# 5. Finalisasi tipe flag (sebelum ekspor spotify_processed.csv)
# ---------------------------------------------------------------------------

def get_flag_columns(df: pd.DataFrame) -> list:
    """Daftar kolom flag: ``BASE_FLAG_COLUMNS`` + semua kolom ``*_outlier``."""
    return BASE_FLAG_COLUMNS + [c for c in df.columns if c.endswith("_outlier")]


def cast_flag_columns_to_bool(
    df: pd.DataFrame,
    flag_columns: Sequence[str] | None = None,
) -> pd.DataFrame:
    """Samakan seluruh kolom flag menjadi boolean (NaN -> False)."""
    result = df.copy(deep=True)
    flag_columns = get_flag_columns(result) if flag_columns is None else flag_columns
    for column in flag_columns:
        if column in result.columns:
            result[column] = result[column].fillna(False).astype(bool)
    return result
