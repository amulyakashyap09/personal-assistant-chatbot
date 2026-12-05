"""Google Calendar CRUD. Datetimes are ISO-8601; naive ones get the user's timezone."""
from datetime import datetime
from zoneinfo import ZoneInfo

from config import TIMEZONE
from google_auth import calendar_service

TZ = ZoneInfo(TIMEZONE)


def _iso(s: str) -> str:
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=TZ)
    return dt.isoformat()


def _slim(e: dict) -> dict:
    return {
        "id": e["id"],
        "summary": e.get("summary", "(no title)"),
        "start": e["start"].get("dateTime", e["start"].get("date")),
        "end": e["end"].get("dateTime", e["end"].get("date")),
        "location": e.get("location"),
        "attendees": [a["email"] for a in e.get("attendees", [])],
        "description": (e.get("description") or "")[:500],
    }


# ---- READ ----
def list_events(start: str, end: str, max_results: int = 25):
    r = calendar_service().events().list(
        calendarId="primary", timeMin=_iso(start), timeMax=_iso(end),
        singleEvents=True, orderBy="startTime", maxResults=max_results,
    ).execute()
    return [_slim(e) for e in r.get("items", [])]


def get_event(event_id: str):
    return _slim(calendar_service().events().get(calendarId="primary", eventId=event_id).execute())


def get_busy_times(start: str, end: str):
    body = {"timeMin": _iso(start), "timeMax": _iso(end), "timeZone": TIMEZONE,
            "items": [{"id": "primary"}]}
    r = calendar_service().freebusy().query(body=body).execute()
    return r["calendars"]["primary"]["busy"]


# ---- CREATE ----
def create_event(summary: str, start: str, end: str, attendees: list[str] | None = None,
                 description: str = "", location: str = ""):
    body = {
        "summary": summary, "description": description, "location": location,
        "start": {"dateTime": _iso(start), "timeZone": TIMEZONE},
        "end": {"dateTime": _iso(end), "timeZone": TIMEZONE},
    }
    if attendees:
        body["attendees"] = [{"email": a} for a in attendees]
    e = calendar_service().events().insert(
        calendarId="primary", body=body, sendUpdates="all" if attendees else "none"
    ).execute()
    return _slim(e)


# ---- UPDATE ----
def update_event(event_id: str, summary: str | None = None, start: str | None = None,
                 end: str | None = None, description: str | None = None,
                 location: str | None = None, attendees: list[str] | None = None):
    patch = {}
    if summary is not None: patch["summary"] = summary
    if description is not None: patch["description"] = description
    if location is not None: patch["location"] = location
    if start: patch["start"] = {"dateTime": _iso(start), "timeZone": TIMEZONE}
    if end: patch["end"] = {"dateTime": _iso(end), "timeZone": TIMEZONE}
    if attendees is not None: patch["attendees"] = [{"email": a} for a in attendees]
    e = calendar_service().events().patch(
        calendarId="primary", eventId=event_id, body=patch, sendUpdates="all"
    ).execute()
    return _slim(e)


# ---- DELETE ----
def delete_event(event_id: str):
    calendar_service().events().delete(calendarId="primary", eventId=event_id, sendUpdates="all").execute()
    return {"deleted": event_id}
