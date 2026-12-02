"""Step 3: cross-validate analysis_panel.csv against mediatraffic_clean.csv.

Checks (approved inputs only):
  * every panel row's (entity, page) exists on the cleaned chart page
  * rank agrees
  * weekly_units agrees
  * entity strings agree (case-insensitive) with the chart strings
  * pages where a matched entity appears on the chart but is absent from the panel
    (panel completeness), using case-insensitive artist/album matching
  * weeks_on_chart_source distribution
  * depth timeline and entry-depth/era distribution

Writes outputs/03_consistency.txt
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


panel = read_csv_safe(PANEL)
mt = read_csv_safe(PAGES)

panel["year"] = pd.to_numeric(panel["year"], errors="coerce").astype(int)
panel["week"] = pd.to_numeric(panel["week"], errors="coerce").astype(int)
panel["rank"] = pd.to_numeric(panel["rank"], errors="coerce")
panel["wu"] = pd.to_numeric(panel["weekly_units"], errors="coerce")
panel["woc"] = pd.to_numeric(panel["weeks_on_chart"], errors="coerce")

mt["year"] = pd.to_numeric(mt["year"], errors="coerce").astype(int)
mt["week"] = pd.to_numeric(mt["week"], errors="coerce").astype(int)
mt["rank"] = pd.to_numeric(mt["rank"], errors="coerce")
mt["wu"] = pd.to_numeric(mt["weekly_units"], errors="coerce")

p("=" * 78)
p("PANEL vs CHART-PAGE CONSISTENCY")
p("=" * 78)

p("\npanel rows:", len(panel), "| chart rows:", len(mt))

# --- exact key match on normalized strings ---
def norm(s):
    return (s.astype("string").fillna("").str.strip().str.lower()
            .str.replace(r"\s+", " ", regex=True))

panel["a_norm"] = norm(panel["mt_artist"])
panel["b_norm"] = norm(panel["mt_album"])
mt["a_norm"] = norm(mt["artist"])
mt["b_norm"] = norm(mt["album"])

key = ["year", "week", "a_norm", "b_norm"]
mtk = mt[key + ["rank", "wu"]].rename(columns={"rank": "rank_mt", "wu": "wu_mt"})
dup = mtk.duplicated(subset=key, keep=False)
p("\nchart rows with duplicate (page, normalized artist/album) key:", int(dup.sum()))
if dup.any():
    p(mtk[dup].head(20).to_string(index=False))
mtk = mtk.drop_duplicates(subset=key)

m = panel.merge(mtk, on=key, how="left", indicator=True)
p("\npanel rows matched to a chart row:", int((m["_merge"] == "both").sum()), "/", len(m))
p("panel rows NOT matched to a chart row:", int((m["_merge"] == "left_only").sum()))
if (m["_merge"] == "left_only").any():
    p(m.loc[m["_merge"] == "left_only", ["year", "week", "mt_artist", "mt_album", "rank", "wu"]].head(40).to_string(index=False))

both = m[m["_merge"] == "both"]
p("\nrank mismatches among matched rows:", int((both["rank"] != both["rank_mt"]).sum()))
if (both["rank"] != both["rank_mt"]).any():
    p(both.loc[both["rank"] != both["rank_mt"], ["year", "week", "mt_artist", "mt_album", "rank", "rank_mt"]].head(30).to_string(index=False))

p("weekly_units mismatches among matched rows:",
  int(((both["wu"] - both["wu_mt"]).abs() > 1e-6).sum()))

# --- panel completeness: chart rows for matched entities that are absent from panel ---
# A "matched entity" is an entity in the panel. For each such entity, list the chart
# pages where the normalized name appears; compare with the panel's pages.
ent_pages_panel = panel.groupby(["a_norm", "b_norm"])[["year", "week"]].apply(
    lambda d: set(zip(d["year"], d["week"])))
ent_pages_mt = mt.groupby(["a_norm", "b_norm"])[["year", "week"]].apply(
    lambda d: set(zip(d["year"], d["week"])))
ents = set(ent_pages_panel.index)
missing_pairs = []
for e in ents:
    if e in ent_pages_mt.index:
        miss = ent_pages_mt[e] - ent_pages_panel[e]
        if miss:
            missing_pairs.append((e[0], e[1], sorted(miss)))
p("\nmatched entities:", len(ents))
p("entities with >=1 chart page absent from the panel:", len(missing_pairs))
p("total entity-page pairs on the chart but absent from the panel:",
  sum(len(x[2]) for x in missing_pairs))
for x in missing_pairs[:15]:
    p("  ", x[0], "|", x[1], "| missing pages:", x[2][:12])

# reverse: panel pages not on chart (already 0 from audit)
p("\npanel entity-page pairs:", len(panel))
p("chart entity-page pairs for the same entities:",
  sum(len(ent_pages_mt[e]) for e in ents if e in ent_pages_mt.index))

# --- weeks_on_chart_source ---
p("\nweeks_on_chart_source value counts:")
p(panel["weeks_on_chart_source"].astype("string").fillna("<NA>").value_counts().to_string())
p("\nweeks_on_chart by source (crosstab head):")
p(pd.crosstab(panel["weeks_on_chart_source"].astype("string"), panel["woc"]).iloc[:, :8].to_string())

# rows where woc imputed but not 1
imp = panel[panel["weeks_on_chart_source"].astype("string") == "imputed_new"]
p("\nimputed_new rows:", len(imp), "| of which woc != 1:", int((imp["woc"] != 1).sum()))

# --- depth timeline ---
pages = (mt.groupby(["year", "week"], as_index=False)
         .agg(depth=("rank", "max"), date=("chart_date", "first")))
pages["date"] = parse_chart_date(pages["date"])
pages = pages.sort_values(["year", "week"]).reset_index(drop=True)
pages["page_seq"] = np.arange(1, len(pages) + 1)

p("\ndepth by year (mode and range):")
for y, g in pages.groupby("year"):
    p(f"  {y}: depths={sorted(g['depth'].unique().tolist())} pages={len(g)}")

# depth changes
chg = pages[pages["depth"] != pages["depth"].shift()]
p("\npages where published depth changes:")
p(chg[["page_seq", "year", "week", "date", "depth"]].to_string(index=False))

# --- entry depth / era per entity ---
panel = panel.sort_values(["mt_artist", "mt_album", "year", "week"], kind="mergesort")
first = panel.groupby(["mt_artist", "mt_album"], as_index=False).first()
first = first.merge(pages[["year", "week", "depth", "page_seq"]], on=["year", "week"], how="left")
p("\nentry-page depth distribution (entities):")
p(first["depth"].value_counts().sort_index().to_string())
p("entities with missing entry depth:", int(first["depth"].isna().sum()))

# --- how many pages have depth 20 and when ---
p("\nnumber of entities by entry year:")
p(first.groupby("year").size().to_string())

with open(os.path.join(OUT, "03_consistency.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("\nwrote", os.path.join(OUT, "03_consistency.txt"))
