"""Calendar integration skill for interview scheduling."""

import json
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE / "data"


def save_interview_event(company: str, role: str, date_str: str,
                          interview_type: str = "behavioral", notes: str = "") -> str:
    events_path = DATA_DIR / "interview_events.json"
    events = []
    if events_path.exists():
        try:
            events = json.loads(events_path.read_text(encoding="utf-8"))
        except Exception:
            events = []

    event = {
        "id": f"int_{len(events)+1}",
        "company": company,
        "role": role,
        "date": date_str,
        "type": interview_type,
        "notes": notes,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    events.append(event)
    events_path.write_text(json.dumps(events, indent=2), encoding="utf-8")
    return f"Interview scheduled: {role} at {company} on {date_str}"


def get_upcoming_interviews() -> list:
    events_path = DATA_DIR / "interview_events.json"
    if not events_path.exists():
        return []
    try:
        events = json.loads(events_path.read_text(encoding="utf-8"))
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        return [e for e in events if e.get("date", "") >= today]
    except Exception:
        return []


def generate_ics_content(company: str, role: str, date_str: str, time_str: str = "10:00") -> str:
    ics = f"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//JobHunt AI//Interview//EN
BEGIN:VEVENT
DTSTART:{date_str.replace('-', '')}T{time_str.replace(':', '')}00
SUMMARY:Interview: {role} at {company}
DESCRIPTION:Interview preparation needed for {role} position at {company}
END:VEVENT
END:VCALENDAR"""
    return ics
