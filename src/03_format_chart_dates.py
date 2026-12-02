# 03_format_chart_dates.py
#
# Reads:  data/derived/mediatraffic_albums_weekly.csv
# Writes: data/derived/mediatraffic_albums_weekly.csv (in place)
#
# Reformats chart_date from "July 26" to "July 26, 2023" by appending the year
# from the year column, matching the format of the `reviewed` variable in
# data/raw/reviews.csv ("%B %d, %Y", e.g. "July 29, 2023").
#
# Idempotent: rows whose chart_date already ends in ", YYYY" are left unchanged,
# so re-running the script never double-applies.

import re

import pandas as pd

PATH = "data/derived/mediatraffic_albums_weekly.csv"

df = pd.read_csv(PATH)

# Row counts before any operation (standing rule 2)
print(f"Rows before: {len(df)}")

already = df["chart_date"].astype(str).str.contains(r",\s*\d{4}$", regex=True)
print(f"Rows already formatted (unchanged): {int(already.sum())} "
      "(idempotency guard: chart_date already ends in ', YYYY')")

df["chart_date"] = df["chart_date"].astype(str) + ", " + df["year"].astype(str)

# --- Verification -----------------------------------------------------------
# 1. Row count unchanged
assert len(df) == 32840, f"row count changed: {len(df)}"

# 2. Every chart_date now matches the Pitchfork reviewed format "Month D, YYYY"
pat = re.compile(r"^(January|February|March|April|May|June|July|August|September|"
                 r"October|November|December)\s+\d{1,2},\s+\d{4}$")
bad = df.loc[~df["chart_date"].str.match(pat), ["chart_date", "year"]]
assert bad.empty, f"unexpected formats:\n{bad.head()}"

# 3. The year embedded in chart_date equals the year column
assert (df["chart_date"].str[-4:].astype(int) == df["year"].astype(int)).all()

# 4. Dates parse with the same format as Pitchfork's reviewed column
parsed = pd.to_datetime(df["chart_date"], format="%B %d, %Y", errors="coerce")
assert parsed.notna().all(), f"unparseable dates: {df.loc[parsed.isna(), 'chart_date'].head()}"

# --- Save -------------------------------------------------------------------
df.to_csv(PATH, index=False)
recheck = pd.read_csv(PATH)
assert len(recheck) == len(df) and recheck["chart_date"].equals(df["chart_date"])

print(f"Rows after:   {len(df)}")
print(f"chart_date examples: {df['chart_date'].iloc[0]!r}, {df['chart_date'].iloc[-1]!r}")
print(f"Parsed date range: {parsed.min().date()} -> {parsed.max().date()}")
print(f"All formats match Pitchfork's reviewed format ('%B %d, %Y'): OK")
print(f"Re-read matches in-memory result: OK")
print(f"Saved: {PATH}")
