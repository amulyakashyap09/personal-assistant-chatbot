"""Tool schemas shown to the LLM + dispatch table + which tools need user approval."""
from tools import calendar_tools as cal
from tools import gmail_tools as gm
import vector_store


def _t(name, desc, props, required=()):
    return {"name": name, "description": desc,
            "input_schema": {"type": "object", "properties": props, "required": list(required)}}


S = {"type": "string"}
DT = {"type": "string", "description": "ISO-8601 datetime, e.g. 2026-12-07T15:00:00"}
EMAILS = {"type": "array", "items": S}

TOOLS = [
    _t("list_events", "List calendar events between two datetimes.",
       {"start": DT, "end": DT, "max_results": {"type": "integer"}}, ["start", "end"]),
    _t("get_event", "Get one calendar event by id.", {"event_id": S}, ["event_id"]),
    _t("get_busy_times", "Return busy intervals in a window; use it to find free slots.",
       {"start": DT, "end": DT}, ["start", "end"]),
    _t("create_event", "Create a calendar event. Invites go out if attendees are given.",
       {"summary": S, "start": DT, "end": DT, "attendees": EMAILS, "description": S, "location": S},
       ["summary", "start", "end"]),
    _t("update_event", "Update/reschedule an event. Only pass fields that change.",
       {"event_id": S, "summary": S, "start": DT, "end": DT, "description": S, "location": S,
        "attendees": EMAILS}, ["event_id"]),
    _t("delete_event", "Delete a calendar event.", {"event_id": S}, ["event_id"]),
    _t("search_emails", "Search Gmail using Gmail query syntax (e.g. 'from:rahul is:unread newer_than:2d').",
       {"query": S, "max_results": {"type": "integer"}}, ["query"]),
    _t("get_email", "Read the full body of an email by id.", {"message_id": S}, ["message_id"]),
    _t("send_email", "Send an email.", {"to": S, "subject": S, "body": S, "cc": S},
       ["to", "subject", "body"]),
    _t("create_draft", "Create a Gmail draft (does not send).", {"to": S, "subject": S, "body": S},
       ["to", "subject", "body"]),
    _t("update_draft", "Replace the contents of a draft.",
       {"draft_id": S, "to": S, "subject": S, "body": S}, ["draft_id", "to", "subject", "body"]),
    _t("mark_read", "Mark an email read or unread.", {"message_id": S, "read": {"type": "boolean"}},
       ["message_id"]),
    _t("archive_email", "Remove an email from the inbox.", {"message_id": S}, ["message_id"]),
    _t("trash_email", "Move an email to trash (recoverable).", {"message_id": S}, ["message_id"]),
    _t("search_memory", "Semantic search over every email and event synced so far, including older ones no longer "
       "in the inbox/calendar window. Use for fuzzy recall ('what did the vendor say about pricing?').",
       {"query": S, "k": {"type": "integer"}, "kind": {"type": "string", "enum": ["email", "event"]}}, ["query"]),
]

DISPATCH = {
    "list_events": cal.list_events, "get_event": cal.get_event, "get_busy_times": cal.get_busy_times,
    "create_event": cal.create_event, "update_event": cal.update_event, "delete_event": cal.delete_event,
    "search_emails": gm.search_emails, "get_email": gm.get_email, "send_email": gm.send_email,
    "create_draft": gm.create_draft, "update_draft": gm.update_draft, "mark_read": gm.mark_read,
    "archive_email": gm.archive_email, "trash_email": gm.trash_email,
    "search_memory": vector_store.search,
}

# Outbound or destructive: the human must approve before these run.
NEEDS_CONFIRM = {"send_email", "create_event", "update_event", "delete_event", "trash_email"}
