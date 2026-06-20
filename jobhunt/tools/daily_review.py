"""Daily review tool — end-of-day summary and task migration."""

import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent.parent
sys_path = str(BASE / "jobhunt")


def daily_review(extra_notes: str = ""):
    import sys
    sys.path.insert(0, sys_path)
    from memory.database import get_stats, get_applications, save_daily_log

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    stats = get_stats()
    apps = get_applications()
    today_apps = [a for a in apps if a.get("created_at", "").startswith(today)]

    wins = []
    for app in today_apps:
        if app.get("status") in ("interview", "offer"):
            wins.append(f"Got {app['status']} for job {app['job_id']}")

    summary_parts = [
        f"Jobs scanned: {stats['total_jobs']}",
        f"Total applications: {stats['applications']}",
        f"Interviews: {stats['interviews']}",
        f"Offers: {stats['offers']}",
        f"Today's applications: {len(today_apps)}"
    ]
    if extra_notes:
        summary_parts.append(f"Notes: {extra_notes}")

    summary = "\n".join(summary_parts)
    save_daily_log(today, summary=summary, wins="\n".join(wins) if wins else "No wins logged")

    print(f"=== Daily Review — {today} ===")
    print(summary)
    if wins:
        print(f"\nWins: {', '.join(wins)}")
    print("Review saved.")


if __name__ == "__main__":
    import sys
    notes = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else ""
    daily_review(notes)
