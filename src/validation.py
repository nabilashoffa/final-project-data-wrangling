"""Modul validasi kualitas data proyek Spotify Genre Data Wrangling (Task D).

Berisi tujuh pemeriksaan otomatis PASS/FAIL (VAL_01 - VAL_07), perhitungan
tujuh indikator kualitas Before-After, serta pencatatan environment dan
pengecekan keberadaan file output (D3), sesuai notebook 04.

Dimensi yang dicakup: completeness, uniqueness, validity, consistency, dan
integritas identifier/kunci komposit. Pemeriksaan referensial antar-tabel
tidak diterapkan secara formal pada Task D; yang ada adalah VAL_04 (identifier
dan kunci komposit 3 kolom) dan VAL_06 (jumlah baris sama dengan raw).

Catatan: pengulangan pasangan ``track_id + playlist_id`` (582 baris ekstra)
sengaja dipertahankan, sehingga indikator keunikan pasangan 2 kolom tidak
diharapkan 100%. Keunikan yang diuji pada VAL_04 adalah kunci komposit
3 kolom (``track_id``, ``playlist_id``, ``playlist_subgenre``).
"""

from __future__ import annotations

import importlib
import platform
import sys
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd

try:  # dipakai sebagai package: ``from src import validation``
    from .cleaning import (
        AUDIO_UNIT_FEATURES,
        COMPOSITE_KEY,
        METADATA_COLUMNS,
        PAIR_KEY,
        get_flag_columns,
    )
except ImportError:  # dipakai sebagai modul biasa: ``import validation``
    from cleaning import (
        AUDIO_UNIT_FEATURES,
        COMPOSITE_KEY,
        METADATA_COLUMNS,
        PAIR_KEY,
        get_flag_columns,
    )

# ---------------------------------------------------------------------------
# Konstanta aturan validasi (notebook 04)
# ---------------------------------------------------------------------------

ID_PATTERN = r"^[A-Za-z0-9]{22}$"
DATE_FULL_PATTERN = r"\d{4}-\d{2}-\d{2}"

REQUIRED_COLUMNS = [
    "track_id", "track_name", "track_artist", "track_popularity",
    "track_album_id", "track_album_name", "track_album_release_date",
    "playlist_name", "playlist_id", "playlist_genre", "playlist_subgenre",
    "danceability", "energy", "key", "loudness", "mode",
    "speechiness", "acousticness", "instrumentalness",
    "liveness", "valence", "tempo", "duration_ms",
    "is_metadata_missing", "potential_duplicate_track",
    "tempo_original", "invalid_audio_record", "tempo_for_analysis",
    "popularity_zero", "release_year", "release_date_precision",
]

QUALITY_INDICATOR_LABELS = [
    ("Completeness", "1. Kelengkapan Sel (Cell Completeness)"),
    ("Completeness", "2. Kelengkapan Baris (Row Completeness)"),
    ("Uniqueness", "3. Keunikan Baris Eksak (Exact Row Uniqueness)"),
    ("Uniqueness", "4. Keunikan Pasangan Track-Playlist (2-column pair)"),
    ("Validity", "5. Validitas Aturan Domain (Domain Validity)"),
    ("Consistency", "6. Konsistensi Format Tanggal (YYYY-MM-DD)"),
    ("Consistency", "7. Konsistensi Atribut Playlist (Playlist Consistency)"),
]


# ---------------------------------------------------------------------------
# D1 - Tujuh pemeriksaan otomatis (VAL_01 - VAL_07)
# Setiap fungsi mengembalikan bool: True = aturan terpenuhi (PASS).
# ---------------------------------------------------------------------------

def _is_category(series: pd.Series) -> bool:
    """True bila dtype series adalah category."""
    return isinstance(series.dtype, pd.CategoricalDtype)


def check_required_columns(
    df: pd.DataFrame,
    required_columns: Iterable[str] = REQUIRED_COLUMNS,
) -> bool:
    """VAL_01: kolom sumber dan variabel turunan utama tersedia."""
    return set(required_columns).issubset(df.columns)


def check_data_types(df: pd.DataFrame) -> bool:
    """VAL_02: ``release_year`` numerik, ``key``/``mode`` category, flag boolean."""
    return bool(
        pd.api.types.is_numeric_dtype(df["track_popularity"])
        and pd.api.types.is_numeric_dtype(df["release_year"])
        and _is_category(df["key"])
        and _is_category(df["mode"])
        and all(pd.api.types.is_bool_dtype(df[c]) for c in get_flag_columns(df))
    )


def check_domain_constraints(df: pd.DataFrame) -> bool:
    """VAL_03: audio 0-1, popularity 0-100, key 0-11, mode 0/1, tempo analisis > 0, durasi > 0."""
    tempo_valid = df["tempo_for_analysis"].dropna()
    return bool(
        ((df[AUDIO_UNIT_FEATURES] >= 0) & (df[AUDIO_UNIT_FEATURES] <= 1)).all().all()
        and df["track_popularity"].between(0, 100).all()
        and df["key"].astype("int64").between(0, 11).all()
        and df["mode"].astype("int64").isin([0, 1]).all()
        and (tempo_valid > 0).all()
        and (df["duration_ms"] > 0).all()
    )


