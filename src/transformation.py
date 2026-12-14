"""Modul transformasi proyek Spotify Genre Data Wrangling.

Berisi fungsi standardisasi, konversi tipe data, pembentukan variabel baru,
transformasi (C3), integrasi data (C4) dan skenario sensitivitas (C5) sesuai
notebook 03. Nama kolom, aturan, dan struktur output dipertahankan.

Semua fungsi bersifat non-mutating dan tidak mengubah jumlah baris dataset
utama. Kolom asli tidak ditimpa; hasil standardisasi disimpan pada kolom baru
(``artist_key``, ``*_clean``, ``release_date_standard``, dst.).

Fungsi ``add_*`` / ``convert_*`` mengembalikan DataFrame lengkap sehingga dapat
disisipkan di antara fungsi modul ``cleaning`` sesuai urutan notebook 03.
Fungsi ``build_*`` / ``filter_*`` / ``rank_*`` / ``pivot_*`` / ``scale_*`` /
``summarize_*`` menghasilkan tabel turunan dan tidak mengubah dataset utama.
"""

from __future__ import annotations

from typing import Mapping, Sequence

import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler

# ---------------------------------------------------------------------------
# Konstanta aturan proyek (notebook 03)
# ---------------------------------------------------------------------------

# Label referensi saja; kode asli key/mode dipertahankan pada dataset.
KEY_LABELS = {
    0: "C", 1: "C#/Db", 2: "D", 3: "D#/Eb", 4: "E", 5: "F",
    6: "F#/Gb", 7: "G", 8: "G#/Ab", 9: "A", 10: "A#/Bb", 11: "B",
}
MODE_LABELS = {0: "Minor", 1: "Major"}

ENERGY_BINS = [-float("inf"), 0.4, 0.7, float("inf")]
ENERGY_LABELS = ["Low Energy", "Medium Energy", "High Energy"]

POPULAR_TRACK_THRESHOLD = 70

SCALING_COLUMNS = [
    "danceability", "energy", "loudness", "speechiness", "acousticness",
    "instrumentalness", "liveness", "valence", "tempo",
]

TRACK_TEXT_COLUMNS = ["track_name", "track_artist", "track_album_name"]

BASELINE_SCENARIO = "Baseline - Retain All"


# ---------------------------------------------------------------------------
# 1. Standardisasi kategori dan teks (C2 - Category Standardization, C3)
# ---------------------------------------------------------------------------

def normalize_whitespace(series: pd.Series) -> pd.Series:
    """Rapikan spasi: spasi berulang -> satu spasi, lalu trim tepi."""
    return series.astype("string").str.replace(r"\s+", " ", regex=True).str.strip()


def add_artist_key(
    df: pd.DataFrame,
    source: str = "track_artist",
    target: str = "artist_key",
) -> pd.DataFrame:
    """Buat ``artist_key``: huruf kecil, trim, spasi berulang dirapikan.

    Dipakai untuk pengelompokan tanpa merusak penulisan asli ``track_artist``.
    """
    result = df.copy(deep=True)
    result[target] = (
        result[source]
        .astype("string")
        .str.lower()
        .str.strip()
        .str.replace(r"\s+", " ", regex=True)
    )
    return result


def add_normalized_text_columns(
    df: pd.DataFrame,
    columns: Sequence[str],
    suffix: str = "_clean",
) -> pd.DataFrame:
    """Buat kolom ``<kolom>_clean`` berisi teks dengan spasi dirapikan.

    Pada notebook dipanggil dua kali: ``["playlist_name"]`` (standardisasi
    kategori C2) dan ``TRACK_TEXT_COLUMNS`` (String Normalization C3).
    Kolom asli tidak diubah.
    """
    result = df.copy(deep=True)
    for column in columns:
        result[f"{column}{suffix}"] = normalize_whitespace(result[column])
    return result


# ---------------------------------------------------------------------------
# 2. Konversi tipe data (C2 - Type Conversion)
# ---------------------------------------------------------------------------

def convert_key_mode_to_category(
    df: pd.DataFrame,
    columns: Sequence[str] = ("key", "mode"),
) -> pd.DataFrame:
    """Ubah ``key`` dan ``mode`` menjadi dtype category (kode asli dipertahankan)."""
    result = df.copy(deep=True)
    for column in columns:
        result[column] = result[column].astype("category")
    return result


def add_release_date_columns(
    df: pd.DataFrame,
    date_column: str = "track_album_release_date",
) -> pd.DataFrame:
    """Buat ``release_date_standard`` (datetime) dan ``release_year`` (Int64).

    Format tanggal campuran (YYYY, YYYY-MM, YYYY-MM-DD) diparse dengan
    ``format="mixed"``; kolom tanggal asli dipertahankan.
    """
    result = df.copy(deep=True)
    result["release_date_standard"] = pd.to_datetime(
        result[date_column], format="mixed", errors="coerce"
    )
    result["release_year"] = result["release_date_standard"].dt.year.astype("Int64")
    return result


