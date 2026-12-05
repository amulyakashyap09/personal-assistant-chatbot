from datetime import datetime
from zoneinfo import ZoneInfo

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

import sync
from briefing import run_morning_brief
from config import BRIEF_HOUR, BRIEF_MINUTE, TIMEZONE


def _safe_sync():
    try:
        sync.sync_all()
    except Exception as e:
        print(f"[sync] failed: {e}")


def start_scheduler() -> BackgroundScheduler:
    s = BackgroundScheduler(timezone=TIMEZONE)
    s.add_job(run_morning_brief, CronTrigger(hour=BRIEF_HOUR, minute=BRIEF_MINUTE, timezone=TIMEZONE),
              id="morning_brief", misfire_grace_time=3600, coalesce=True)  # still fires if laptop woke late
    s.add_job(_safe_sync, "interval", minutes=15, id="sync",
              next_run_time=datetime.now(ZoneInfo(TIMEZONE)))  # first sync right away, in the background
    s.start()
    return s