def check_identifiers_and_composite_key(df: pd.DataFrame) -> bool:
    """VAL_04: 0 duplikat eksak, ID 22 karakter alfanumerik, 0 duplikat kunci 3 kolom."""
    return bool(
        df.duplicated().sum() == 0
        and df["track_id"].astype(str).str.match(ID_PATTERN).all()
        and df["track_album_id"].astype(str).str.match(ID_PATTERN).all()
        and df["playlist_id"].astype(str).str.match(ID_PATTERN).all()
        and df.duplicated(subset=COMPOSITE_KEY).sum() == 0
    )


def check_derived_variable_consistency(df: pd.DataFrame) -> bool:
    """VAL_05: ``tempo_original``, flag tempo, ``tempo_for_analysis`` dan ``release_year`` konsisten."""
    expected_invalid_tempo = df["tempo"].le(0)
    expected_release_year = pd.to_numeric(
        df["track_album_release_date"].astype("string").str.slice(0, 4),
        errors="coerce",
    )
    release_match = (
        df["release_year"].fillna(-999).astype("int64").to_numpy()
        == expected_release_year.fillna(-999).astype("int64").to_numpy()
    )
    return bool(
        (df["tempo_original"] == df["tempo"]).all()
        and df["invalid_audio_record"].equals(expected_invalid_tempo.astype(bool))
        and df["tempo_for_analysis"].isna().equals(expected_invalid_tempo.astype(bool))
        and release_match.all()
    )


def check_structure_and_metadata(df: pd.DataFrame, raw_df: pd.DataFrame) -> bool:
    """VAL_06: jumlah baris sama dengan raw dan metadata tanpa NaN dengan flag sesuai raw."""
    cols = list(METADATA_COLUMNS)
    return bool(
        len(df) == len(raw_df)
        and df[cols].isna().sum().sum() == 0
        and df["is_metadata_missing"].sum() == raw_df[cols].isna().any(axis=1).sum()
    )


def check_quality_flags(df: pd.DataFrame) -> bool:
    """VAL_07: flag outlier boolean; ``popularity_zero`` dan ``invalid_audio_record`` konsisten."""
    outlier_cols = [c for c in df.columns if c.endswith("_outlier")]
    return bool(
        all(pd.api.types.is_bool_dtype(df[c]) for c in outlier_cols)
        and df["popularity_zero"].equals(df["track_popularity"].eq(0))
        and df["invalid_audio_record"].equals(df["tempo"].le(0))
        and pd.api.types.is_bool_dtype(df["potential_duplicate_track"])
    )


def run_validation_checks(
    processed_df: pd.DataFrame,
    raw_df: pd.DataFrame,
) -> pd.DataFrame:
    """Jalankan VAL_01 - VAL_07 dan kembalikan tabel hasil (``validation_results.csv``).

    Kolom: ``check_id``, ``kategori_validasi``, ``kondisi_terpenuhi``,
    ``deskripsi_aturan``, ``status`` (PASS/FAIL).
    ``processed_df`` harus sudah memiliki ``key``/``mode`` bertipe category
    (pulihkan setelah ``read_csv``). ``raw_df`` dipakai oleh VAL_06.
    """
    checks = [
        ("VAL_01", "Required Columns Exist",
         check_required_columns(processed_df),
         "Kolom sumber dan variabel turunan utama tersedia."),
        ("VAL_02", "Data Types Correct",
         check_data_types(processed_df),
         "release_year numerik; key/mode category; seluruh flag boolean."),
        ("VAL_03", "Domain Constraints Satisfied",
         check_domain_constraints(processed_df),
         "Audio 0–1; popularity 0–100; key 0–11; mode 0/1; "
         "tempo analisis positif; durasi positif."),
        ("VAL_04", "Identifiers & Composite Key Valid",
         check_identifiers_and_composite_key(processed_df),
         "ID track, album, playlist 22 karakter; 0 duplikat eksak dan "
         "0 duplikat kunci 3 kolom."),
        ("VAL_05", "Derived Variables Internally Consistent",
         check_derived_variable_consistency(processed_df),
         "tempo_original sesuai tempo; tempo=0 ditandai dan menjadi NaN hanya "
         "pada tempo_for_analysis; release_year konsisten."),
        ("VAL_06", "Structure & Metadata Completeness Preserved",
         check_structure_and_metadata(processed_df, raw_df),
         "Jumlah baris sama dengan raw; metadata utama diisi placeholder dan ditandai."),
        ("VAL_07", "Quality Flags Consistent",
         check_quality_flags(processed_df),
         "Flag outlier bertipe boolean dan popularity_zero konsisten dengan "
         "nilai popularity."),
    ]
    results = pd.DataFrame(
        checks,
        columns=["check_id", "kategori_validasi", "kondisi_terpenuhi", "deskripsi_aturan"],
    )
    results["status"] = np.where(results["kondisi_terpenuhi"], "PASS", "FAIL")
    return results