def add_release_date_precision(
    df: pd.DataFrame,
    date_column: str = "track_album_release_date",
) -> pd.DataFrame:
    """Catat presisi tanggal sumber pada ``release_date_precision``.

    Nilai: "YYYY", "YYYY-MM", atau "YYYY-MM-DD" (selain dua pola pertama).
    """
    result = df.copy(deep=True)
    original_date = result[date_column].astype("string")
    year_only = original_date.str.fullmatch(r"\d{4}")
    year_month = original_date.str.fullmatch(r"\d{4}-\d{2}")
    result["release_date_precision"] = np.select(
        [year_only.fillna(False).astype(bool), year_month.fillna(False).astype(bool)],
        ["YYYY", "YYYY-MM"],
        default="YYYY-MM-DD",
    )
    return result


# ---------------------------------------------------------------------------
# 3. Transformasi data (C3)
# ---------------------------------------------------------------------------

def add_energy_category(
    df: pd.DataFrame,
    bins: Sequence[float] = ENERGY_BINS,
    labels: Sequence[str] = ENERGY_LABELS,
) -> pd.DataFrame:
    """Feature construction: ``energy_category`` (Low < 0.4 <= Medium < 0.7 <= High).

    Nilai ``energy`` asli tidak diubah.
    """
    result = df.copy(deep=True)
    result["energy_category"] = pd.cut(
        result["energy"], bins=list(bins), labels=list(labels), right=False
    )
    return result


def build_genre_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Grouping and aggregation per ``playlist_genre`` (hasil dibulatkan 2 desimal)."""
    return (
        df.groupby("playlist_genre")
        .agg(
            total_occurrences=("track_id", "size"),
            unique_tracks=("track_id", "nunique"),
            avg_popularity=("track_popularity", "mean"),
            avg_danceability=("danceability", "mean"),
            avg_energy=("energy", "mean"),
            avg_tempo=("tempo_for_analysis", "mean"),
        )
        .reset_index()
        .round(2)
    )


def filter_popular_tracks(
    df: pd.DataFrame,
    min_popularity: int = POPULAR_TRACK_THRESHOLD,
) -> pd.DataFrame:
    """Subset baris dengan ``track_popularity >= min_popularity`` (dataset utama utuh)."""
    return df[df["track_popularity"] >= min_popularity].copy()


def rank_tracks_by_popularity(df: pd.DataFrame) -> pd.DataFrame:
    """Urutkan menurun menurut popularity dan beri ``popularity_rank`` (dense).

    Setiap kemunculan track pada playlist berbeda tetap dipertahankan.
    """
    top_tracks = (
        df[["track_name", "track_artist", "playlist_genre", "track_popularity"]]
        .sort_values(by="track_popularity", ascending=False)
        .reset_index(drop=True)
    )
    top_tracks["popularity_rank"] = (
        top_tracks["track_popularity"].rank(method="dense", ascending=False).astype(int)
    )
    return top_tracks


def build_yearly_release_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Jumlah kemunculan dan track unik per ``release_year`` (NaN tahun dibuang)."""
    return (
        df.dropna(subset=["release_year"])
        .groupby("release_year")
        .agg(
            total_occurrences=("track_id", "size"),
            unique_tracks=("track_id", "nunique"),
        )
        .reset_index()
        .sort_values("release_year")
    )


def pivot_popularity_by_genre_energy(df: pd.DataFrame) -> pd.DataFrame:
    """Pivot rata-rata popularity: baris ``playlist_genre`` x kolom ``energy_category``."""
    return pd.pivot_table(
        df,
        index="playlist_genre",
        columns="energy_category",
        values="track_popularity",
        aggfunc="mean",
        observed=False,
    ).round(2)


def scale_audio_features(
    df: pd.DataFrame,
    columns: Sequence[str] = SCALING_COLUMNS,
    tempo_column: str = "tempo_for_analysis",
    id_column: str | None = None,
) -> pd.DataFrame:
    """Min-Max scaling fitur audio; hasil pada kolom ``<kolom>_scaled``.

    Untuk ``tempo`` dipakai ``tempo_for_analysis`` sehingga tempo = 0 menjadi
    NaN pada ``tempo_scaled``. Indeks dan jumlah baris sama dengan ``df``;
    dataset utama tidak diubah. Jika ``id_column`` diberikan (mis. "track_id"),
    kolom tersebut ditaruh paling kiri (format ``spotify_scaled_features.csv``).
    """
    columns = list(columns)
    scaling_data = df[columns].copy()
    if "tempo" in scaling_data.columns:
        scaling_data["tempo"] = df[tempo_column]
    scaled_data = MinMaxScaler().fit_transform(scaling_data)
    scaled = pd.DataFrame(
        scaled_data,
        columns=[f"{column}_scaled" for column in columns],
        index=df.index,
    )
    if id_column is not None:
        scaled = pd.concat([df[[id_column]].copy(), scaled], axis=1)
    return scaled


# ---------------------------------------------------------------------------
# 4. Integrasi data (C4)
# ---------------------------------------------------------------------------

