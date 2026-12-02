# 05_prepare_mediatraffic.py
#
# Reads:  data/derived/mediatraffic_albums_weekly.csv
# Writes: data/derived/mediatraffic_clean.csv
#         results/mediatraffic_cleaning_report.csv
#
# Cleaning decisions agreed with the researcher (2026-11-26):
#   - Convert weekly_units_raw (dotted thousands, e.g. "1.007.000") to integer.
#   - KEEP 2004-2005 rows; the source has no unit figures there, so weekly_units
#     stays null and rank remains available (option B, for rank robustness).
#   - weeks_on_chart: fill 1 for is_new == 1 (first chart week is 1 by definition).
#   - Recover the 7 Eminem "wek NN" rows (typo for "week NN").
#   - Fix only anomalies that affect matched, non-2004-2005 rows:
#       * Billie Eilish - Happier Than Ever (orphan row)
#       * Harry Styles - Fine Line (orphan row)
#     Everything else is left as-is and flagged unresolved_anomaly.
#
# No rows are dropped. Every step prints rows before/after and the reason
# (standing rule 2). Original `flags` are preserved; new cleaning information
# goes in `cleaning_flags`, `weeks_on_chart_source` and `units_status`.

import re

import pandas as pd

RAW = "data/derived/mediatraffic_albums_weekly.csv"
OUT = "data/derived/mediatraffic_clean.csv"
REPORT = "results/mediatraffic_cleaning_report.csv"

UNIT_PATTERN = re.compile(r"^\d{1,3}(?:\.\d{3})+$")

# Manual splits for the two orphan rows that belong to matched entities.
# (raw album text as parsed -> correct artist, correct album)
MANUAL_SPLITS = [
    ("Harry Styles . Fine Line", "Harry Styles", "Fine Line"),
    ("Billie Eilish -Happier Than Ever", "Billie Eilish", "Happier Than Ever"),
]


