# Aggressive Growth Stock Bot

Sends 10 AI-curated aggressive growth stock picks to your email on the **second Tuesday of every month at 7:00 AM ET**.

## How it works

1. **Screener** (`screener.py`) — pulls fundamentals for ~70 high-growth tickers via yfinance and ranks them by a weighted composite score (revenue growth, earnings growth, price momentum, analyst upside, gross margin, beta).
2. **AI Analyst** (`analyst.py`) — sends the top 20 candidates to Claude Opus, which selects the 10 highest-conviction picks and writes a concise thesis, catalyst, and risk note for each.
3. **Email** (`emailer.py`) — delivers a formatted HTML + plain-text report via SMTP.
4. **Scheduler** (`scheduler.py`) — keeps the process running and fires the job on the 2nd Tuesday of each month.

## Setup

### 1. Clone and install dependencies

```bash
git clone <repo-url>
cd research-
pip install -r requirements.txt
```

### 2. Configure credentials

```bash
cp .env.example .env
```

Edit `.env` and fill in:

| Variable | Description |
|---|---|
| `ANTHROPIC_API_KEY` | Your Anthropic API key (from console.anthropic.com) |
| `SMTP_HOST` | SMTP server (default: `smtp.gmail.com`) |
| `SMTP_PORT` | SMTP port (default: `587`) |
| `SMTP_USER` | Your sending email address |
| `SMTP_PASSWORD` | App password (for Gmail: generate at myaccount.google.com → Security → App passwords) |
| `ALERT_EMAIL` | Primary recipient email |
| `EXTRA_RECIPIENTS` | Optional comma-separated extra recipients |

### 3. Test immediately

```bash
python scheduler.py --now
```

This runs the full pipeline right now (screen → AI → email) without waiting for the schedule.

### 4. Run the scheduler

```bash
python scheduler.py
```

The process runs continuously and fires automatically on the 2nd Tuesday of each month. Deploy it as a service:

**systemd (Linux server):**
```ini
# /etc/systemd/system/stock-bot.service
[Unit]
Description=Aggressive Growth Stock Bot

[Service]
WorkingDirectory=/path/to/research-
ExecStart=/usr/bin/python3 /path/to/research-/scheduler.py
EnvironmentFile=/path/to/research-/.env
Restart=always

[Install]
WantedBy=multi-user.target
```
```bash
sudo systemctl enable stock-bot && sudo systemctl start stock-bot
```

**Docker:**
```bash
docker run -d --env-file .env --restart=always python:3.11-slim \
  sh -c "pip install -r requirements.txt && python scheduler.py"
```

## Smoke test

```bash
python test_bot.py
```

Verifies the screener and (optionally, with `ANTHROPIC_API_KEY` set) the AI analyst. Does not send email.

## Customizing the stock universe

Edit the `UNIVERSE` list in `screener.py` to add or remove tickers. The screener handles any valid yfinance tickers.

## Disclaimer

This bot is a research and productivity tool. Output does not constitute personalized investment advice. Always apply your own judgment and review Merrill's compliance guidelines before acting on or distributing this content.