def build_genre_popularity_profile(df: pd.DataFrame) -> pd.DataFrame:
    """Derived Table 1: kemunculan, track unik, dan rata-rata popularity per genre."""
    profile = (
        df.groupby("playlist_genre")
        .agg(
            total_occurrences=("track_id", "size"),
            unique_tracks=("track_id", "nunique"),
            avg_popularity=("track_popularity", "mean"),
        )
        .reset_index()
    )
    profile["avg_popularity"] = profile["avg_popularity"].round(2)
    return profile


def build_genre_audio_profile(df: pd.DataFrame) -> pd.DataFrame:
    """Derived Table 2: rata-rata fitur audio per genre (3 desimal)."""
    return (
        df.groupby("playlist_genre")
        .agg(
            avg_danceability=("danceability", "mean"),
            avg_energy=("energy", "mean"),
            avg_loudness=("loudness", "mean"),
            avg_speechiness=("speechiness", "mean"),
            avg_acousticness=("acousticness", "mean"),
            avg_instrumentalness=("instrumentalness", "mean"),
            avg_liveness=("liveness", "mean"),
            avg_valence=("valence", "mean"),
            avg_tempo=("tempo_for_analysis", "mean"),
        )
        .reset_index()
        .round(3)
    )


def integrate_genre_profiles(
    popularity_profile: pd.DataFrame,
    audio_profile: pd.DataFrame,
) -> pd.DataFrame:
    """Gabungkan dua profil genre (inner join, ``validate="one_to_one"``).

    Hasil pada dataset proyek: 6 baris x 13 kolom
    (``integrated_genre_analysis.csv``).
    """
    return pd.merge(
        popularity_profile,
        audio_profile,
        on="playlist_genre",
        how="inner",
        validate="one_to_one",
    )


def build_track_level_profile(df: pd.DataFrame) -> pd.DataFrame:
    """Profil level track: satu baris per ``track_id`` (``track_level_profile.csv``)."""
    return (
        df.groupby("track_id", as_index=False)
        .agg(
            track_name=("track_name", "first"),
            track_artist=("track_artist", "first"),
            track_popularity=("track_popularity", "median"),
            playlist_count=("playlist_id", "nunique"),
            genre_count=("playlist_genre", "nunique"),
            mean_danceability=("danceability", "mean"),
            mean_energy=("energy", "mean"),
            mean_loudness=("loudness", "mean"),
            mean_valence=("valence", "mean"),
            mean_tempo=("tempo_for_analysis", "mean"),
            potential_duplicate_track=("potential_duplicate_track", "max"),
        )
    )


# ---------------------------------------------------------------------------
# 5. Skenario sensitivitas (C5) - dataset utama tidak diubah
# ---------------------------------------------------------------------------

def build_sensitivity_scenarios(df: pd.DataFrame) -> dict:
    """Bentuk lima skenario C5 sebagai ``{nama_skenario: DataFrame}``.

    Hanya pembanding analitis; keputusan final tetap mempertahankan seluruh
    record. Nama skenario sama dengan notebook.
    """
    return {
        BASELINE_SCENARIO: df.copy(),
        "Q-05 - Deduplicate track-playlist": df.drop_duplicates(
            subset=["track_id", "playlist_id"], keep="first"
        ).copy(),
        "Q-03 - Exclude popularity zero": df.loc[df["track_popularity"].ne(0)].copy(),
        "Q-06/Q-20 - Track-genre level": df.drop_duplicates(
            subset=["track_id", "playlist_genre"], keep="first"
        ).copy(),
        "Q-07 - Exclude potential duplicates": df.loc[
            ~df["potential_duplicate_track"].astype(bool)
        ].copy(),
    }


def _scenario_summary(frame: pd.DataFrame, scenario: str) -> dict:
    """Ringkasan satu skenario; tempo dihitung dari ``tempo_original`` > 0."""
    tempo_values = pd.to_numeric(frame["tempo_original"], errors="coerce").where(
        lambda x: x > 0
    )
    return {
        "Scenario": scenario,
        "Total Rows": len(frame),
        "Unique Tracks": frame["track_id"].nunique(),
        "Mean Popularity": frame["track_popularity"].mean(),
        "Median Popularity": frame["track_popularity"].median(),
        "Mean Tempo": tempo_values.mean(),
        "Median Tempo": tempo_values.median(),
        "Mean Duration": frame["duration_ms"].mean(),
    }


def summarize_sensitivity(scenarios: Mapping[str, pd.DataFrame]) -> pd.DataFrame:
    """Tabel ringkasan semua skenario (``sensitivity_analysis.csv``)."""
    return pd.DataFrame(
        [_scenario_summary(frame, name) for name, frame in scenarios.items()]
    )


def summarize_sensitivity_by_genre(
    scenarios: Mapping[str, pd.DataFrame],
) -> pd.DataFrame:
    """Ringkasan per genre untuk setiap skenario (``sensitivity_by_genre.csv``)."""
    parts = []
    for name, frame in scenarios.items():
        part = frame.groupby("playlist_genre", as_index=False).agg(
            total_rows=("track_id", "size"),
            unique_tracks=("track_id", "nunique"),
            mean_popularity=("track_popularity", "mean"),
        )
        part["scenario"] = name
        parts.append(part)
    return pd.concat(parts, ignore_index=True)
