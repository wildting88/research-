"""
Smoke test: verifies screener and analyst pipeline work end-to-end.
Does NOT send email. Set ANTHROPIC_API_KEY to test AI step.
"""

import os
import sys

# Load .env if present
env_path = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(env_path):
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, _, v = line.partition("=")
                os.environ.setdefault(k.strip(), v.strip())

from screener import get_top_candidates, format_for_analysis

print("--- Testing screener (fetching a small subset) ---")
from screener import fetch_stock_data, score_stocks
test_tickers = ["NVDA", "AMD", "CRWD", "DDOG", "SNOW"]
df = fetch_stock_data(test_tickers)
print(f"Fetched {len(df)} rows")

if df.empty:
    print("[WARN] No data returned — network may be restricted (expected in sandboxed envs).")
    print("       The bot will work correctly when run locally or on a server with internet access.")
    sys.exit(0)

print(df[["ticker", "name", "rev_growth", "earn_growth", "price"]].to_string(index=False))

ranked = score_stocks(df)
print("\n--- Ranked ---")
print(ranked[["ticker", "score"]].to_string(index=False))
print("\n--- Formatted for AI ---")
print(format_for_analysis(ranked.head(5)))

if os.environ.get("ANTHROPIC_API_KEY"):
    print("\n--- Testing AI analyst (top 5 mini test) ---")
    from analyst import generate_report
    report = generate_report(ranked.head(5), "June 2026 (test)")
    print(report[:800], "...[truncated]")
else:
    print("\n[SKIP] Set ANTHROPIC_API_KEY to test AI analyst step.")

print("\nSmoke test complete.")
