# 02_scrape_mediatraffic.py
#
# Reads:  weekly album-chart pages from www.mediatraffic.de
#         (cached as raw source files in data/raw/mediatraffic_pages/)
# Writes: data/derived/mediatraffic_albums_weekly.csv  (full mode)
#         results/mediatraffic_extraction_report.csv   (full mode)
#
# Usage:
#   uv run --with requests --with beautifulsoup4 python src/02_scrape_mediatraffic.py sample
#   uv run --with requests --with beautifulsoup4 python src/02_scrape_mediatraffic.py full
#
# Modes:
#   sample: parse 5 structurally distinct cached/fetched pages, print rows (no CSV output)
#   full:   fetch every weekly album-chart page listed in previous2.htm (2004-2026),
#           skipping pages already cached; parse; write derived CSV + coverage report
#
# Field definitions (one row per album per chart week):
#   chart_date, year, week    - from the sidebar header "week NN / YYYY - Month D"
#   rank                      - current rank, from the first column (rank image / position)
#   weeks_on_chart, is_new    - from the second column ("new" badge or "cur / prev week N")
#   chart_history_raw         - second column content, original tokens preserved
#   artist, album             - third column title line, split at the FIRST " - "
#   weekly_units_raw          - weekly sales/consumption figure, original representation
#   source_url                - URL of the page the row came from
#   flags                     - "; "-joined list of anomalies (missing fields, ambiguous
#                               artist-album separator, unusual units format, parse fallbacks)
#
# Ignored by design: record labels, cumulative figures, fourth column, commentary.
# Year-end charts are not present in previous2.htm's weekly link list; week 53 pages
# are genuine ISO-53 weeks, not year-end charts.
#
# Politeness: no robots.txt exists (verified 2026-11-12, HTTP 404). Requests use a
# descriptive UA and a >=1.2 s delay between fetches; pages are cached locally and
# never re-fetched, so re-runs cost no requests.

import csv
import re
import sys
import time
import urllib.request
from pathlib import Path

import requests
from bs4 import BeautifulSoup

BASE = "https://www.mediatraffic.de"
INDEX = f"{BASE}/previous2.htm"
UA = "Mozilla/5.0 (compatible; personal-research-scraper; static-chart-mirror)"

RAW_CACHE = Path("data/raw/mediatraffic_pages")
OUT_CSV = Path("data/derived/mediatraffic_albums_weekly.csv")
REPORT_CSV = Path("results/mediatraffic_extraction_report.csv")

DELAY_S = 1.3
FIELDNAMES = [
    "chart_date", "year", "week", "rank", "weeks_on_chart", "is_new",
    "chart_history_raw", "artist", "album", "weekly_units_raw",
    "source_url", "flags",
]

# ----------------------------------------------------------------- fetch ----

def decode_body(content: bytes) -> str:
    """Server sends text/html without charset; pages are cp1252/latin-1."""
    try:
        return content.decode("cp1252")
    except UnicodeDecodeError:
        return content.decode("latin-1")


def fetch_page(url: str) -> str | None:
    """Fetch with retries; returns decoded HTML or None on persistent failure."""
    for attempt in range(3):
        try:
            req = requests.get(url, headers={"User-Agent": UA}, timeout=30)
            if req.status_code == 200:
                return decode_body(req.content)
            return None
        except requests.RequestException:
            time.sleep(3 * (attempt + 1))
    return None


def load_or_fetch(url: str, cache_path: Path) -> str | None:
    if cache_path.exists():
        return cache_path.read_text(encoding="utf-8", errors="replace")
    html = fetch_page(url)
    if html is not None:
        cache_path.write_text(html, encoding="utf-8")
        time.sleep(DELAY_S)
    return html


# ----------------------------------------------------------------- parse ----

