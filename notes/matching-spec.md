# Matching spec — MediaTraffic charts ↔ Pitchfork reviews

Status: agreed 2026-11-26; merge implemented in `src/06_merge_reviews.py`
on 2026-11-26. Counts below are from the pilot; the implemented merge gives
1,293 pairs / 8,936 chart rows after cleaning (see `notes/merge-panel.md`).

## Inputs
- `data/derived/mediatraffic_albums_weekly.csv` — 32,840 chart rows (one per album per week)
- `data/derived/reviews_dedup.csv` — 24,738 reviews (exact duplicates removed)

## Unit of matching
One Pitchfork review ↔ one MediaTraffic album entity (unique artist+album pair).
Chart-weeks follow the chosen entity. Each review claims at most one entity; each
entity is claimed by at most one review. Ties (several candidate entities) → pick the
one with most chart weeks; if still tied, the lexicographically smallest
`(artist, album)` pair (deterministic tie-break added 2026-12-01).

## Key normalization
(artist, album) pair; lowercase; strip accents and punctuation to spaces; collapse
whitespace; drop a leading "the " from artist. Rows with empty artist cannot match
(5 MediaTraffic rows — `results/merge_report.csv`, metric `mt_empty_artist_rows`).
An earlier draft said 7: that is the count of rows carrying the combined
`no_dash_separator;artist_missing` flag, of which 2 (Harry Styles *Fine Line*,
Billie Eilish *Happier Than Ever*) were later recovered and have a non-empty artist.

## Rule levels (priority order)
1. **Exact** — normalized titles equal.
2. **Symbol aliases** (whole title): `÷`→divide, `×`→multiply, `+`→plus,
   `−`/`-`→minus OR subtract, `=`→equals.
3. **Spelled-number aliases** (whole title): 0–100, 1000, years 1500–1999,
   digit↔word both directions. (Adds 0 matches in practice; both sites use the same format.)
4. **Edition suffixes** — parenthesized markers ONLY, closed list:
   `(Super/Deluxe …)`, `(Expanded …)`, `(Special …)`, `(Remastered …)`,
   `(Anniversary …)`, `(Limited …)`, `(Collector's …)`, `(Bonus Track …)`.
   Strip on either side to reach a base title.
   **Never strip bare-word "Deluxe"** (real titles: Sade *Love Deluxe*, Blood Orange
   *Cupid Deluxe*).
   **Deluxe rule:** an edition variant matches the review of the non-deluxe album
   ONLY IF the base edition does not also chart in MediaTraffic. If the base charts,
   the base entry claims the review; the variant stays unmatched and is flagged
   `variant_not_used` (e.g. SZA *SOS* vs *SOS (Deluxe: Luna/Lana)*).

Unchosen variants are flagged, never deleted.

## Expected result (pilot, verified matches)
- Exact: 1,288 pairs / 8,825 chart weeks
- Symbol: +3 pairs / +102 weeks (Ed Sheeran ÷, =, − ↔ Divide/Equals/Subtract)
- Number: +0
- Suffix: +2 pairs / +7 weeks (Beatles *Let It Be*, Prince *Sign o' the Times* Super Deluxe)
- **Total: 1,293 pairs / 8,934 chart rows = 27.2% of MediaTraffic rows** (pilot)
- Implemented merge after cleaning: exact 8,827, symbol 102, suffix 7,
  **total 8,936 chart rows** (the 2 extra rows are the recovered Billie Eilish
  and Harry Styles orphan weeks). The 8,934 → 8,936 difference is fully explained
  by those two recovered rows, not a discrepancy.

## Excluded by design
- "Soundtrack" / "Various Artists" pseudo-artists
- `(Taylor's Version)`-style releases (not in suffix list)
- Albums Pitchfork never reviewed (main structural limit — many top sellers)
- Chart weeks after July 2023 (Pitchfork data ends then)

## Merge output requirements
- One row per (chart-week, review) join.
- `match_rule` column: exact / symbol / number / suffix / none.
- `flags` column: ambiguous, variant_not_used, entity_already_claimed, etc.
- Log rows before/after every filter, merge or drop, with reasons (standing rule).
- Do NOT deduplicate chart rows by album entity — that is a cleaning decision
  requiring researcher sign-off.
- No causal or statistical claims at this stage.
