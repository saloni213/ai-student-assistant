"""Shows a Mac notification for deadlines that are coming soon."""
import os
import plistlib
import subprocess
import sys
from datetime import date
from pathlib import Path

from assignments import connect

LABEL = "com.studentassistant.reminders"


def due_soon(days):
    db = connect()
    rows = db.execute(
        "SELECT name, due_date FROM assignments ORDER BY due_date").fetchall()
    db.close()
    messages = []
    for name, day in rows:
        left = (date.fromisoformat(day) - date.today()).days
        if 0 <= left <= days:
            when = "today" if left == 0 else f"in {left} day(s)"
            messages.append(f"{name} is due {when} ({day})")
    return messages


def notify(message):
    # Passing the text as an argument keeps quotes in it from breaking the script
    subprocess.run([
        "osascript", "-e", "on run argv",
        "-e", 'display notification (item 1 of argv) with title "Student Assistant"',
        "-e", "end run", message], check=True)


def install(hour=9):
    """Ask macOS to run this file every day at the given hour."""
    folder = Path(__file__).resolve().parent
    job = {
        "Label": LABEL,
        "ProgramArguments": [sys.executable, str(folder / "reminders.py")],
        "WorkingDirectory": str(folder),
        "StartCalendarInterval": {"Hour": hour, "Minute": 0},
        "StandardErrorPath": "/tmp/student-reminders.log",
    }
    path = Path.home() / "Library/LaunchAgents" / f"{LABEL}.plist"
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["launchctl", "unload", str(path)], capture_output=True)
    path.write_bytes(plistlib.dumps(job))
    subprocess.run(["launchctl", "load", str(path)], check=True)
    print(f"Reminders will run every day at {hour}:00.")


def main():
    os.chdir(Path(__file__).resolve().parent)  # so the database is found
    if sys.argv[1:] == ["install"]:
        install()
        return

    days = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    messages = due_soon(days)
    if not messages:
        print(f"Nothing is due in the next {days} days.")
    for message in messages:
        print(message)
        notify(message)


if __name__ == "__main__":
    main()