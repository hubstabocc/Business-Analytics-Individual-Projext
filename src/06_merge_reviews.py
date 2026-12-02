# 06_merge_reviews.py
#
# Reads:  data/derived/mediatraffic_clean.csv
#         data/derived/reviews_dedup.csv
# Writes: data/derived/analysis_panel.csv
#         results/merge_report.csv
#
# Implements the agreed matching spec (notes/matching-spec.md) on the cleaned
# MediaTraffic file, then produces one row per (chart week x selected review).
#
# Matching rules, applied in priority order (each review claims at most one
# entity, each entity is claimed by at most one review; ties -> most chart
# weeks):
#   1. exact   - normalized titles equal
#   2. symbol  - whole-title symbol aliases (divide, multiply, plus, minus/
#                subtract, equals)
#   3. number  - whole-title spelled numbers 0-100, 1000, years 1500-1999
#   4. suffix  - parenthesized edition markers only (deluxe/expanded/special/
#                remaster/anniversary/limited/collectors/bonus track)
#
# Multi-review pairs (same artist+album reviewed twice, usually a reissue) are
# resolved by the review closest to the album's MediaTraffic chart span; ties
# go to the earlier review. No multi-review pair currently matches, so this is
# implemented but inert.
#
# score_category is computed from the matched reviews' ratings:
#   low    rating <= q25
#   medium q25 < rating <= q75
#   high   rating > q75
# If either extreme has <100 reviews, tertiles are used instead.
#
# Chronology. The recorded chart_date is not a reliable ordering: seven year-end
# pages are dated into early January of the same year, so their recorded date is
# earlier than the preceding page. The authoritative weekly order is (year, week),
# built across all pages of mediatraffic_clean.csv. One row per page gives
# page_seq (1-based), the published chart depth, and a reconstructed true date:
#   - recorded dates are used where they agree with page order;
#   - a page whose recorded date goes backwards is reconstructed as
#     next_page_recorded_date - 7 days (the year-end pages are each followed by a
#     correctly dated new-year page), so all true dates are 7 days apart.
#   chart_date_true is the reconstructed date; chart_week_index is defined as
#   page_seq, not as the rank of the recorded date.
#
# relative_week = chart_week_index - review_week_index, where week 0 is the
# chart page whose [chart_date_true - 6 days, chart_date_true] window contains
# the review date. If no page contains the review date, the nearest page is used
# and week0_rule = "nearest". days_since_review uses chart_date_true.
#
# No pre/post window is applied here. No causal or statistical claims.

import re
import unicodedata

import numpy as np
import pandas as pd

MT = "data/derived/mediatraffic_clean.csv"
RV = "data/derived/reviews_dedup.csv"
OUT = "data/derived/analysis_panel.csv"
REPORT = "results/merge_report.csv"

# --------------------------------------------------------------- normalization


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def norm_artist(s: str) -> str:
    s = norm(s)
    return re.sub(r"^the ", "", s) if s.startswith("the ") else s


# --------------------------------------------------------------- symbol aliases

SYNONYMS = {
    "\u00f7": {"divide"},
    "\u00d7": {"multiply"},
    "+": {"plus"},
    "-": {"minus", "subtract"},
    "\u2212": {"minus", "subtract"},
    "=": {"equals"},
}


def symbol_variants(t: str) -> set[str]:
    outs = {t}
    changed = True
    while changed:
        changed = False
        for cur in list(outs):
            toks = cur.split()
            for i, tok in enumerate(toks):
                if tok in SYNONYMS:
                    for syn in SYNONYMS[tok]:
                        new = " ".join(toks[:i] + [syn] + toks[i + 1:])
                        if new not in outs:
                            outs.add(new)
                            changed = True
    return outs


# --------------------------------------------------------------- number aliases

UNITS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight",
         "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen",
         "sixteen", "seventeen", "eighteen", "nineteen"]
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
        "seventy": 70, "eighty": 80, "ninety": 90}


