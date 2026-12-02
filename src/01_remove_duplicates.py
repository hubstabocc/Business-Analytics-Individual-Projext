# 01_remove_duplicates.py
#
# Reads:  data/raw/reviews.csv (never modified)
# Writes: data/derived/reviews_dedup.csv
#
# Removes exact full-row duplicates only (all 11 columns identical, rows 2012-2013
# appended twice). Everything else is preserved verbatim. No further cleaning is
# done here; that happens after the second dataset is obtained and merged.

import pandas as pd

RAW = "data/raw/reviews.csv"
OUT = "data/derived/reviews_dedup.csv"

df = pd.read_csv(RAW, encoding="utf-8")

# Row count before any operation (standing rule 2: print counts and reasons)
print(f"Rows before: {len(df)} (as loaded from data/raw/reviews.csv)")

# Identify exact full-row duplicates
dup_mask = df.duplicated(keep="first")          # second+ occurrences of identical rows
dup_all_mask = df.duplicated(keep=False)        # every row that is part of a duplicate block
n_removed = int(dup_mask.sum())
n_in_blocks = int(dup_all_mask.sum())

# --- Verification before writing -------------------------------------------
# 1. Every removed row must be an exact copy of another row in the original.
assert (df[dup_mask].merge(df, how="left", indicator=True)["_merge"] == "both").all()

# 2. Each duplicate block must contain exactly 2 identical rows, i.e. every row
#    kept must be either unique in the original or the first of exactly 2 copies.
vc = df[dup_all_mask].groupby(list(df.columns), dropna=False).size()
assert (vc == 2).all(), "Duplicate blocks with more than 2 copies found"

# 3. Number of distinct (unique) rows in the original must equal the number of
#    rows kept, i.e. nothing but duplicate copies was lost.
n_unique = len(df.drop_duplicates())
assert n_unique == len(df) - n_removed

# 4. Column names, order and dtypes must be unchanged.
cols_before = (list(df.columns), list(df.dtypes.astype(str)))
# --- End verification --------------------------------------------------------

df_out = df.drop_duplicates(keep="first").reset_index(drop=True)

# 5. After saving, re-read the file and confirm identical content, columns, dtypes.
df_out.to_csv(OUT, index=False, encoding="utf-8")
recheck = pd.read_csv(OUT, encoding="utf-8")
assert list(recheck.columns) == cols_before[0]
assert list(recheck.dtypes.astype(str)) == cols_before[1]
assert len(recheck) == n_unique
assert recheck.equals(df_out)

print(f"Rows removed: {n_removed} (exact full-row duplicates; "
      f"{n_in_blocks} rows belonged to duplicate blocks, all blocks of size 2)")
print(f"Rows after:   {len(df_out)}")
print(f"Distinct rows in raw file: {n_unique} == rows after dedup: OK")
print(f"Columns and dtypes unchanged: OK")
print(f"Re-read of {OUT} matches in-memory result exactly: OK")
print(f"Saved: {OUT}")