# ---------------------------------------------------------------------------
# D2 - Tujuh indikator kualitas Before vs After
# ---------------------------------------------------------------------------

def playlist_consistency_score(frame: pd.DataFrame) -> float:
    """Skor (%) playlist yang namanya, genre, dan subgenre-nya masing-masing tunggal."""
    attrs = frame.groupby("playlist_id")[
        ["playlist_name", "playlist_genre", "playlist_subgenre"]
    ].nunique()
    inconsistent = (attrs > 1).any(axis=1).sum()
    return 100 * (1 - inconsistent / frame["playlist_id"].nunique())


def _domain_invalid_mask(frame: pd.DataFrame, tempo_column: str) -> pd.Series:
    """Baris yang melanggar aturan domain (tempo dinilai dari ``tempo_column``)."""
    return (
        ((frame[AUDIO_UNIT_FEATURES] < 0) | (frame[AUDIO_UNIT_FEATURES] > 1)).any(axis=1)
        | ~frame["track_popularity"].between(0, 100)
        | ~frame["key"].isin(range(12))
        | ~frame["mode"].isin([0, 1])
        | (frame[tempo_column].notna() & frame[tempo_column].le(0))
        | frame["duration_ms"].le(0)
    )


def _quality_scores(
    frame: pd.DataFrame,
    core_columns: list,
    tempo_column: str,
) -> list:
    """Tujuh skor indikator (%) untuk satu dataset, urutan sesuai label indikator."""
    n = len(frame)
    core = frame[core_columns]
    return [
        100 * (1 - core.isna().sum().sum() / (core.shape[0] * core.shape[1])),
        100 * (1 - core.isna().any(axis=1).sum() / n),
        100 * (1 - core.duplicated().sum() / n),
        100 * (1 - core.duplicated(PAIR_KEY).sum() / n),
        100 * (1 - _domain_invalid_mask(frame, tempo_column).sum() / n),
        100 * frame["track_album_release_date"].astype("string")
        .str.fullmatch(DATE_FULL_PATTERN).sum() / n,
        playlist_consistency_score(frame),
    ]


def calculate_quality_indicators(
    raw_df: pd.DataFrame,
    processed_df: pd.DataFrame,
) -> pd.DataFrame:
    """Bandingkan 7 indikator kualitas raw (before) vs processed (after).

    Definisi sama dengan Task B. Indikator "After" dihitung pada 23 kolom asli
    dataset processed; validitas tempo memakai ``tempo_for_analysis``. Hasil
    dibulatkan 4 desimal (``quality_comparison.csv``).
    """
    core_columns = raw_df.columns.tolist()
    before = _quality_scores(raw_df, core_columns, tempo_column="tempo")
    after = _quality_scores(processed_df, core_columns, tempo_column="tempo_for_analysis")
    comparison = pd.DataFrame(
        QUALITY_INDICATOR_LABELS, columns=["dimensi", "indikator"]
    )
    comparison["before_persen"] = before
    comparison["after_persen"] = after
    comparison["before_persen"] = comparison["before_persen"].round(4)
    comparison["after_persen"] = comparison["after_persen"].round(4)
    comparison["perubahan_persen"] = (
        comparison["after_persen"] - comparison["before_persen"]
    ).round(4)
    return comparison


# ---------------------------------------------------------------------------
# D3 - Reproducible pipeline: environment dan file output
# ---------------------------------------------------------------------------

def get_environment_info() -> pd.DataFrame:
    """Catat versi OS, Python, dan library utama (``environment_info.csv``)."""
    versions = [
        ("Operating System", platform.system() + " " + platform.release()),
        ("Python Version", sys.version.split()[0]),
    ]
    for label, module_name in [
        ("pandas", "pandas"),
        ("numpy", "numpy"),
        ("matplotlib", "matplotlib"),
        ("seaborn", "seaborn"),
        ("scikit-learn", "sklearn"),
    ]:
        try:
            version = importlib.import_module(module_name).__version__
        except ImportError:
            version = "tidak terpasang"
        versions.append((label, version))
    return pd.DataFrame(versions, columns=["komponen", "versi"])


def check_pipeline_files(paths: Iterable[Path], root: Path | None = None) -> pd.DataFrame:
    """Cek keberadaan dan ukuran (KB) file output pipeline.

    ``paths`` adalah daftar file yang diperiksa; ``root`` (opsional) dipakai
    untuk menampilkan path relatif.
    """
    rows = []
    for path in map(Path, paths):
        try:
            shown = str(path.relative_to(root)) if root is not None else str(path)
        except ValueError:
            shown = str(path)
        exists = path.is_file()
        rows.append({
            "relative_path": shown,
            "status_file": "TERSEDIA" if exists else "BELUM ADA",
            "ukuran_kb": round(path.stat().st_size / 1024, 2) if exists else 0,
        })
    return pd.DataFrame(rows)
