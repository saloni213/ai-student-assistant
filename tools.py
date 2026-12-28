"""The actions our agent can take."""
import hashlib
from datetime import date, datetime, timedelta
from pathlib import Path

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from assignments import connect, list_assignments

SCOPES = ["https://www.googleapis.com/auth/calendar.events"]
TIMEZONE = "America/Toronto"  # Eastern Time, also correct for Montreal


def upcoming_deadlines(days=14):
    today = date.today()
    db = connect()
    rows = db.execute(
        "SELECT name, due_date, due_time FROM assignments "
        "WHERE due_date BETWEEN ? AND ? ORDER BY due_date",
        (str(today), str(today + timedelta(days=int(days))))).fetchall()
    db.close()
    if not rows:
        return f"Nothing is due in the next {days} days."
    return "\n".join(f"{n}: {d} {t or ''}" for n, d, t in rows)


def get_calendar():
    """Sign in to Google (the browser opens the first time)."""
    creds = None
    if Path("token.json").exists():
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    if creds and not creds.valid and creds.refresh_token:
        try:
            creds.refresh(Request())
        except RefreshError:
            creds = None  # sign-in expired, so ask again
    if not creds or not creds.valid:
        flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
        creds = flow.run_local_server(port=0)
    Path("token.json").write_text(creds.to_json())
    return build("calendar", "v3", credentials=creds)


def make_event(name, day, time, note):
    event = {
        # The same assignment always gets the same id, so no duplicates
        "id": hashlib.sha1(f"{name}|{day}".encode()).hexdigest(),
        "summary": f"Due: {name}",
        "description": note or "",
        "status": "confirmed",
        # Pop-up alerts 3 days and 1 day before
        "reminders": {"useDefault": False, "overrides": [
            {"method": "popup", "minutes": 3 * 24 * 60},
            {"method": "popup", "minutes": 24 * 60},
        ]},
    }
    if time and time != "null":
        due = datetime.fromisoformat(f"{day}T{time}")
        start = due - timedelta(minutes=30)
        event["start"] = {"dateTime": start.isoformat(), "timeZone": TIMEZONE}
        event["end"] = {"dateTime": due.isoformat(), "timeZone": TIMEZONE}
    else:
        next_day = date.fromisoformat(day) + timedelta(days=1)
        event["start"] = {"date": day}
        event["end"] = {"date": str(next_day)}
    return event


def add_to_calendar(name, ask=input):
    db = connect()
    row = db.execute(
        "SELECT name, due_date, due_time, description FROM assignments "
        "WHERE lower(name) = lower(?)", (name,)).fetchone()
    db.close()
    if not row:
        return f"No assignment called '{name}'. Saved ones:\n{list_assignments()}"

    event = make_event(*row)
    answer = ask(f"Add '{row[0]}' ({row[1]}) to Google Calendar? (y/n) ")
    if answer.strip().lower() != "y":
        return "The student said no, so nothing was added."

    events = get_calendar().events()
    try:
        events.insert(calendarId="primary", body=event).execute()
    except HttpError as error:
        if error.resp.status != 409:  # 409 means the id already exists
            raise
        old = events.get(calendarId="primary", eventId=event["id"]).execute()
        if old.get("status") != "cancelled":
            return "It is already in the calendar."
        events.update(calendarId="primary", eventId=event["id"], body=event).execute()
    return f"Added '{row[0]}' to the calendar."


def describe(name, description, properties, required):
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": properties,
                       "required": required}}}


# What the model is told about each tool
TOOLS = [
    describe("list_assignments", "List all saved assignments and exams.", {}, []),
    describe("upcoming_deadlines", "List what is due in the next number of days.",
             {"days": {"type": "integer"}}, ["days"]),
    describe("add_to_calendar", "Add one assignment to Google Calendar.",
             {"name": {"type": "string", "description": "Exact saved name"}},
             ["name"]),
]

FUNCTIONS = {
    "list_assignments": list_assignments,
    "upcoming_deadlines": upcoming_deadlines,
    "add_to_calendar": add_to_calendar,
}