WEEK_HEADER_RE = re.compile(
    r"week\s*(\d{1,2})\s*/\s*(\d{4})\s*-\s*([A-Za-z]+\.\s*\d{1,2}|\d{1,2}\.\s*[A-Za-z]+\.?|[A-Za-z]+\s+\d{1,2})",
    re.I,
)
RANK_IMG_RE = re.compile(r"(?:.*[/\\])?(\d{1,2})\.(?:jpg|JPG)$")
DOTTED_UNITS_RE = re.compile(r"\d{1,3}(?:[.,]\d{3})+")
PLAIN_UNITS_RE = re.compile(r"(?<![\d.,])\d{4,}(?![\d.,])")


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def parse_page(html: str, url: str) -> tuple[list[dict], dict]:
    """Return (rows, page_report)."""
    soup = BeautifulSoup(html, "html.parser")
    header_match = WEEK_HEADER_RE.search(soup.get_text(" ", strip=False))
    page = {
        "url": url, "fetched": True, "header_found": header_match is not None,
        "week": "", "year": "", "chart_date": "", "n_rows": 0, "n_flags": 0, "notes": "",
    }
    rows_out: list[dict] = []
    if not header_match:
        page["notes"] = "week header not found"
        return rows_out, page
    week, year, chart_date = header_match.groups()
    page.update(week=week, year=year, chart_date=norm(chart_date))

    # Main chart table: identify by rank-image cells (NN.jpg) in the first
    # column; works for both the old border="2" layout and the 2026 redesign
    chart_table = None
    for table in soup.find_all("table"):
        if table.find("table") is not None:  # skip outer wrappers containing nested tables
            continue
        rank_rows = 0
        for tr in table.find_all("tr"):
            tds = tr.find_all("td", recursive=False)
            if not tds:
                continue
            img = tds[0].find("img")
            if img and RANK_IMG_RE.fullmatch(img.get("src", "")):
                rank_rows += 1
        if rank_rows >= 10:
            chart_table = table
            break
    if chart_table is None:
        page["notes"] = "chart table (border=2 with rank images) not found"
        return rows_out, page

    position = 0
    for tr in chart_table.find_all("tr"):
        tds = tr.find_all("td", recursive=False)
        if len(tds) < 3:
            continue
        if not tds[0].find("img"):
            continue
        position += 1
        flags = []

        # --- rank (first column)
        m = RANK_IMG_RE.search(tds[0].find("img").get("src", ""))
        if m:
            rank = int(m.group(1))
        else:
            rank = position
            flags.append("rank_img_missing_used_position")

        # --- second column: chart history / new badge
        td2 = tds[1]
        new_img = td2.find("img", src=re.compile("new", re.I))
        if new_img:
            is_new = 1
            weeks_on_chart = ""
            chart_history_raw = "new"
        else:
            is_new = 0
            chart_history_raw = norm(td2.get_text(" ", strip=False))
            wm = re.search(r"week\s*(\d+)", chart_history_raw, re.I)
            if wm:
                weeks_on_chart = int(wm.group(1))
            else:
                weeks_on_chart = ""
                flags.append("weeks_on_chart_missing")

        # --- third column: title line / details line (split at first <br>)
        td3 = tds[2]
        html3 = str(td3)
        # footnote markers (tiny size-1 font tags, e.g. red "2") are not part of titles
        html3 = re.sub(r'<font[^>]*size="1"[^>]*>.*?</font>', " ", html3, flags=re.I)
        parts = re.split(r"<br\s*/?>", html3, maxsplit=1, flags=re.I)
        title = norm(BeautifulSoup(parts[0], "html.parser").get_text(" ", strip=False))
        details = norm(BeautifulSoup(parts[1], "html.parser").get_text(" ", strip=False)) if len(parts) > 1 else ""

        # artist - album: split only at the FIRST " - "
        if " - " in title:
            artist, album = title.split(" - ", 1)
            if title.count(" - ") > 1:
                flags.append("ambiguous_dash")
        else:
            artist, album = "", title
            flags.append("no_dash_separator")
        if not artist:
            flags.append("artist_missing")
        if not album:
            flags.append("album_missing")

        # weekly units: prefer dotted-thousands figures; plain 4+-digit numbers
        # only as fallback (guards against numeric record labels like "5020 Records")
        um = DOTTED_UNITS_RE.search(details) or PLAIN_UNITS_RE.search(details)
        if um:
            weekly_units_raw = um.group(0)
            if not re.fullmatch(r"\d{1,3}(?:\.\d{3})+", weekly_units_raw):
                flags.append("unusual_units_format")
        else:
            weekly_units_raw = ""
            flags.append("units_missing")

        if rank != position:
            flags.append("rank_gaps")

        rows_out.append({
            "chart_date": page["chart_date"], "year": year, "week": week,
            "rank": rank, "weeks_on_chart": weeks_on_chart, "is_new": is_new,
            "chart_history_raw": chart_history_raw, "artist": artist.strip(),
            "album": album.strip(), "weekly_units_raw": weekly_units_raw,
            "source_url": url, "flags": ";".join(flags),
        })
        if flags:
            page["n_flags"] += 1

    page["n_rows"] = len(rows_out)
    return rows_out, page


