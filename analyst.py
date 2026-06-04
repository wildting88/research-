"""
AI analyst: uses Claude to pick 10 aggressive growth stocks from screener candidates
and write a concise investment thesis for each.
"""

import os
import anthropic
import pandas as pd
from screener import format_for_analysis

MODEL = "claude-opus-4-8"

SYSTEM_PROMPT = """You are an aggressive growth equity analyst at a top investment bank.
Your mandate is to identify the 10 highest-conviction, highest-upside growth stock ideas
for the coming month. You favor companies with:
- Explosive revenue or earnings growth (>20% YoY, ideally accelerating)
- Large addressable markets with secular tailwinds
- Strong competitive moats or network effects
- Management execution track record
- Meaningful analyst or institutional conviction

You write crisp, actionable investment memos — no fluff. Each pick must have a clear
1-2 sentence thesis, a key catalyst to watch, and an honest risk note.

IMPORTANT DISCLAIMER: This is for informational and research purposes only. It is not
personalized investment advice. All investments carry risk including possible loss of principal."""


def pick_top_10(candidates_text: str, month_label: str) -> str:
    """Call Claude to select and analyze the top 10 aggressive growth picks."""
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    prompt = f"""Here are the top aggressive-growth stock candidates ranked by our quantitative screener for {month_label}.
Each entry includes ticker, company name, sector, and key financial metrics:

{candidates_text}

From these candidates, select the 10 best aggressive growth stock ideas for the month.

For each pick, provide:
1. **Ticker & Company** — one line header
2. **Thesis** — 2 sentences max: WHY this stock, WHY now
3. **Key Catalyst** — the specific near-term event or trend to watch
4. **Risk** — the single biggest bear case in one sentence

After the 10 picks, add a brief (3-4 sentence) **Portfolio Note** about sector concentration,
overall risk posture, and any macro themes driving this month's selections.

Format cleanly with markdown — headers, bold labels, bullet points. Be direct and confident."""

    message = client.messages.create(
        model=MODEL,
        max_tokens=2048,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text


def generate_report(candidates_df: pd.DataFrame, month_label: str) -> str:
    """Full pipeline: format candidates → AI analysis → return report string."""
    candidates_text = format_for_analysis(candidates_df)
    return pick_top_10(candidates_text, month_label)
