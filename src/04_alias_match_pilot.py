# 04_alias_match_pilot.py
#
# Reads:  data/derived/mediatraffic_albums_weekly.csv
#         data/derived/reviews_dedup.csv
# Writes: results/mediatraffic_alias_match_report.csv
#
# Pilot: matches MediaTraffic album entities (unique artist+album) to Pitchfork
# reviews using the agreed rule set (see notes/matching-spec.md). This does NOT
# perform the merge; it only reports which entities match and by which rule.
#
# Rule levels, applied in priority order (each review claims at most one entity,
# each entity is claimed by at most one review; ties -> most chart weeks):
#   1. exact   - normalized titles equal
#   2. symbol  - whole-title symbol aliases (÷ divide, × multiply, + plus,
#                −/- minus OR subtract, = equals)
#   3. number  - whole-title spelled numbers 0-100, 1000, years 1500-1999
#   4. suffix  - PARENTHESIZED edition markers only (deluxe/expanded/special/
#                remaster/anniversary/limited/collectors/bonus track). Bare-word
#                "Deluxe" is never stripped (real titles: Sade "Love Deluxe").
#
# Normalization: lowercase, strip accents/punctuation to spaces, drop leading
# "the " from artist. Rows with empty artist cannot match.
#
# Expected output: 1,293 matched pairs covering 8,934 chart rows (27.2%),
# split: exact 1,288 / symbol +3 / number +0 / suffix +2.

import re
import unicodedata

import pandas as pd

MT = "data/derived/mediatraffic_albums_weekly.csv"
RV = "data/derived/reviews_dedup.csv"
OUT = "results/mediatraffic_alias_match_report.csv"

# ------------------------------------------------------------- normalization

def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def norm_artist(s: str) -> str:
    s = norm(s)
    return re.sub(r"^the ", "", s) if s.startswith("the ") else s


# ------------------------------------------------------------- symbol aliases

SYNONYMS = {
    "\u00f7": {"divide"},
    "\u00d7": {"multiply"},
    "+": {"plus"},
    "-": {"minus", "subtract"},
    "\u2212": {"minus", "subtract"},
    "=": {"equals"},
}


def symbol_variants(t: str) -> set[str]:
    """All whole-title variants produced by replacing symbol tokens."""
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


# ------------------------------------------------------------- number aliases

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


# spelled-year lookup, e.g. "nineteen eighty nine" -> "1989"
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


# ------------------------------------------------------------- suffix aliases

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


# ------------------------------------------------------------- key generation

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


# ------------------------------------------------------------- driver

def main() -> None:
    mt = pd.read_csv(MT)
    rv = pd.read_csv(RV)

    mt_ent = (mt.groupby(["artist", "album"], dropna=False).size()
                .reset_index(name="weeks"))
    mt_ent = mt_ent[mt_ent["artist"].notna() &
                    (mt_ent["artist"].astype(str).str.strip() != "")]
    rv_pairs = rv[["artist", "album"]].drop_duplicates()
    rv_pairs = rv_pairs[rv_pairs["artist"].notna() &
                        (rv_pairs["artist"].astype(str).str.strip() != "")]

    print(f"MediaTraffic chart rows: {len(mt)}")
    print(f"MediaTraffic entities (unique artist+album): {len(mt_ent)}")
    print(f"Pitchfork reviews: {len(rv)} rows -> {len(rv_pairs)} unique pairs")
    print("Dropped from matching: MediaTraffic rows with empty artist "
          f"({len(mt) - mt_ent['weeks'].sum()} rows, 7 entities), "
          "Pitchfork rows with empty artist (0)")

    # index MediaTraffic entities by every key they can produce at each level
    mt_by_level = {lvl: {} for lvl in LEVELS}
    weeks_map: dict[tuple[str, str], int] = {}
    for _, r in mt_ent.iterrows():
        ent = (r["artist"], r["album"])
        weeks_map[ent] = int(r["weeks"])
        for lvl in LEVELS:
            for k in (keys_for(r["artist"], r["album"], lvl) or set()):
                mt_by_level[lvl].setdefault(k, set()).add(ent)

    counts = {lvl: {"pairs": 0, "weeks": 0} for lvl in LEVELS}
    rows: list[dict] = []
    matched: set[tuple[str, str]] = set()

    for _, r in rv_pairs.iterrows():
        for lvl in LEVELS:
            ks = keys_for(r["artist"], r["album"], lvl)
            cands: set[tuple[str, str]] = set()
            if ks:
                for k in ks:
                    cands |= mt_by_level[lvl].get(k, set())
                cands -= matched
            if not cands:
                continue
            ent = max(cands, key=lambda e: weeks_map[e])
            matched.add(ent)
            counts[lvl]["pairs"] += 1
            counts[lvl]["weeks"] += weeks_map[ent]
            rows.append({"rule": lvl, "rv_artist": r["artist"], "rv_album": r["album"],
                         "mt_artist": ent[0], "mt_album": ent[1],
                         "chart_weeks": weeks_map[ent]})
            break

    total_p = sum(c["pairs"] for c in counts.values())
    total_w = sum(c["weeks"] for c in counts.values())
    print("\nMatches by rule (sequential attribution; later rules get no credit "
          "for matches earlier rules already made):")
    for lvl in LEVELS:
        print(f"  {lvl:7s}: {counts[lvl]['pairs']:5d} pairs | {counts[lvl]['weeks']:6d} weeks")
    print(f"  {'TOTAL':7s}: {total_p:5d} pairs | {total_w:6d} weeks "
          f"({total_w / len(mt):.1%} of chart rows)")
    base = counts["exact"]
    print(f"\nAdditional beyond exact baseline: {total_p - base['pairs']} pairs, "
          f"{total_w - base['weeks']} chart weeks")

    print("\nNon-exact matches:")
    for r in rows:
        if r["rule"] != "exact":
            print(f"  [{r['rule']}] RV [{r['rv_artist']} - {r['rv_album']}] <-> "
                  f"MT [{r['mt_artist']} - {r['mt_album']}] ({r['chart_weeks']} wks)")

    pd.DataFrame(rows).to_csv(OUT, index=False)
    print(f"\nMatch report saved: {OUT} ({len(rows)} matched pairs)")


if __name__ == "__main__":
    main()