# ----------------------------------------------------------------- driver ---

def get_week_urls() -> list[str]:
    html = load_or_fetch(INDEX, RAW_CACHE / "_previous2.htm")
    found = re.findall(r'href="[^"]*albums-week(\d+)-(\d{4})\.htm"', html or "")
    seen, urls = set(), []
    for w, y in found:
        url = f"{BASE}/albums-week{int(w):02d}-{y}.htm"
        if url not in seen:
            seen.add(url)
            urls.append(url)
    return urls


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else "sample"
    RAW_CACHE.mkdir(parents=True, exist_ok=True)
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    REPORT_CSV.parent.mkdir(exist_ok=True)
    urls = get_week_urls()
    print(f"index lists {len(urls)} weekly album-chart pages")

    if mode == "sample":
        # structurally distinct eras: 2004 (no units), 2009 (wrapped header),
        # 2015 (mid), 2020 (10-row chart, wrapped units), 2026 (current)
        picks = ["albums-week01-2004.htm", "albums-week26-2009.htm",
                 "albums-week26-2015.htm", "albums-week26-2020.htm",
                 "albums-week10-2026.htm"]
        for name in picks:
            url = f"{BASE}/{name}"
            html = load_or_fetch(url, RAW_CACHE / name)
            if html is None:
                print(f"\n===== {name}: FETCH FAILED =====")
                continue
            rows, page = parse_page(html, url)
            print(f"\n===== {name}: {page['n_rows']} rows, header={page['header_found']} =====")
            for r in rows[:3] + rows[-2:]:
                print({k: r[k] for k in FIELDNAMES if k != "source_url"})
        return

    # full mode
    all_rows: list[dict] = []
    reports: list[dict] = []
    for i, url in enumerate(urls, 1):
        name = url.rsplit("/", 1)[-1]
        html = load_or_fetch(url, RAW_CACHE / name)
        if html is None:
            reports.append({"url": url, "fetched": False, "header_found": False,
                            "week": "", "year": "", "chart_date": "", "n_rows": 0,
                            "n_flags": 0, "notes": "fetch failed"})
            continue
        rows, page = parse_page(html, url)
        all_rows.extend(rows)
        reports.append(page)
        if i % 25 == 0:
            with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=FIELDNAMES)
                w.writeheader()
                w.writerows(all_rows)
            print(f"[{i}/{len(urls)}] rows so far: {len(all_rows)}", flush=True)

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDNAMES)
        w.writeheader()
        w.writerows(all_rows)
    with open(REPORT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["url", "fetched", "header_found", "week",
                                          "year", "chart_date", "n_rows", "n_flags", "notes"])
        w.writeheader()
        w.writerows(reports)
    print(f"DONE: {len(all_rows)} rows from {len(reports)} pages -> {OUT_CSV}")


if __name__ == "__main__":
    main()
