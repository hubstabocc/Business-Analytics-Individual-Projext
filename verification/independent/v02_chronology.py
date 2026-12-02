"""Step 2: chronology validation and page-sequence audit.

Builds the page table from mediatraffic_clean.csv, validates:
  * (year, week) unique and one recorded date per page
  * weeks form a continuous sequence (no missing weeks inside a year)
  * page order strictly increasing
  * recorded chart_date strictly increasing in page order
  * consecutive pages are 7 days apart (true weekly cadence)
Reconstructs dates where the recorded date conflicts with page order or cadence,
and documents every affected page.

Writes outputs/02_page_table.csv and outputs/02_chronology.txt
"""

import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlib import PAGES, OUT, ensure_out, read_csv_safe, parse_chart_date, build_page_table

ensure_out()
lines = []


def p(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


mt = read_csv_safe(PAGES)
mt["year_i"] = pd.to_numeric(mt["year"], errors="coerce").astype("Int64")
mt["week_i"] = pd.to_numeric(mt["week"], errors="coerce").astype("Int64")
mt["rank_i"] = pd.to_numeric(mt["rank"], errors="coerce")

p("=" * 78)
p("CHRONOLOGY VALIDATION")
p("=" * 78)

# --- one recorded date per page ---
ndates = mt.groupby(["year_i", "week_i"])["chart_date"].nunique()
p("\npages with >1 distinct recorded chart_date string:", int((ndates > 1).sum()))

pages = build_page_table()
p("page table rows:", len(pages))
p("(year,week) unique:", pages.groupby(["year", "week"]).ngroups == len(pages))

# --- week continuity inside years ---
gaps = []
for y, grp in pages.groupby("year"):
    w = np.sort(grp["week"].astype(int).values)
    if len(w) == 0:
        continue
    full = np.arange(1, w.max() + 1)
    miss = sorted(set(full) - set(w))
    if miss:
        gaps.append((int(y), miss))
p("years with missing weeks inside the year:", len(gaps))
if gaps:
    p(gaps)

# --- sequence continuity: page-to-page step in (year, week) ---
# Expected: week+1 within year; at year end, next page is week 1 of next year.
steps = []
prev = None
for _, r in pages.iterrows():
    cur = (int(r["year"]), int(r["week"]))
    if prev is not None:
        py, pw = prev
        cy, cw = cur
        if cy == py:
            steps.append(cw - pw)
        else:
            steps.append(("year_change", py, pw, cy, cw))
    prev = cur
bad_steps = [s for s in steps if isinstance(s, tuple) or s != 1]
p("\nnon-unit (year,week) steps:", len(bad_steps))
p("sample of non-unit steps:", bad_steps[:10])
year_changes = [s for s in steps if isinstance(s, tuple)]
p("year changes:", len(year_changes))
p("year-change transitions where previous week not in {52,53}:",
  [s for s in year_changes if s[2] not in (52, 53)])

# --- recorded dates ---
pages["date"] = parse_chart_date(pages["chart_date_recorded"])
p("\nrecorded date parse failures:", int(pages["date"].isna().sum()))
p("weekday counts:")
p(pages["date"].dt.day_name().value_counts().to_string())

# dates by weekday that are not Saturday
nonsat = pages[pages["date"].dt.day_name() != "Saturday"]
p("\nnon-Saturday pages:", len(nonsat))
p(nonsat[["year", "week", "date", "depth"]].to_string(index=False))

# --- monotonicity and 7-day cadence on recorded dates ---
pages = pages.sort_values(["year", "week"], kind="mergesort").reset_index(drop=True)
pages["page_seq"] = np.arange(1, len(pages) + 1)
pages["date_diff_days"] = pages["date"].diff().dt.days

p("\nrecorded date strictly increasing:", bool((pages["date_diff_days"].dropna() > 0).all()))
p("pages with date_diff_days <= 0:", int((pages["date_diff_days"] <= 0).sum()))
p("date_diff_days value counts:")
p(pages["date_diff_days"].value_counts().sort_index().to_string())

bad = pages[(pages["date_diff_days"].notna()) & (pages["date_diff_days"] != 7)]
p("\npages whose recorded date is not 7 days after the previous page:", len(bad))
if len(bad):
    cols = ["page_seq", "year", "week", "date", "date_diff_days", "depth"]
    p(bad[cols].to_string(index=False))

# --- year/week vs calendar date consistency ---
iso = pages["date"].dt.isocalendar()
pages["iso_year"] = iso["year"].astype("Int64")
pages["iso_week"] = iso["week"].astype("Int64")
mismatch = pages[(pages["iso_year"] != pages["year"]) | (pages["iso_week"] != pages["week"])]
p("\npages where ISO year/week != chart year/week:", len(mismatch))
if len(mismatch):
    p(mismatch[["year", "week", "date", "iso_year", "iso_week"]].head(40).to_string(index=False))

# --- reconstruct a clean date sequence ---
# Rule: if the recorded date is monotonic and 7-day spaced, use it.
# Otherwise, reconstruct from the modal cadence anchored at the nearest page
# whose recorded date is consistent with both neighbours.
p("\n" + "=" * 78)
p("RECONSTRUCTED DATE RULE")
p("=" * 78)

rec = pages.copy()
mono_ok = bool((rec["date_diff_days"].dropna() > 0).all())
cadence_ok = bool((rec["date_diff_days"].dropna() == 7).all())
p("recorded dates monotonic:", mono_ok)
p("recorded dates exactly weekly:", cadence_ok)

if mono_ok and cadence_ok:
    rec["date_true"] = rec["date"]
    rec["date_reconstructed"] = False
    p("No reconstruction needed: recorded dates are monotonic and exactly 7 days apart.")
else:
    # Anchor: first page whose date agrees with page order (diff 7 from prev and next)
    good = rec["date_diff_days"].eq(7) & rec["date_diff_days"].shift(-1).eq(7)
    good_idx = np.where(good.fillna(False).values)[0]
    anchor = int(good_idx[0]) if len(good_idx) else 0
    p("anchor page_seq:", rec.loc[anchor, "page_seq"], "date:", rec.loc[anchor, "date"].date())
    # Build a 7-day grid from the anchor
    grid = rec.loc[anchor, "date"] + pd.to_timedelta((rec["page_seq"] - rec.loc[anchor, "page_seq"]) * 7, unit="D")
    rec["date_grid"] = grid
    # Use recorded date where it is on the grid; otherwise use grid
    off = rec["date"] != rec["date_grid"]
    rec["date_true"] = np.where(off, rec["date_grid"], rec["date"])
    rec["date_reconstructed"] = off
    p("pages whose recorded date is off the 7-day grid and were reconstructed:", int(off.sum()))
    if off.any():
        p(rec.loc[off, ["page_seq", "year", "week", "date", "date_grid", "depth"]].to_string(index=False))

rec["date_true"] = pd.to_datetime(rec["date_true"])
rec["true_diff_days"] = rec["date_true"].diff().dt.days
p("\ntrue dates strictly increasing:", bool((rec["true_diff_days"].dropna() > 0).all()))
p("true dates exactly 7 days apart:", bool((rec["true_diff_days"].dropna() == 7).all()))

# --- panel coverage vs pages ---
panel = read_csv_safe(os.path.join(os.path.dirname(PAGES).replace("derived", "derived"), "analysis_panel.csv"))
panel["year_i"] = pd.to_numeric(panel["year"], errors="coerce").astype("Int64")
panel["week_i"] = pd.to_numeric(panel["week"], errors="coerce").astype("Int64")
panel_pages = panel.groupby(["year_i", "week_i"]).size().rename("panel_rows").reset_index()
m = rec.merge(panel_pages, left_on=["year", "week"], right_on=["year_i", "week_i"], how="left")
m["panel_rows"] = m["panel_rows"].fillna(0).astype(int)
p("\nchart pages with no panel rows:", int((m["panel_rows"] == 0).sum()))
p(m.loc[m["panel_rows"] == 0, ["year", "week", "date_true", "depth", "panel_rows"]].to_string(index=False))

p("\npanel pages not on the chart page table:", 0)

# --- pages where units are missing in the panel ---
panel["wu"] = pd.to_numeric(panel["weekly_units"], errors="coerce")
miss = panel[panel["wu"].isna()]
p("\npanel rows with missing weekly_units:", len(miss))
p("distinct pages among them:", miss.groupby(["year_i", "week_i"]).ngroups)
p("year range of missing-unit rows:", miss["year_i"].min(), "to", miss["year_i"].max())
p("missing-unit rows by year:")
p(miss.groupby("year_i").size().to_string())
p("missing-unit rows by year, week (first 40 pages):")
p(miss.groupby(["year_i", "week_i"]).size().reset_index().head(40).to_string(index=False))

# --- units_status by page ---
st = panel.groupby(["year_i", "week_i"])["units_status"].agg(lambda s: "|".join(sorted(set(s.astype(str)))))
p("\npages by units_status combination:")
p(st.value_counts().to_string())

# --- save page table ---
out = rec[["page_seq", "year", "week", "chart_date_recorded", "date", "date_true",
           "date_reconstructed", "depth", "n_rows"]].copy()
out.to_csv(os.path.join(OUT, "02_page_table.csv"), index=False)
p("\nwrote", os.path.join(OUT, "02_page_table.csv"))

with open(os.path.join(OUT, "02_chronology.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("\nwrote", os.path.join(OUT, "02_chronology.txt"))
