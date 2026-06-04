"""
Aggressive growth stock screener using yfinance.
Screens a broad universe of stocks and returns candidates ranked by growth metrics.
"""

import yfinance as yf
import pandas as pd
from typing import Optional


# Broad universe: S&P 500-ish tech/growth + Russell 1000 growth proxies
# Weighted toward sectors with high growth potential
UNIVERSE = [
    # Mega-cap tech & cloud
    "NVDA", "META", "AMZN", "GOOGL", "MSFT", "AAPL", "TSLA",
    # AI / semiconductors
    "AMD", "AVGO", "ARM", "SMCI", "MRVL", "ANET", "CRDO", "ASML",
    # Cloud / SaaS
    "CRM", "NOW", "SNOW", "DDOG", "MDB", "CFLT", "ZS", "NET", "CRWD",
    "HUBS", "BILL", "AXON", "GTLB", "TMDX", "CELH",
    # Fintech
    "AFRM", "COIN", "HOOD", "SQ", "PYPL", "SOFI",
    # Biotech / healthcare growth
    "RXRX", "ROIV", "CLOV", "SRDX", "NTRA", "PACB", "BEAM",
    # Consumer / e-commerce
    "SHOP", "MELI", "SE", "GRAB", "BABA", "PDD",
    # EV / clean energy
    "RIVN", "LCID", "NIO", "CHPT", "BLNK",
    # Space / defense tech
    "RKLB", "LUNR", "ASTS",
    # Emerging growth
    "IONQ", "QUBT", "RGTI", "ACHR", "JOBY", "LILM",
    # Other high-momentum growth
    "TTD", "ROKU", "PINS", "SNAP", "RBLX",
]


def _safe_get(info: dict, *keys, default=None):
    for k in keys:
        v = info.get(k)
        if v is not None and str(v) not in ("nan", "inf", "-inf"):
            return v
    return default


def fetch_stock_data(tickers: list[str]) -> pd.DataFrame:
    """Download key fundamental and price data for each ticker."""
    rows = []
    for ticker in tickers:
        try:
            t = yf.Ticker(ticker)
            info = t.info or {}

            # Revenue growth (TTM YoY)
            rev_growth = _safe_get(info, "revenueGrowth")
            # Earnings growth (TTM YoY)
            earn_growth = _safe_get(info, "earningsGrowth")
            # Forward P/E
            fwd_pe = _safe_get(info, "forwardPE")
            # PEG ratio
            peg = _safe_get(info, "pegRatio")
            # Market cap
            mktcap = _safe_get(info, "marketCap")
            # 52-week return
            price = _safe_get(info, "currentPrice", "regularMarketPrice")
            wk52_low = _safe_get(info, "fiftyTwoWeekLow")
            wk52_high = _safe_get(info, "fiftyTwoWeekHigh")
            wk52_return = None
            if price and wk52_low:
                wk52_return = (price - wk52_low) / wk52_low if wk52_low > 0 else None
            # Analyst target upside
            target = _safe_get(info, "targetMeanPrice")
            upside = None
            if price and target and price > 0:
                upside = (target - price) / price
            # Sector / name
            sector = _safe_get(info, "sector", default="Unknown")
            name = _safe_get(info, "longName", "shortName", default=ticker)
            # Gross margin
            gross_margin = _safe_get(info, "grossMargins")
            # Beta (volatility proxy)
            beta = _safe_get(info, "beta")

            rows.append({
                "ticker": ticker,
                "name": name,
                "sector": sector,
                "price": price,
                "market_cap": mktcap,
                "rev_growth": rev_growth,
                "earn_growth": earn_growth,
                "fwd_pe": fwd_pe,
                "peg": peg,
                "gross_margin": gross_margin,
                "beta": beta,
                "wk52_return": wk52_return,
                "wk52_high": wk52_high,
                "analyst_upside": upside,
            })
        except Exception:
            continue

    return pd.DataFrame(rows)


def score_stocks(df: pd.DataFrame) -> pd.DataFrame:
    """Rank stocks by a composite aggressive-growth score."""
    df = df.copy()

    # Normalize each metric to 0–1, higher = better
    def norm(series: pd.Series) -> pd.Series:
        mn, mx = series.min(), series.max()
        if mx == mn:
            return pd.Series(0.5, index=series.index)
        return (series - mn) / (mx - mn)

    # Fill missing with neutral 0.5 after normalization
    metrics = {
        "rev_growth": 0.35,       # Heaviest: revenue momentum
        "earn_growth": 0.20,      # Earnings acceleration
        "wk52_return": 0.15,      # Price momentum
        "analyst_upside": 0.15,   # Analyst conviction
        "gross_margin": 0.10,     # Quality proxy
        "beta": 0.05,             # Aggressive = high beta favored
    }

    df["score"] = 0.0
    for col, weight in metrics.items():
        valid = df[col].notna()
        normalized = pd.Series(0.5, index=df.index)
        if valid.sum() > 1:
            normalized[valid] = norm(df.loc[valid, col])
        df["score"] += normalized * weight

    # Filter: require at least some revenue growth data
    df = df[df["rev_growth"].notna() | df["earn_growth"].notna()]

    return df.sort_values("score", ascending=False).reset_index(drop=True)


def get_top_candidates(n: int = 20) -> pd.DataFrame:
    """Return top n aggressive-growth candidates from the universe."""
    df = fetch_stock_data(UNIVERSE)
    if df.empty:
        return df
    ranked = score_stocks(df)
    return ranked.head(n)


def format_for_analysis(df: pd.DataFrame) -> str:
    """Convert dataframe to a concise text block for the AI analyst."""
    lines = []
    for _, row in df.iterrows():
        parts = [f"[{row['ticker']}] {row['name']} ({row['sector']})"]
        if pd.notna(row.get("price")):
            parts.append(f"Price=${row['price']:.2f}")
        if pd.notna(row.get("rev_growth")):
            parts.append(f"RevGrowth={row['rev_growth']*100:.1f}%")
        if pd.notna(row.get("earn_growth")):
            parts.append(f"EarnGrowth={row['earn_growth']*100:.1f}%")
        if pd.notna(row.get("fwd_pe")):
            parts.append(f"FwdPE={row['fwd_pe']:.1f}x")
        if pd.notna(row.get("peg")):
            parts.append(f"PEG={row['peg']:.2f}")
        if pd.notna(row.get("gross_margin")):
            parts.append(f"GrossMargin={row['gross_margin']*100:.1f}%")
        if pd.notna(row.get("beta")):
            parts.append(f"Beta={row['beta']:.2f}")
        if pd.notna(row.get("analyst_upside")):
            parts.append(f"AnalystUpside={row['analyst_upside']*100:.1f}%")
        lines.append(" | ".join(parts))
    return "\n".join(lines)
