"""Refresh the local cache. (Prototype: full refresh. Production: Calendar syncToken + Gmail historyId.)"""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import memory
import vector_store
from config import TIMEZONE
from tools import calendar_tools, gmail_tools


def sync_all():
    now = datetime.now(ZoneInfo(TIMEZONE))
    events = calendar_tools.list_events(now.isoformat(), (now + timedelta(days=7)).isoformat(), 50)
    emails = gmail_tools.search_emails("(is:unread OR is:important) newer_than:3d -subject:\"Morning brief\"", 25)
    new_events, new_emails = memory.replace_cache(events, emails)
    vector_store.index(events, emails)              # semantic memory (ChromaDB)
    memory.learn_from_sync(new_events, new_emails)  # long-term memory learns from Gmail/Calendar too
    return len(events), len(emails)