def simple_number(toks: list[str]) -> int | None:
    total, seen = 0, False
    for tok in toks:
        if tok in UNITS[1:10]:
            if total % 10 != 0:
                return None
            total += UNITS.index(tok)
            seen = True
        elif tok in TENS:
            if total % 100 != 0:
                return None
            total += TENS[tok]
            seen = True
        elif tok == "hundred":
            if not seen or total % 100 != 0 or total >= 1000:
                return None
            total *= 100
            seen = True
        elif tok == "thousand":
            if not seen or total >= 1000:
                return None
            total *= 1000
            seen = True
        else:
            return None
    return total if seen else None


def spell_to_num(toks: list[str]) -> int | None:
    n = simple_number(toks)
    if n is not None:
        return n
    if len(toks) >= 2 and toks[0] in UNITS[13:20]:
        cent = UNITS.index(toks[0])
        rest = toks[1:]
        if len(rest) == 1 and rest[0] in TENS:
            return cent * 100 + TENS[rest[0]]
        if len(rest) == 1 and rest[0] in UNITS[1:10]:
            return cent * 100 + UNITS.index(rest[0])
        if len(rest) == 2 and rest[0] in TENS and rest[1] in UNITS[1:10]:
            return cent * 100 + TENS[rest[0]] + UNITS.index(rest[1])
        if len(rest) == 1 and rest[0] == "hundred":
            return cent * 100
    return None


YEAR_WORDS: dict[str, str] = {}
for _y in range(1500, 2000):
    _cent, _rest = divmod(_y, 100)
    if _rest == 0:
        _ws = [UNITS[_cent], "hundred"]
    elif _rest in TENS.values():
        _ws = [UNITS[_cent], [k for k, v in TENS.items() if v == _rest][0]]
    elif _rest < 20:
        _ws = [UNITS[_cent], UNITS[_rest]]
    else:
        _t, _u = divmod(_rest, 10)
        _ws = [UNITS[_cent], [k for k, v in TENS.items() if v == _t * 10][0], UNITS[_u]]
    YEAR_WORDS[" ".join(_ws)] = str(_y)
YEAR_DIGITS = {v: k for k, v in YEAR_WORDS.items()}