def main() -> None:
    df = pd.read_csv(RAW)
    n0 = len(df)
    print(f"Rows loaded: {n0} (data/derived/mediatraffic_albums_weekly.csv)")

    steps: list[dict] = []

    def log(step: str, before: int, after: int, affected: int, reason: str) -> None:
        steps.append(
            {
                "step": step,
                "rows_before": before,
                "rows_after": after,
                "rows_affected": affected,
                "reason": reason,
            }
        )
        print(f"  {step}: rows {before} -> {after}; affected {affected}; {reason}")

    # ---------------------------------------------------------------- units
    raw = df["weekly_units_raw"]
    has_units = raw.notna()

    bad = raw[has_units].astype(str).loc[lambda s: ~s.str.match(UNIT_PATTERN)]
    assert bad.empty, f"unexpected unit formats:\n{bad.head()}"

    units = pd.Series(pd.NA, index=df.index, dtype="Int64")
    units.loc[has_units] = (
        raw[has_units].astype(str).str.replace(".", "", regex=False).astype("int64")
    )
    df["weekly_units"] = units
    df["units_status"] = "reported"
    df.loc[~has_units, "units_status"] = "not_in_source"

    assert df.loc[df["year"].isin([2004, 2005]), "weekly_units"].isna().all()
    assert df.loc[~df["year"].isin([2004, 2005]), "weekly_units"].notna().all()
    log(
        "units_converted",
        n0,
        len(df),
        int(has_units.sum()),
        "dotted-thousands -> int; 2004-2005 left null because source has no figures",
    )

    # ------------------------------------------------------- weeks_on_chart
    df["weeks_on_chart_source"] = "reported"

    new_mask = df["is_new"].eq(1) & df["weeks_on_chart"].isna()
    df.loc[new_mask, "weeks_on_chart"] = 1
    df.loc[new_mask, "weeks_on_chart_source"] = "imputed_new"
    log(
        "weeks_on_chart_imputed_new",
        n0,
        len(df),
        int(new_mask.sum()),
        "is_new == 1 means first chart week, so weeks_on_chart = 1",
    )

    wek_mask = df["flags"].fillna("").str.contains("weeks_on_chart_missing")
    recovered = (
        df.loc[wek_mask, "chart_history_raw"]
        .astype(str)
        .str.extract(r"(\d+)\s*$")[0]
        .astype("int64")
    )
    df.loc[wek_mask, "weeks_on_chart"] = recovered
    df.loc[wek_mask, "weeks_on_chart_source"] = "recovered_wek"

    # verify the recovered sequence is 13..19 in chronological order
    em = df.loc[wek_mask].copy()
    em["_date"] = pd.to_datetime(em["chart_date"], format="%B %d, %Y")
    em = em.sort_values("_date")
    assert em["weeks_on_chart"].tolist() == list(range(13, 20)), em[
        ["chart_date", "weeks_on_chart"]
    ]
    log(
        "weeks_on_chart_recovered_wek",
        n0,
        len(df),
        int(wek_mask.sum()),
        "Eminem Curtain Call rows: trailing 'wek NN' (typo) parsed as weeks on chart 13-19",
    )

    assert df["weeks_on_chart"].isna().sum() == 0, "weeks_on_chart still has nulls"
    df["weeks_on_chart"] = df["weeks_on_chart"].astype("int64")

    # ------------------------------------------------------- manual splits
    df["cleaning_flags"] = ""
    fixed_mask = pd.Series(False, index=df.index)

    for old_album, artist, album in MANUAL_SPLITS:
        mask = (
            df["flags"].fillna("").str.contains("no_dash_separator")
            & df["album"].eq(old_album)
        )
        assert mask.sum() == 1, f"expected 1 row for {old_album!r}, got {mask.sum()}"
        df.loc[mask, "artist"] = artist
        df.loc[mask, "album"] = album
        fixed_mask |= mask
        log(
            "manual_split",
            n0,
            len(df),
            1,
            f"{old_album!r} -> artist={artist!r}, album={album!r}",
        )

    # --------------------------------------------------- unresolved anomalies
    anomaly_mask = df["flags"].fillna("").str.contains(
        "ambiguous_dash|no_dash_separator|weeks_on_chart_missing|artist_missing"
    )
    unresolved_mask = anomaly_mask & ~fixed_mask & ~wek_mask
    log(
        "unresolved_anomalies_retained",
        n0,
        len(df),
        int(unresolved_mask.sum()),
        "not matched or 2004-2005; left as-is and flagged unresolved_anomaly",
    )

    # ----------------------------------------------------- cleaning flags
    df.loc[new_mask, "cleaning_flags"] = _add_flag(
        df.loc[new_mask, "cleaning_flags"], "weeks_on_chart_imputed_new"
    )
    df.loc[wek_mask, "cleaning_flags"] = _add_flag(
        df.loc[wek_mask, "cleaning_flags"], "weeks_on_chart_recovered_wek"
    )
    df.loc[fixed_mask, "cleaning_flags"] = _add_flag(
        df.loc[fixed_mask, "cleaning_flags"], "manual_split"
    )
    df.loc[unresolved_mask, "cleaning_flags"] = _add_flag(
        df.loc[unresolved_mask, "cleaning_flags"], "unresolved_anomaly"
    )

    # --------------------------------------------------------- assertions
    assert len(df) == n0, f"row count changed: {len(df)} != {n0}"
    assert df["weeks_on_chart"].notna().all()
    assert df["weekly_units"].notna().sum() == 28640
    assert (df.loc[df["is_new"].eq(1), "weeks_on_chart"] == 1).all()

    dup = df.duplicated(subset=["chart_date", "artist", "album"], keep=False)
    assert not dup.any(), (
        "duplicate (chart_date, artist, album) rows after cleaning:\n"
        f"{df.loc[dup, ['chart_date', 'artist', 'album']].head(20)}"
    )

    parsed = pd.to_datetime(df["chart_date"], format="%B %d, %Y", errors="coerce")
    assert parsed.notna().all(), "unparseable chart_date values"

    # ------------------------------------------------------------- save
    df.to_csv(OUT, index=False)
    pd.DataFrame(steps).to_csv(REPORT, index=False)

    print(f"\nRows after cleaning: {len(df)} (unchanged)")
    print(f"Units reported: {int(df['weekly_units'].notna().sum())} | "
          f"units not in source: {int(df['weekly_units'].isna().sum())} "
          "(all 2004-2005)")
    print(f"weeks_on_chart nulls: {int(df['weeks_on_chart'].isna().sum())}")
    print(f"Empty artist rows retained: "
          f"{int((df['artist'].isna() | df['artist'].astype(str).str.strip().eq('')).sum())} "
          "(unresolved, unmatched)")
    print(f"Saved: {OUT}")
    print(f"Saved: {REPORT}")


def _add_flag(series: pd.Series, flag: str) -> pd.Series:
    """Append a flag to a '; '-joined string series, avoiding duplicates."""
    return series.apply(lambda x: flag if not x else (x if flag in x.split("; ") else f"{x}; {flag}"))


if __name__ == "__main__":
    main()
