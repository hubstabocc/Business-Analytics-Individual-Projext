"""Shared utilities for the independent Phase A replication.

All code here is written from verification/verification-spec.md.
No original project module is imported or copied.

Conventions
-----------
* Entity  = unique (mt_artist, mt_album) pair in analysis_panel.csv.
* Page    = unique (year, week) in mediatraffic_clean.csv.
* Page order is (year, week) ascending. Consecutive chart weeks differ by
  exactly 1 in this order.
"""

from __future__ import annotations

import os
import numpy as np
import pandas as pd

REPO = r"C:\Users\huber\my-analysis"
PANEL = os.path.join(REPO, "data", "derived", "analysis_panel.csv")
PAGES = os.path.join(REPO, "data", "derived", "mediatraffic_clean.csv")
OUT = os.path.join(REPO, "verification", "independent", "outputs")

SEED = 20261201  # fixed seed; no stochastic step is used, recorded for compliance


def ensure_out() -> None:
    os.makedirs(OUT, exist_ok=True)


def read_csv_safe(path: str, **kw) -> pd.DataFrame:
    try:
        return pd.read_csv(path, encoding="utf-8-sig", low_memory=False, **kw)
    except UnicodeDecodeError:
        return pd.read_csv(path, encoding="latin-1", low_memory=False, **kw)


def parse_chart_date(s: pd.Series) -> pd.Series:
    """Parse the recorded page date. Recorded value only; never used to order."""
    s = s.astype("string").str.strip()
    out = pd.to_datetime(s, format="%B %d, %Y", errors="coerce")
    if out.isna().any():
        alt = pd.to_datetime(s, errors="coerce")
        out = out.fillna(alt)
    return out


def build_page_table() -> pd.DataFrame:
    """One row per (year, week): recorded date, chart depth, page order.

    Chart depth = maximum published rank on the page.
    """
    mt = read_csv_safe(PAGES)
    mt["year"] = pd.to_numeric(mt["year"], errors="coerce").astype("Int64")
    mt["week"] = pd.to_numeric(mt["week"], errors="coerce").astype("Int64")
    mt["rank"] = pd.to_numeric(mt["rank"], errors="coerce")

    pages = (
        mt.groupby(["year", "week"], as_index=False)
        .agg(
            chart_date_recorded=("chart_date", "first"),
            depth=("rank", "max"),
            n_rows=("rank", "size"),
            n_rank_missing=("rank", lambda x: int(x.isna().sum())),
        )
    )
    pages["chart_date"] = parse_chart_date(pages["chart_date_recorded"])
    pages = pages.sort_values(["year", "week"], kind="mergesort").reset_index(drop=True)
    pages["page_seq"] = np.arange(1, len(pages) + 1, dtype=int)
    return pages


def add_page_seq(df: pd.DataFrame, pages: pd.DataFrame, year_col="year", week_col="week") -> pd.DataFrame:
    """Attach page_seq and entry-page depth via an exact (year, week) merge."""
    key = pages[["year", "week", "page_seq", "depth", "chart_date"]].rename(
        columns={"chart_date": "page_date_recorded"}
    )
    out = df.merge(key, on=[year_col, week_col], how="left", validate="many_to_one")
    return out


def era_from_depth(depth) -> str:
    d = float(depth)
    if d == 40:
        return "top40"
    if d == 10:
        return "top10"
    if d == 20:
        return "top20"
    return f"other_{d:g}"


def score_category(rating: pd.Series) -> pd.Series:
    """Fixed cutoffs: low <= 5.7; medium 5.8-7.7; high > 7.7."""
    r = pd.to_numeric(rating, errors="coerce")
    out = pd.Series(pd.NA, index=r.index, dtype="string")
    out[r <= 5.7] = "low"
    out[(r >= 5.8) & (r <= 7.7)] = "medium"
    out[r > 7.7] = "high"
    return out


def cluster_ols(y: np.ndarray, X: np.ndarray, groups: np.ndarray,
                df_t: int | None = None, k_params: int | None = None):
    """OLS with album-clustered CR1 covariance and t(G-1) inference.

    CR1 factor = G/(G-1) * (N-1)/(N-K), K = number of estimated parameters.
    Returns dict with beta, se, cov, t, p, ci, G, N, K, df.
    """
    from scipy import stats

    y = np.asarray(y, dtype=float)
    X = np.asarray(X, dtype=float)
    groups = np.asarray(groups)
    N, kx = X.shape
    K = int(k_params) if k_params is not None else kx
    XtX = X.T @ X
    XtX_inv = np.linalg.pinv(XtX)
    beta = XtX_inv @ (X.T @ y)
    resid = y - X @ beta

    # cluster meat
    meat = np.zeros((kx, kx), dtype=float)
    uniq = pd.unique(groups)
    G = len(uniq)
    for g in uniq:
        m = groups == g
        Xg = X[m]
        ug = resid[m]
        s = Xg.T @ ug
        meat += np.outer(s, s)

    correction = (G / (G - 1.0)) * ((N - 1.0) / (N - K))
    cov = correction * (XtX_inv @ meat @ XtX_inv)
    se = np.sqrt(np.clip(np.diag(cov), 0, None))
    if df_t is None:
        df_t = G - 1
    tstat = beta / se
    pval = 2.0 * stats.t.sf(np.abs(tstat), df_t)
    crit = stats.t.ppf(0.975, df_t)
    ci_lo = beta - crit * se
    ci_hi = beta + crit * se
    return dict(
        beta=beta, se=se, cov=cov, t=tstat, p=pval,
        ci_lo=ci_lo, ci_hi=ci_hi, G=G, N=N, K=K, df_t=df_t,
        correction=correction, resid=resid, XtX_inv=XtX_inv,
    )


def wald_test(beta: np.ndarray, cov: np.ndarray, R: np.ndarray, df_t: int) -> dict:
    """Joint Wald test R beta = 0 using the supplied (cluster-robust) covariance."""
    from scipy import stats

    Rb = R @ beta
    mid = R @ cov @ R.T
    q = len(Rb)
    stat = float(Rb.T @ np.linalg.pinv(mid) @ Rb)
    p = float(stats.chi2.sf(stat, q))
    # F version with df_t denominator is also reported
    F = stat / q
    pF = float(stats.f.sf(F, q, df_t))
    return dict(chi2=stat, df=q, p_chi2=p, F=F, p_F=pF)


def sig(x, n=4) -> str:
    if x is None:
        return ""
    try:
        v = float(x)
    except Exception:
        return str(x)
    if np.isnan(v):
        return "nan"
    return f"{v:.{n}g}"


def fmt_p(p) -> str:
    try:
        v = float(p)
    except Exception:
        return str(p)
    if v < 1e-4:
        return f"{v:.2e}"
    return f"{v:.4f}"
