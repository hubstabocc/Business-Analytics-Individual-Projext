"""Step 1: read-only audit of the two approved Phase A inputs.

Prints and saves: shapes, key uniqueness, page coverage, date parsing,
depth distribution, rating grid, category agreement, missingness.
No estimation. No original results are read.
"""

import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import PANEL, PAGES, OUT, ensure_out, read_csv_safe, parse_chart_date

ensure_out()
lines = []


def p(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


p("=" * 78)
p("APPROVED INPUT AUDIT")
p("=" * 78)

mt = read_csv_safe(PAGES)
panel = read_csv_safe(PANEL)

p("\n--- mediatraffic_clean.csv ---")
p("shape:", mt.shape)
p("columns:", list(mt.columns))

mt["year_i"] = pd.to_numeric(mt["year"], errors="coerce").astype("Int64")
mt["week_i"] = pd.to_numeric(mt["week"], errors="coerce").astype("Int64")
mt["rank_i"] = pd.to_numeric(mt["rank"], errors="coerce")

p("year range:", mt["year_i"].min(), "to", mt["year_i"].max())
p("week range:", mt["week_i"].min(), "to", mt["week_i"].max())
p("n pages (year,week):", mt.groupby(["year_i", "week_i"]).ngroups)
p("n rows:", len(mt))

dup_pages = mt.groupby(["year_i", "week_i"]).size()
p("duplicate (year,week) page groups:", int((dup_pages > 1).sum()))

# pages per year
per_year = mt.groupby("year_i")["week_i"].nunique()
p("\npages per year (n distinct weeks):")
p(per_year.to_string())

# week continuity within year
p("\nweek continuity within year:")
issues = []
for y, grp in mt.groupby("year_i"):
    w = np.sort(grp["week_i"].dropna().unique())
    gaps = np.diff(w)
    missing = []
    if len(w):
        full = np.arange(w.min(), w.max() + 1)
        missing = [int(x) for x in full if x not in set(w)]
    p(f"  {y}: min={w.min()} max={w.max()} n={len(w)} missing_inside={missing[:10]}"
      f"{' ...' if len(missing) > 10 else ''}")
    if len(missing):
        issues.append((int(y), missing))
p("years with missing internal weeks:", len(issues))

# depth
depth = mt.groupby(["year_i", "week_i"])["rank_i"].max()
p("\ndepth distribution across pages:")
p(depth.value_counts().sort_index().to_string())
p("pages with depth not in {10,20,40}:", int((~depth.isin([10, 20, 40])).sum()))

# ranks per page (contiguity 1..depth)
rk = mt.groupby(["year_i", "week_i"])["rank_i"].agg(["min", "max", "size", "nunique"])
p("pages where min rank != 1:", int((rk["min"] != 1).sum()))
p("pages where max rank != size:", int((rk["max"] != rk["size"]).sum()))
p("pages where nunique != size:", int((rk["nunique"] != rk["size"]).sum()))

# dates
d = parse_chart_date(mt["chart_date"])
p("\nchart_date parse failures:", int(d.isna().sum()))
p("date min/max:", d.min(), d.max())
p("weekday distribution:")
p(d.dt.day_name().value_counts().to_string())

p("\n--- analysis_panel.csv ---")
p("shape:", panel.shape)
p("columns:", list(panel.columns))

panel["year_i"] = pd.to_numeric(panel["year"], errors="coerce").astype("Int64")
panel["week_i"] = pd.to_numeric(panel["week"], errors="coerce").astype("Int64")
panel["rank_i"] = pd.to_numeric(panel["rank"], errors="coerce")
panel["wu"] = pd.to_numeric(panel["weekly_units"], errors="coerce")
panel["rating_i"] = pd.to_numeric(panel["rating"], errors="coerce")
panel["woc"] = pd.to_numeric(panel["weeks_on_chart"], errors="coerce")

p("year range:", panel["year_i"].min(), "to", panel["year_i"].max())
p("n rows:", len(panel))
p("n unique (mt_artist, mt_album):", panel.groupby(["mt_artist", "mt_album"]).ngroups)
p("n unique pages:", panel.groupby(["year_i", "week_i"]).ngroups)

# duplicates
dup_entity_page = panel.groupby(["mt_artist", "mt_album", "year_i", "week_i"]).size()
p("duplicate (entity,page) groups:", int((dup_entity_page > 1).sum()))
if (dup_entity_page > 1).any():
    p("max rows in a duplicate entity-page group:", int(dup_entity_page.max()))

# panel pages vs chart pages
panel_pages = set(zip(panel["year_i"].astype(int), panel["week_i"].astype(int)))
mt_pages = set(zip(mt["year_i"].astype(int), mt["week_i"].astype(int)))
p("panel pages not in chart pages:", len(panel_pages - mt_pages))
p("chart pages with no panel rows:", len(mt_pages - panel_pages))

# missingness
p("\nweekly_units missing:", int(panel["wu"].isna().sum()))
p("weekly_units <= 0:", int((panel["wu"] <= 0).sum()))
p("weekly_units == 0:", int((panel["wu"] == 0).sum()))
p("units_status counts:")
p(panel["units_status"].astype("string").fillna("<NA>").value_counts().to_string())

p("\nrating missing:", int(panel["rating_i"].isna().sum()))
p("rating min/max:", panel["rating_i"].min(), panel["rating_i"].max())
# grid check
rat = panel["rating_i"].dropna()
offgrid = rat[(np.abs(rat * 10 - np.round(rat * 10)) > 1e-9)]
p("ratings off the 0.1 grid:", int(offgrid.shape[0]))
p("distinct off-grid values:", sorted(offgrid.unique().tolist())[:20])
between = rat[(rat > 5.7) & (rat < 5.8)]
p("ratings strictly between 5.7 and 5.8:", int(between.shape[0]))
p("distinct ratings count:", int(rat.nunique()))
p("rating value counts (head/tail):")
vc = rat.round(1).value_counts().sort_index()
p(vc.to_string())

# score_category agreement
def cat_fixed(r):
    if pd.isna(r):
        return pd.NA
    if r <= 5.7:
        return "low"
    if r <= 7.7:
        return "medium"
    return "high"

fixed = panel["rating_i"].map(cat_fixed).astype("string")
orig = panel["score_category"].astype("string")
mism = (fixed != orig) & ~(fixed.isna() & orig.isna())
p("\nscore_category mismatches vs fixed cutoffs:", int(mism.sum()))
if mism.any():
    p(panel.loc[mism, ["rating", "score_category"]].assign(fixed=fixed[mism]).drop_duplicates().head(30).to_string())
p("score_category distribution (rows):")
p(orig.fillna("<NA>").value_counts().to_string())
p("fixed distribution (rows):")
p(fixed.fillna("<NA>").value_counts().to_string())

# entity-level constancy of rating / reviewed
g = panel.groupby(["mt_artist", "mt_album"])
nun = g.agg(n_rating=("rating_i", "nunique"), n_reviewed=("reviewed", "nunique"))
p("\nentities with >1 distinct rating:", int((nun["n_rating"] > 1).sum()))
p("entities with >1 distinct reviewed date:", int((nun["n_reviewed"] > 1).sum()))

# weeks_on_chart at first appearance
panel_sorted = panel.sort_values(["mt_artist", "mt_album", "year_i", "week_i"], kind="mergesort")
first = panel_sorted.groupby(["mt_artist", "mt_album"], as_index=False).first()
p("\nweeks_on_chart at first appearance (value counts):")
p(first["woc"].value_counts().sort_index().head(15).to_string())
p("first-appearance woc > 1:", int((first["woc"] > 1).sum()))
p("first-appearance woc missing:", int(first["woc"].isna().sum()))

# is_new at first appearance
p("\nis_new at first appearance:")
p(first["is_new"].astype("string").fillna("<NA>").value_counts().to_string())

# rows per entity
rows_per = panel.groupby(["mt_artist", "mt_album"]).size()
p("\nrows per entity: min=%d median=%s max=%d" % (rows_per.min(), rows_per.median(), rows_per.max()))
p("entities with >=2 rows:", int((rows_per >= 2).sum()))
p("entities with >=4 rows:", int((rows_per >= 4).sum()))

# reviewed parse
rv = pd.to_datetime(panel["reviewed"].astype("string"), errors="coerce")
p("\nreviewed parse failures:", int(rv.isna().sum()))
p("reviewed range:", rv.min(), rv.max())

with open(os.path.join(OUT, "01_input_audit.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("\nwrote", os.path.join(OUT, "01_input_audit.txt"))
