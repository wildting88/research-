"""
Scheduler: fires the stock bot on the second Tuesday of every month.
Run this process continuously (e.g. as a systemd service, Docker container, or cloud job).

Usage:
    python scheduler.py            # run scheduler (blocks forever)
    python scheduler.py --now      # run immediately (for testing)
"""

import argparse
import logging
import os
import sys
from datetime import datetime

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from analyst import generate_report
from emailer import send_report
from screener import get_top_candidates

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
log = logging.getLogger(__name__)


def _load_env() -> None:
    """Load .env file if present (for local development)."""
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(env_path):
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, _, val = line.partition("=")
                    os.environ.setdefault(key.strip(), val.strip())


def _check_env() -> None:
    required = ["ANTHROPIC_API_KEY", "SMTP_USER", "SMTP_PASSWORD", "ALERT_EMAIL"]
    missing = [k for k in required if not os.environ.get(k)]
    if missing:
        log.error("Missing required environment variables: %s", ", ".join(missing))
        log.error("Copy .env.example → .env and fill in your credentials.")
        sys.exit(1)


def run_bot() -> None:
    """Main job: screen stocks → AI analysis → email report."""
    now = datetime.now()
    month_label = now.strftime("%B %Y")
    log.info("=== Starting growth stock bot for %s ===", month_label)

    log.info("Step 1/3: Screening universe for aggressive growth candidates...")
    candidates = get_top_candidates(n=20)
    if candidates.empty:
        log.error("Screener returned no candidates — aborting.")
        return
    log.info("Screener found %d candidates.", len(candidates))

    log.info("Step 2/3: Running AI analyst to pick top 10...")
    report = generate_report(candidates, month_label)
    log.info("AI analysis complete (%d chars).", len(report))

    log.info("Step 3/3: Sending email report...")
    send_report(report, month_label)
    log.info("=== Bot finished for %s ===", month_label)


def second_tuesday_of_month() -> CronTrigger:
    """APScheduler trigger: second Tuesday of every month at 7:00 AM."""
    # day_of_week=1 = Tuesday (Mon=0), week=2 = 2nd occurrence in month
    return CronTrigger(
        day_of_week="tue",
        week="2",
        hour=7,
        minute=0,
        timezone="America/New_York",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Aggressive Growth Stock Bot")
    parser.add_argument(
        "--now",
        action="store_true",
        help="Run the bot immediately (skips scheduler, useful for testing)",
    )
    args = parser.parse_args()

    _load_env()
    _check_env()

    if args.now:
        log.info("--now flag set: running bot immediately.")
        run_bot()
        return

    scheduler = BlockingScheduler()
    trigger = second_tuesday_of_month()
    scheduler.add_job(run_bot, trigger, id="growth_stock_bot", misfire_grace_time=3600)

    next_run = scheduler.get_jobs()[0] if scheduler.get_jobs() else None
    log.info("Scheduler started. Bot will run on the 2nd Tuesday of each month at 7:00 AM ET.")
    if next_run:
        log.info("Jobs registered: %s", [j.id for j in scheduler.get_jobs()])

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        log.info("Scheduler stopped.")


if __name__ == "__main__":
    main()