def number_variants(t: str) -> set[str]:
    outs = {t}
    toks = t.split()
    if len(toks) == 1 and toks[0].isdigit():
        n = int(toks[0])
        if n < 20:
            outs.add(UNITS[n])
        elif n < 100:
            outs.add([k for k, v in TENS.items() if v == n][0] if n % 10 == 0 else
                     [k for k, v in TENS.items() if v == (n // 10) * 10][0] + " " + UNITS[n % 10])
        elif str(n) in YEAR_DIGITS:
            outs.add(YEAR_DIGITS[str(n)])
    n = spell_to_num(toks)
    if n is not None:
        outs.add(str(n))
    if t in YEAR_WORDS:
        outs.add(YEAR_WORDS[t])
    return outs


# --------------------------------------------------------------- suffix aliases

SUFFIX_PAT = [
    r"\((?:super\s+)?deluxe(?:\s+(?:edition|version|target|luna|lana))?(?::[^)]*)?\)$",
    r"\((?:expanded|special|remaster(?:ed)?|anniversary|limited|collectors?)\b[^)]*\)$",
    r"\(bonus\s+track(?:\s+version)?\)$",
]


def strip_suffixes(t: str) -> str:
    prev = None
    while prev != t:
        prev = t
        for pat in SUFFIX_PAT:
            t = re.sub(pat, "", t, flags=re.I).strip()
    return t


# --------------------------------------------------------------- key generation

LEVELS = ["exact", "symbol", "number", "suffix"]


def keys_for(artist: str, title: str, level: str) -> set[tuple[str, str]] | None:
    a = norm_artist(artist)
    if not a:
        return None
    raw = str(title)
    if level == "exact":
        return {(a, norm(raw))}
    if level == "symbol":
        return {(a, norm(v)) for v in symbol_variants(raw)}
    if level == "number":
        out = set()
        for v in symbol_variants(raw):
            out |= {(a, norm(x)) for x in number_variants(v)}
        return out
    if level == "suffix":
        out = set()
        for v in symbol_variants(raw):
            for w in number_variants(v):
                out.add((a, norm(strip_suffixes(w))))
        return out
    raise ValueError(level)


# --------------------------------------------------------------- helpers


def review_distance(reviewed: pd.Timestamp, dmin: pd.Timestamp, dmax: pd.Timestamp) -> int:
    """Days from a review to the album's chart span (0 if inside the span)."""
    if reviewed < dmin:
        return int((dmin - reviewed).days)
    if reviewed > dmax:
        return int((reviewed - dmax).days)
    return 0


def assign_score_category(ratings: pd.Series) -> tuple[pd.Series, dict]:
    """Return low/medium/high labels and a dict describing the cutoffs used."""
    q25, q75 = ratings.quantile(0.25), ratings.quantile(0.75)
    low = ratings <= q25
    high = ratings > q75
    rule = "quartile_25_50_25"
    if low.sum() < 100 or high.sum() < 100:
        q25, q75 = ratings.quantile(1 / 3), ratings.quantile(2 / 3)
        low = ratings <= q25
        high = ratings > q75
        rule = "tertile_33_33_33"

    cats = pd.Series("medium", index=ratings.index, dtype="object")
    cats.loc[low] = "low"
    cats.loc[high] = "high"
    info = {
        "rule": rule,
        "q25": float(q25),
        "q75": float(q75),
        "low_n": int(low.sum()),
        "medium_n": int((~low & ~high).sum()),
        "high_n": int(high.sum()),
    }
    return cats, info


def week0_index(
    reviewed: pd.Timestamp, dates: np.ndarray
) -> tuple[int, str]:
    """Index of the chart week containing `reviewed`, else the nearest week."""
    r = np.datetime64(reviewed)
    idx = int(np.searchsorted(dates, r, side="left"))

    if idx < len(dates):
        gap_days = int((dates[idx] - r).astype("timedelta64[D]").astype(int))
        if gap_days <= 6:
            return idx, "containing"

    candidates = []
    if idx > 0:
        candidates.append(idx - 1)
    if idx < len(dates):
        candidates.append(idx)

    def sort_key(c: int) -> tuple[int, int]:
        diff = abs(int((dates[c] - r).astype("timedelta64[D]").astype(int)))
        return diff, -c  # tie -> later week

    return min(candidates, key=sort_key), "nearest"


# --------------------------------------------------------------- driver


def main() -> None:
    mt = pd.read_csv(
        MT, parse_dates=["chart_date"], date_format="%B %d, %Y", low_memory=False
    )
    rv = pd.read_csv(RV, parse_dates=["reviewed"], date_format="%B %d, %Y")

    print(f"MediaTraffic rows loaded: {len(mt)}")
    print(f"Pitchfork reviews loaded: {len(rv)}")

    # ------------------------------------------------------------- page table
    # One row per (year, week). page_seq is the authoritative weekly order.
    pages = (
        mt.groupby(["year", "week"], as_index=False)
        .agg(
            chart_date_recorded=("chart_date", "first"),
            chart_depth=("rank", "max"),
            n_page_rows=("rank", "size"),
        )
        .sort_values(["year", "week"])
        .reset_index(drop=True)
    )
    assert pages.groupby(["year", "week"]).ngroups == len(pages), (
        "(year, week) is not unique in mediatraffic_clean.csv"
    )
    pages["page_seq"] = np.arange(1, len(pages) + 1)

    # Continuous weekly sequence in (year, week) order.
    year_diff = pages["year"].diff()
    assert year_diff.dropna().isin([0, 1]).all(), "page years are not consecutive"
    year_change = year_diff.eq(1).fillna(False)
    assert pages["week"].between(1, 53).all(), "week outside 1-53"
    within_ok = pages.groupby("year")["week"].apply(
        lambda s: s.diff().dropna().eq(1).all()
    )
    assert within_ok.all(), "missing week inside a year"
    assert pages.loc[year_change, "week"].eq(1).all(), (
        "year change does not start at week 1"
    )
    assert pages.loc[pages["year"].diff().eq(1).shift(-1).fillna(False), "week"].isin(
        [52, 53]
    ).all(), "year does not end at week 52/53"

    # Reconstruct true dates where the recorded date conflicts with page order.
    pages["nonmono"] = (
        pages["chart_date_recorded"] < pages["chart_date_recorded"].shift()
    )
    pages["next_date"] = pages["chart_date_recorded"].shift(-1)
    pages["chart_date_true"] = np.where(
        pages["nonmono"],
        pages["next_date"] - pd.Timedelta(days=7),
        pages["chart_date_recorded"],
    )
    pages["chart_date_true"] = pd.to_datetime(pages["chart_date_true"])
    pages["date_reconstructed"] = pages["nonmono"].fillna(False)
    n_reconstructed = int(pages["date_reconstructed"].sum())
    assert n_reconstructed == 7, (
        f"expected 7 misdated year-end pages, found {n_reconstructed}"
    )
    true_diff = pages["chart_date_true"].diff().dt.days.dropna()
    assert (true_diff > 0).all(), "reconstructed dates are not strictly increasing"
    assert (true_diff == 7).all(), "reconstructed dates are not 7 days apart"
    assert pages["chart_date_true"].notna().all()

    print(f"Chart pages: {len(pages)} | reconstructed dates: {n_reconstructed}")
    recon = pages.loc[
        pages["date_reconstructed"],
        ["page_seq", "year", "week", "chart_date_recorded", "chart_date_true"],
    ]
    print("Reconstructed pages:")
    print(recon.to_string(index=False))

    page_cols = [
        "year", "week", "page_seq", "chart_date_true", "chart_depth",
        "chart_date_recorded", "date_reconstructed",
    ]

    # ---------------------------------------------------------- entities/pairs
    mt_ent = (
        mt.groupby(["artist", "album"], dropna=False)
        .size()
        .reset_index(name="weeks")
    )
    mt_ent = mt_ent[
        mt_ent["artist"].notna() & (mt_ent["artist"].astype(str).str.strip() != "")
    ]
    mt_empty_rows = int(
        (mt["artist"].isna() | (mt["artist"].astype(str).str.strip() == "")).sum()
    )

    rv_pairs = rv[["artist", "album"]].drop_duplicates()
    rv_pairs_usable = rv_pairs[
        rv_pairs["artist"].notna() & (rv_pairs["artist"].astype(str).str.strip() != "")
    ]

    print(f"MediaTraffic entities: {len(mt_ent)} "
          f"(empty-artist rows excluded from matching: {mt_empty_rows})")
    print(f"Review pairs: {len(rv_pairs)} total -> {len(rv_pairs_usable)} usable")

    # ---------------------------------------------------------- match index
    mt_by_level = {lvl: {} for lvl in LEVELS}
    weeks_map: dict[tuple[str, str], int] = {}
    for _, r in mt_ent.iterrows():
        ent = (r["artist"], r["album"])
        weeks_map[ent] = int(r["weeks"])
        for lvl in LEVELS:
            for k in (keys_for(r["artist"], r["album"], lvl) or set()):
                mt_by_level[lvl].setdefault(k, set()).add(ent)

    counts = {lvl: {"pairs": 0, "weeks": 0} for lvl in LEVELS}
    matched_rows: list[dict] = []
    matched: set[tuple[str, str]] = set()

    for _, r in rv_pairs_usable.iterrows():
        for lvl in LEVELS:
            ks = keys_for(r["artist"], r["album"], lvl)
            cands: set[tuple[str, str]] = set()
            if ks:
                for k in ks:
                    cands |= mt_by_level[lvl].get(k, set())
                cands -= matched
            if not cands:
                continue
            # Most chart weeks; ties broken lexicographically so the result does
            # not depend on set iteration order (Python hash randomization).
            ent = min(cands, key=lambda e: (-weeks_map[e], e[0], e[1]))
            matched.add(ent)
            counts[lvl]["pairs"] += 1
            counts[lvl]["weeks"] += weeks_map[ent]
            matched_rows.append(
                {
                    "rule": lvl,
                    "rv_artist": r["artist"],
                    "rv_album": r["album"],
                    "mt_artist": ent[0],
                    "mt_album": ent[1],
                    "chart_weeks": weeks_map[ent],
                }
            )
            break

    matches = pd.DataFrame(matched_rows)
    print("\nMatches by rule (sequential attribution):")
    for lvl in LEVELS:
        print(f"  {lvl:7s}: {counts[lvl]['pairs']:5d} pairs | "
              f"{counts[lvl]['weeks']:6d} weeks")
    print(f"  {'TOTAL':7s}: {len(matches):5d} pairs | "
          f"{int(matches['chart_weeks'].sum()):6d} weeks")

    # ---------------------------------------------------- multi-review resolution
    dup = rv.groupby(["artist", "album"]).size()
    dup = dup[dup > 1]
    multi_total = len(dup)

    selected: list[dict] = []
    multi_matched = 0
    for _, m in matches.iterrows():
        sub = rv[(rv["artist"] == m["rv_artist"]) & (rv["album"] == m["rv_album"])].copy()
        assert len(sub) >= 1, f"no review row for matched pair {m['rv_artist']} / {m['rv_album']}"

        ent = mt[(mt["artist"] == m["mt_artist"]) & (mt["album"] == m["mt_album"])]
        ent_true = ent[["year", "week"]].merge(
            pages[["year", "week", "chart_date_true"]],
            on=["year", "week"],
            how="left",
            validate="many_to_one",
        )
        dmin, dmax = (
            ent_true["chart_date_true"].min(),
            ent_true["chart_date_true"].max(),
        )

        if len(sub) > 1:
            multi_matched += 1
            sub["_dist"] = sub["reviewed"].apply(
                lambda d: review_distance(d, dmin, dmax)
            )
            sub = sub.sort_values(["_dist", "reviewed"], ascending=[True, True])
            flag = "multi_review_resolved"
        else:
            flag = "none"

        chosen = sub.iloc[0]
        selected.append(
            {
                "mt_artist": m["mt_artist"],
                "mt_album": m["mt_album"],
                "rv_artist": chosen["artist"],
                "rv_album": chosen["album"],
                "rating": chosen["rating"],
                "reviewed": chosen["reviewed"],
                "reviewer": chosen["reviewer"],
                "genre": chosen["genre"],
                "label": chosen["label"],
                "year_released": chosen["year_released"],
                "match_rule": m["rule"],
                "match_flags": flag,
                "n_reviews_for_pair": len(sub),
            }
        )

    matched_reviews = pd.DataFrame(selected)
    print(f"\nMulti-review pairs: {multi_total} total | {multi_matched} matched")

    # ---------------------------------------------------------- score category
    cats, cat_info = assign_score_category(matched_reviews["rating"])
    matched_reviews["score_category"] = cats
    print(f"\nscore_category rule: {cat_info['rule']} "
          f"(q25={cat_info['q25']:.2f}, q75={cat_info['q75']:.2f})")
    print(f"  low={cat_info['low_n']} | medium={cat_info['medium_n']} | "
          f"high={cat_info['high_n']}")

    # ------------------------------------------------------------ relative week
    # True dates sorted by page order; position i corresponds to page_seq i+1.
    dates = pages.sort_values("page_seq")["chart_date_true"].to_numpy()
    assert (np.diff(dates) == np.timedelta64(7, "D")).all()

    week0 = matched_reviews["reviewed"].apply(lambda d: week0_index(d, dates))
    matched_reviews["review_week_index"] = [w[0] + 1 for w in week0]  # page_seq
    matched_reviews["week0_rule"] = [w[1] for w in week0]
    matched_reviews["review_week_date"] = [
        dates[i] for i, _ in week0
    ]

    # ------------------------------------------------------------------ panel
    mt2 = mt.rename(columns={"artist": "mt_artist", "album": "mt_album"})
    mt2 = mt2.merge(
        pages[page_cols],
        on=["year", "week"],
        how="left",
        validate="many_to_one",
    )
    assert mt2["page_seq"].notna().all(), "panel page missing from page table"

    panel = mt2.merge(
        matched_reviews,
        on=["mt_artist", "mt_album"],
        how="inner",
        validate="many_to_one",
    )

    panel["chart_week_index"] = panel["page_seq"].astype("int64")
    panel["relative_week"] = (
        panel["chart_week_index"] - panel["review_week_index"]
    ).astype("int64")
    panel["days_since_review"] = (
        panel["chart_date_true"] - panel["reviewed"]
    ).dt.days

    # -------------------------------------------------------------- validation
    expected_rows = int(
        matches.set_index(["mt_artist", "mt_album"])["chart_weeks"]
        .reindex(pd.MultiIndex.from_frame(panel[["mt_artist", "mt_album"]].drop_duplicates()))
        .sum()
    )
    assert len(panel) == expected_rows, (
        f"panel rows {len(panel)} != expected chart weeks {expected_rows}"
    )
    assert len(matches) == 1293, f"expected 1,293 matched pairs, got {len(matches)}"
    assert len(panel) == 8936, f"expected 8,936 panel rows, got {len(panel)}"
    assert panel.duplicated(["rv_artist", "rv_album", "page_seq"]).sum() == 0
    assert panel.groupby(["mt_artist", "mt_album"]).ngroups == len(matched_reviews)
    assert panel["relative_week"].notna().all()
    assert panel["chart_week_index"].notna().all()
    assert panel["score_category"].notna().all()
    assert panel.loc[panel["year"].isin([2004, 2005]), "weekly_units"].isna().all()
    assert panel.loc[~panel["year"].isin([2004, 2005]), "weekly_units"].notna().all()
    assert (panel["relative_week"] ==
            panel["chart_week_index"] - panel["review_week_index"]).all()
    assert (panel["chart_week_index"] == panel["page_seq"]).all()
    assert panel["chart_date_true"].notna().all()

    # ---------------------------------------------------------------- output
    panel = panel.sort_values(
        ["rv_artist", "rv_album", "page_seq"]
    ).reset_index(drop=True)

    cols = [
        "chart_date", "chart_date_true", "page_seq", "chart_depth",
        "year", "week", "rank", "weeks_on_chart",
        "weeks_on_chart_source", "is_new", "weekly_units", "weekly_units_raw",
        "units_status", "mt_artist", "mt_album", "source_url", "flags",
        "cleaning_flags",
        "rv_artist", "rv_album", "rating", "score_category", "reviewed",
        "reviewer", "genre", "label", "year_released",
        "match_rule", "match_flags", "n_reviews_for_pair",
        "chart_week_index", "review_week_index", "review_week_date",
        "week0_rule", "relative_week", "days_since_review",
    ]
    panel = panel[cols].rename(columns={"flags": "mt_flags"})

    panel.to_csv(OUT, index=False)

    # ---------------------------------------------------------------- report
    def n_rows(mask: pd.Series) -> int:
        return int(mask.sum())

    by_rule_rows = panel.groupby("match_rule").size().to_dict()
    by_rule_pairs = matches.groupby("rule").size().to_dict()

    metrics = [
        ("mt_rows", len(mt), "cleaned MediaTraffic chart rows"),
        ("chart_pages", len(pages), "unique (year, week) chart pages"),
        ("pages_date_reconstructed", n_reconstructed,
         "year-end pages whose recorded chart_date was reconstructed"),
        ("mt_entities", len(mt_ent), "unique artist+album with non-empty artist"),
        ("mt_empty_artist_rows", mt_empty_rows, "unresolved rows with empty artist"),
        ("reviews_rows", len(rv), "Pitchfork reviews after exact dedup"),
        ("review_pairs_total", len(rv_pairs), "unique artist+album pairs"),
        ("review_pairs_usable", len(rv_pairs_usable), "pairs with non-empty artist"),
        ("matched_pairs", len(matches), "review<->album entity matches"),
        ("matched_entities", len(matched_reviews), "entities claimed by one review"),
        ("multi_review_pairs_total", multi_total, "artist+album pairs with >1 review"),
        ("multi_review_pairs_matched", multi_matched, "such pairs that match MediaTraffic"),
        ("panel_rows", len(panel), "chart week x selected review"),
        ("panel_reviews", panel[["rv_artist", "rv_album"]].drop_duplicates().shape[0],
         "distinct reviews in panel"),
        ("panel_entities", panel[["mt_artist", "mt_album"]].drop_duplicates().shape[0],
         "distinct MediaTraffic entities in panel"),
        ("panel_rows_units_reported", n_rows(panel["weekly_units"].notna()),
         "rows with a unit figure"),
        ("panel_rows_units_missing", n_rows(panel["weekly_units"].isna()),
         "rows from 2004-2005 (source has no figures)"),
        ("panel_rows_2004_2005", n_rows(panel["year"].isin([2004, 2005])),
         "chart rows from 2004-2005"),
        ("panel_rows_2006_2023", n_rows(panel["year"].between(2006, 2023)),
         "chart rows from 2006-2023"),
        ("panel_rows_2024_2026", n_rows(panel["year"].between(2024, 2026)),
         "post-Pitchfork chart rows for previously reviewed albums"),
        ("unmatched_review_pairs", len(rv_pairs_usable) - len(matches),
         "usable review pairs with no chart entity"),
        ("unmatched_mt_entities", len(mt_ent) - len(matches),
         "chart entities with no review"),
        ("score_category_rule", cat_info["rule"], "cutoff rule used"),
        ("score_q25", round(cat_info["q25"], 3), "25th percentile of matched ratings"),
        ("score_q75", round(cat_info["q75"], 3), "75th percentile of matched ratings"),
        ("score_low_n", cat_info["low_n"], "reviews in low category"),
        ("score_medium_n", cat_info["medium_n"], "reviews in medium category"),
        ("score_high_n", cat_info["high_n"], "reviews in high category"),
        ("relative_week_min", int(panel["relative_week"].min()), "most negative relative week"),
        ("relative_week_max", int(panel["relative_week"].max()), "most positive relative week"),
        ("week0_containing_n", n_rows(panel["week0_rule"] == "containing"),
         "panel rows whose week 0 was the containing chart week"),
        ("week0_nearest_n", n_rows(panel["week0_rule"] == "nearest"),
         "panel rows whose week 0 was assigned to the nearest chart week"),
        ("duplicate_review_chartweek_rows", 0, "validated: no duplicate (review, chart week)"),
    ]
    for lvl in LEVELS:
        metrics.append((f"matched_pairs_{lvl}", by_rule_pairs.get(lvl, 0),
                        f"pairs attributed to {lvl} rule"))
        metrics.append((f"panel_rows_{lvl}", by_rule_rows.get(lvl, 0),
                        f"panel rows attributed to {lvl} rule"))

    pd.DataFrame(metrics, columns=["metric", "value", "note"]).to_csv(REPORT, index=False)

    print(f"\nPanel rows: {len(panel)}")
    print(f"Distinct reviews: {panel[['rv_artist', 'rv_album']].drop_duplicates().shape[0]}")
    print(f"Distinct entities: {panel[['mt_artist', 'mt_album']].drop_duplicates().shape[0]}")
    print(f"Units reported: {n_rows(panel['weekly_units'].notna())} | "
          f"missing: {n_rows(panel['weekly_units'].isna())}")
    print(f"relative_week range: {int(panel['relative_week'].min())} "
          f"-> {int(panel['relative_week'].max())}")
    print(f"Saved: {OUT}")
    print(f"Saved: {REPORT}")


if __name__ == "__main__":
    main()
